"""Orkiestracja: jedna wiadomość klienta -> odpowiedź + decyzja, kto ją wysyła.

    wejście ─► zabezpieczenia wejścia ─► klasyfikacja (intencja, nastrój, pewność)
           ─► narzędzia (zamówienie z weryfikacją e-maila, produkty i stany) + baza wiedzy (BM25)
           ─► odpowiedź (Claude albo szablony) ─► zabezpieczenia wyjścia ─► polityka: AUTO / DRAFT / ESKALACJA ─► log

To celowo „workflow”, a nie autonomiczny agent: kolejność kroków jest stała, model nie decyduje,
które narzędzia wywołać ani czy wysłać odpowiedź. Dzięki temu zachowanie jest przewidywalne i testowalne.
"""
import json
import re
import time
from datetime import datetime

from . import config, guardrails, policy
from .knowledge_base import KnowledgeBase
from .llm import ClaudeLLM, OfflineLLM
from .store import Store
from .text import extract_email, extract_order_number, format_date_pl, mask_pii, normalize, price_pl

# Dopowiedzenie do zapytania BM25 zależne od intencji: krótkie pytania („a w ciąży?”) też trafią we właściwy fragment.
INTENT_HINTS = {
    "status_zamowienia": "statusy zamówienia",
    "zdrowie": "bezpieczeństwo stosowania lekarz",
    "zwrot": "zwrot",
    "reklamacja": "reklamacja",
    "zmiana_zamowienia": "anulowanie zmiana zamówienia",
    "dostepnosc": "",
}
INTENT_DOCS = {
    "status_zamowienia": ["zamowienia", "dostawa"], "dostawa": ["dostawa"], "zwrot": ["zwroty"],
    "reklamacja": ["reklamacje"], "platnosc": ["platnosci"], "produkt": ["produkty"],
    "dostepnosc": ["produkty"], "zmiana_zamowienia": ["zamowienia"], "zdrowie": ["produkty"],
}
# Rozszerzenie zapytania: potoczne pytanie -> słowa, którymi mówi regulamin. Pomaga BM25 i wyborowi zdań w trybie offline.
QUERY_EXPANSIONS = [
    (r"ile (mam )?(czasu|dni)|do kiedy|termin|jak dlugo mam", "termin dni"),
    (r"jak dlugo|ile (u was )?(idzie|trwa|jedzie|leci)|kiedy (dotrze|dojdzie|przyjdzie)|czas (dostawy|wysylki)", "czas doręczenie dni robocze wysyłamy"),
    (r"ile kosztuj|koszt|cena|ile zaplac|ile place", "kosztuje zł koszt"),
    (r"pieniadz|kas[ay]\b|zwrot (srodkow|naleznosci)|oddacie", "pieniądze zwracamy"),
    (r"kurierowi|przy odbiorze|pobrani|gotowk", "pobraniem pobranie"),
    (r"zaplac\w* (pozniej|za \d+ dni)|odroczon|na raty|\braty\b", "PayPo 30 dni"),
    (r"znizk|taniej|promocj|kod", "kod rabatowy rabat newsletter"),
    (r"przechowyw|lodowk|temperatur|cieplo|slonc", "przechowuj suchym temperaturze"),
    (r"rozmiar|\bxl\b|\bxs\b", "rozmiarach tabela rozmiarów"),
    (r"telefon|zadzwoni|infolini|godzin\w* (pracy|otwarcia)|kiedy (odpisujecie|pracujecie)", "telefon godzinach konsultanci"),
    (r"za granic|zagranic|\bdo (niemiec|czech|slowacji|litwy|holandii|anglii|austrii|francji)|na (slowacje|litwe|ukraine)", "za granicę wysyłamy wyłącznie Polski"),
]

ORDER_INTENTS = ("status_zamowienia", "zmiana_zamowienia", "reklamacja", "zwrot")
MAX_HISTORY_TURNS = 3   # ile ostatnich wiadomości klienta bierzemy pod uwagę przy dopytaniach

ROUTE_HINTS = {
    "AUTO": "Odpowiedź zostanie wysłana automatycznie.",
    "DRAFT": "To szkic do akceptacji konsultanta.",
    "ESKALACJA": "Sprawę przejmuje konsultant: napisz krótkie potwierdzenie przyjęcia zgłoszenia.",
}


class Assistant:
    def __init__(self, mode: str | None = None, log: bool = True):
        self.kb = KnowledgeBase(config.KNOWLEDGE_DIR)
        self.store = Store(config.DATA_DIR)
        mode = mode or config.MODE
        self.llm = ClaudeLLM(config.MODEL) if mode == "claude" else OfflineLLM()
        self.mode, self.log = mode, log

    def handle(self, message: str, sender_email: str | None = None, history: list[dict] | None = None,
               channel: str = "chat") -> dict:
        t0 = time.perf_counter()
        message, in_flags = guardrails.check_input(message)
        user_turns = [m["content"] for m in (history or []) if m.get("role") == "user"][-MAX_HISTORY_TURNS:]
        last_user = user_turns[-1] if user_turns else ""

        own_order_number = extract_order_number(message) or self._known_order_number(message)
        email = (sender_email or extract_email(message) or "").lower() or None

        # Klasyfikujemy BIEŻĄCĄ wiadomość. Wcześniej klasyfikowana była cała historia rozmowy sklejona
        # w jeden tekst, więc intencje z priorytetem (zdrowie, anulowanie, reklamacja) „przyklejały się”
        # do każdego kolejnego pytania i asystent w kółko dawał tę samą odpowiedź.
        cls, u1 = self.llm.classify(message, bool(own_order_number))
        if cls["intent"] == "inne" and last_user:
            # Krótkie dopytanie („a w ciąży?”, „a ile to kosztuje?”) rozumiemy w kontekście poprzedniego pytania,
            # ale nastrój i groźby prawne zawsze oceniamy tylko z bieżącej wiadomości.
            follow, u_f = self.llm.classify(f"{last_user}\n{message}", bool(own_order_number))
            u1 = {k: u1.get(k, 0) + u_f.get(k, 0) for k in ("input_tokens", "output_tokens")}
            if follow["intent"] != "inne":
                cls = {**cls, "intent": follow["intent"], "confidence": min(follow["confidence"], 0.75)}
        found_products = self.store.find_products(message)
        if cls["intent"] == "inne" and found_products and "?" in message:
            # Pytanie z nazwą produktu z katalogu („czy wasza kreatyna…?”) to najpewniej pytanie o produkt.
            cls = {**cls, "intent": "produkt", "confidence": 0.6}
        intent = cls["intent"]

        # Numer zamówienia z wcześniejszych wiadomości przydaje się tylko, gdy bieżące pytanie dotyczy zamówienia.
        order_number = own_order_number
        if not order_number and intent in ORDER_INTENTS:
            order_number = next((n for t in reversed(user_turns)
                                 for n in [extract_order_number(t) or self._known_order_number(t)] if n), None)

        order_lookup = None
        if intent in ORDER_INTENTS or order_number:
            order_lookup = self.store.lookup_order(order_number, email)
        products = [{"sku": p.sku, "nazwa": p.name, "cena": p.price, "dostepny": p.available,
                     "dostawa_planowana": format_date_pl(p.restock_date)} for p in found_products]
        norm = normalize(message)
        query = " ".join([message, INTENT_HINTS.get(intent, "")] + [extra for pat, extra in QUERY_EXPANSIONS if re.search(pat, norm)])
        hits = self.kb.search(query, k=6, prefer_docs=INTENT_DOCS.get(intent), boost=2.0)
        preferred = [h for h in hits if h[0].doc in INTENT_DOCS.get(intent, [])]
        # Gdy intencja wskazuje dokument (np. dostawa), fragmenty z innych dokumentów idą na koniec listy, a nie na początek.
        hits = (preferred + [h for h in hits if h not in preferred])[:3]
        kb = [{"id": c.id, "title": c.title, "text": c.text, "score": s} for c, s in hits]

        ctx = {"query": query, "channel": channel, "order_number": order_number, "order_lookup": order_lookup, "products": products, "kb": kb}
        ctx["context_text"] = self._context_text(ctx)

        # Wstępna trasa (bez flag wyjścia) trafia do promptu, żeby styl pasował do sytuacji.
        pre_route, _ = policy.decide(intent, cls["sentiment"], cls["confidence"], cls["legal_threat"], in_flags, order_lookup)
        reply, u2 = self.llm.generate(message, ctx, cls, ROUTE_HINTS[pre_route], (history or [])[-2 * MAX_HISTORY_TURNS:])

        out_flags = guardrails.check_output(reply, ctx["context_text"] + " " + message)
        route, reasons = policy.decide(intent, cls["sentiment"], cls["confidence"], cls["legal_threat"],
                                       in_flags + out_flags, order_lookup)
        result = {
            "intent": intent, "sentiment": cls["sentiment"], "confidence": round(cls["confidence"], 2),
            "route": route, "reasons": reasons, "reply": reply.strip(),
            "sources": [k["id"] for k in kb], "order_lookup": (order_lookup or {}).get("status"),
            "products": [p["sku"] for p in products], "flags": in_flags + out_flags,
            "unavailable_products": [p["sku"] for p in products if not p["dostepny"]],
            "engine": self.llm.name, "latency_ms": int((time.perf_counter() - t0) * 1000),
            "tokens": {k: u1.get(k, 0) + u2.get(k, 0) for k in ("input_tokens", "output_tokens")},
        }
        if self.log:
            self._log(message, channel, result)
        return result

    def _known_order_number(self, text: str) -> str | None:
        """„paczka 23948 doszła?” — goła liczba jest numerem zamówienia tylko wtedy, gdy takie zamówienie istnieje."""
        return next((n for n in re.findall(r"\b\d{5}\b", text or "") if n in self.store.orders), None)

    @staticmethod
    def _context_text(ctx: dict) -> str:
        lines = ["BAZA WIEDZY:"] + [f"[{k['id']}] {k['title']}: {k['text']}" for k in ctx["kb"]]
        ol = ctx["order_lookup"]
        if ol:
            lines.append("\nZAMÓWIENIE:")
            if ol["status"] == "znaleziono":
                o = dict(ol["zamowienie"]); o.pop("email", None)
                lines.append(json.dumps(o, ensure_ascii=False))
                if o.get("opoznienie"):
                    lines.append(f"UWAGA: przesyłka nadana {o['data_nadania']}, status bez zmian od {o['dni_robocze_od_nadania']} dni "
                                 "roboczych (norma 1–2). To opóźnienie: przeproś, napisz, że konsultant złoży reklamację "
                                 "u przewoźnika i w razie potrzeby wyślemy paczkę ponownie.")
            else:
                lines.append({"brak_numeru": "Klient nie podał numeru zamówienia.",
                              "nie_znaleziono": f"Brak zamówienia o numerze {ol.get('numer')}.",
                              "email_niezgodny": f"Zamówienie {ol.get('numer')} istnieje, ale e-mail nadawcy NIE zgadza się z e-mailem zamówienia. Nie ujawniaj szczegółów."}[ol["status"]])
        if ctx["products"]:
            lines.append("\nPRODUKTY (stan magazynu na teraz):")
            for p in ctx["products"]:
                stan = "dostępny" if p["dostepny"] else f"niedostępny, planowana dostawa: {p['dostawa_planowana'] or 'brak terminu'}"
                lines.append(f"- {p['nazwa']} ({p['sku']}): {price_pl(p['cena'])}, {stan}")
        return "\n".join(lines)

    def _log(self, message: str, channel: str, r: dict) -> None:
        config.LOG_FILE.parent.mkdir(exist_ok=True)
        entry = {"czas": datetime.now().isoformat(timespec="seconds"), "kanal": channel, "wiadomosc": mask_pii(message),
                 **{k: r[k] for k in ("intent", "sentiment", "confidence", "route", "reasons", "sources", "products", "order_lookup",
                                      "flags", "engine", "latency_ms", "tokens")},
                 "produkty_niedostepne": r.get("unavailable_products", [])}
        with open(config.LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
