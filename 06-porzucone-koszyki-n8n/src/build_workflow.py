"""Składa workflow/vitaforge-porzucone-koszyki.json z kodu w src/ (jedno źródło prawdy dla reguł).

Uruchom:  python src/build_workflow.py
"""
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_JS = (ROOT / "src" / "reguly-kampanii.js").read_text(encoding="utf-8")
CHECK_JS = (ROOT / "src" / "kontrola-tresci.js").read_text(encoding="utf-8")
NS = uuid.UUID("6f0c7a52-0000-4000-8000-000000000006")


def uid(name):
    return str(uuid.uuid5(NS, name))


def sheet_doc():
    return {"__rl": True, "value": "", "mode": "list"}


def sheet_tab(name):
    return {"__rl": True, "value": name, "mode": "name"}


def schema(cols):
    return [{"id": c, "displayName": c, "required": False, "defaultMatch": False, "display": True,
             "type": "string", "canBeUsedToMatch": True} for c in cols]


KOSZYKI_COLS = ["id_koszyka", "utworzono", "imie", "email", "produkty", "sku", "wartosc_pln",
                "zgoda_marketingowa", "status", "etap", "ostatni_mail", "kod_rabatowy", "nr_zamowienia"]
LOG_COLS = ["data", "id_koszyka", "email_klienta", "etap", "oferta", "kod_rabatowy", "wartosc_pln",
            "temat", "argument_ai", "kontrola", "tryb"]

R = "$('Reguły kampanii').item.json"
AI = "$('Kontrola treści').item.json"

PROMPT = """=Jesteś copywriterem sklepu internetowego VitaForge (suplementy i sprzęt treningowy).
Napisz krótki mail przypominający klientowi o porzuconym koszyku.

DANE KOSZYKA
- Imię klienta: {{ $json.imie }}
- Produkty w koszyku: {{ $json.produkty }}
- Wartość koszyka: {{ $json.wartosc_pln }} zł
- Który to mail: {{ $json.akcja === 'mail_1' ? 'pierwsze przypomnienie (ok. godzinę po porzuceniu koszyka)' : 'drugie, ostatnie przypomnienie (dzień później)' }}
- Produkty chwilowo niedostępne: {{ $json.niedostepne_w_koszyku || 'brak' }}

OFERTA (ustalona przez system według regulaminu – przekaż ją dokładnie tak, NIE wymyślaj innych rabatów ani kodów): {{ $json.oferta_opis }}

ZASADY
- po polsku, ciepło i konkretnie, maksymalnie 90 słów,
- powitanie z imieniem w wołaczu (np. „Cześć Anno”, „Cześć Piotrze”),
- nawiąż do produktów z koszyka, ale pisz tylko o tym, KIEDY i JAK klient ich używa (np. białko do koktajlu po treningu, shaker na siłownię, witaminy do codziennej rutyny),
- NIE opisuj działania suplementów na organizm: żadnych słów typu „wspiera”, „wspomaga”, „zadba”, „wzmacnia”, „poprawia”, „funkcjonowanie organizmu”, „odporność”, „leczy”, „gwarantuje efekty”,
- mail 1: lekkie przypomnienie bez rabatu; możesz zaproponować pomoc w doborze produktu (odpowiedź na tego maila),
- mail 2: przekaż ofertę z kodem i ważnością 48 godzin; nie przeliczaj cen po rabacie,
- jeśli jakiś produkt jest niedostępny: napisz wprost, że chwilowo go nie ma i powiadomimy, gdy wróci; nie zachęcaj do jego zakupu,
- ZAKAZANE: fałszywa presja („ostatnie sztuki”, „tylko dziś”), wymyślanie cen, rabatów i kodów,
- zakończ treść ostatnim zdaniem merytorycznym: BEZ pozdrowień, podpisu i linku, system doda je sam.

Zwróć JSON z polami:
- temat: temat maila zaczynający się wielką literą, maksymalnie 60 znaków, bez wykrzykników i bez słów pisanych WIELKIMI LITERAMI,
- tresc: treść maila (zwykły tekst, akapity oddzielone pustą linią),
- argument: jednym zdaniem, jaki argument sprzedażowy wykorzystałeś."""

nodes = [
    {"name": "Co godzinę", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2, "position": [0, 0],
     "parameters": {"rule": {"interval": [{"field": "hours", "hoursInterval": 1}]}}},
    {"name": "Uruchom ręcznie (test)", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 200],
     "parameters": {}},
    {"name": "Ustawienia", "type": "n8n-nodes-base.set", "typeVersion": 3.4, "position": [220, 100],
     "parameters": {"mode": "manual", "includeOtherFields": False, "options": {}, "assignments": {"assignments": [
         {"id": uid("a1"), "name": "tryb_testowy", "value": True, "type": "boolean"},
         {"id": uid("a2"), "name": "email_testowy", "value": "", "type": "string"},
         {"id": uid("a3"), "name": "godzin_do_maila_1", "value": 1, "type": "number"},
         {"id": uid("a4"), "name": "godzin_do_maila_2", "value": 24, "type": "number"},
         {"id": uid("a5"), "name": "godzin_do_zamkniecia", "value": 72, "type": "number"},
         {"id": uid("a6"), "name": "prog_rabatu_pln", "value": 200, "type": "number"},
         {"id": uid("a7"), "name": "prog_vip_pln", "value": 400, "type": "number"},
         {"id": uid("a8"), "name": "niedostepne_sku", "value": "KRE-500", "type": "string"},
         {"id": uid("a9"), "name": "link_sklepu", "value": "https://sklep.vitaforge.example", "type": "string"},
     ]}}},
    {"name": "Pobierz koszyki", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [440, 100],
     "parameters": {"documentId": sheet_doc(), "sheetName": sheet_tab("Koszyki"), "options": {}}},
    {"name": "Reguły kampanii", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [660, 100],
     "parameters": {"jsCode": RULES_JS}},
    {"name": "Wysłać maila?", "type": "n8n-nodes-base.if", "typeVersion": 2.2, "position": [880, 100],
     "parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                                   "conditions": [{"id": uid("c1"), "leftValue": "={{ $json.akcja }}", "rightValue": "mail",
                                                   "operator": {"type": "string", "operation": "startsWith"}}],
                                   "combinator": "and"}, "options": {}}},
    {"name": "Napisz maila (AI)", "type": "@n8n/n8n-nodes-langchain.chainLlm", "typeVersion": 1.5, "position": [1100, 0],
     "parameters": {"promptType": "define", "text": PROMPT, "hasOutputParser": True}},
    {"name": "Gemini", "type": "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", "typeVersion": 1, "position": [1080, 220],
     "parameters": {"modelName": "models/gemini-3.5-flash-lite", "options": {"temperature": 0.7}}},
    {"name": "Format maila (JSON)", "type": "@n8n/n8n-nodes-langchain.outputParserStructured", "typeVersion": 1.2, "position": [1240, 220],
     "parameters": {"jsonSchemaExample": json.dumps({
         "temat": "Twoje białko wciąż czeka w koszyku",
         "tresc": "Cześć Anno,\n\nzostawiłaś w koszyku ...",
         "argument": "Przypomnienie o białku jako uzupełnieniu diety po treningu."}, ensure_ascii=False, indent=2)}},
    {"name": "Kontrola treści", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [1440, 0],
     "parameters": {"mode": "runOnceForEachItem", "jsCode": CHECK_JS}},
    {"name": "Wyślij maila", "type": "n8n-nodes-base.gmail", "typeVersion": 2.1, "position": [1660, 0],
     "parameters": {
         "sendTo": f"={{{{ {R}.adresat }}}}",
         "subject": f"={{{{ {R}.tryb === 'test' ? '[TEST → ' + {R}.email + '] ' : '' }}}}{{{{ {AI}.temat }}}}",
         "emailType": "text",
         "message": (f"={{{{ {AI}.tresc }}}}\n\n👉 Wróć do koszyka: {{{{ {R}.link_koszyka }}}}\n\n"
                     "Zespół VitaForge\n\n—\nDostajesz tę wiadomość, bo wyraziłeś zgodę na informacje marketingowe VitaForge. "
                     "Wypisz się: {{ $('Ustawienia').first().json.link_sklepu }}/wypisz"),
         "options": {"appendAttribution": False}}},
    {"name": "Zaktualizuj koszyk", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [1880, 0],
     "parameters": {"operation": "update", "documentId": sheet_doc(), "sheetName": sheet_tab("Koszyki"),
                    "columns": {"mappingMode": "defineBelow", "matchingColumns": ["id_koszyka"], "schema": schema(KOSZYKI_COLS),
                                "value": {"id_koszyka": f"={{{{ {R}.id_koszyka }}}}",
                                          "etap": f"={{{{ {R}.etap_nowy }}}}",
                                          "ostatni_mail": f"={{{{ {R}.teraz }}}}",
                                          "kod_rabatowy": f"={{{{ {R}.kod_rabatowy }}}}"}},
                    "options": {}}},
    {"name": "Zapisz w logu wysyłek", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [2100, 0],
     "parameters": {"operation": "append", "documentId": sheet_doc(), "sheetName": sheet_tab("Wysylki"),
                    "columns": {"mappingMode": "defineBelow", "matchingColumns": [], "schema": schema(LOG_COLS),
                                "value": {"data": f"={{{{ {R}.teraz }}}}",
                                          "id_koszyka": f"={{{{ {R}.id_koszyka }}}}",
                                          "email_klienta": f"={{{{ {R}.email }}}}",
                                          "etap": f"={{{{ {R}.akcja }}}}",
                                          "oferta": f"={{{{ {R}.oferta_typ }}}}",
                                          "kod_rabatowy": f"={{{{ {R}.kod_rabatowy }}}}",
                                          "wartosc_pln": f"={{{{ {R}.wartosc_pln }}}}",
                                          "temat": f"={{{{ {AI}.temat }}}}",
                                          "argument_ai": f"={{{{ {AI}.argument }}}}",
                                          "kontrola": f"={{{{ {AI}.kontrola }}}}",
                                          "tryb": f"={{{{ {R}.tryb }}}}"}},
                    "options": {}}},
    {"name": "Duży koszyk?", "type": "n8n-nodes-base.if", "typeVersion": 2.2, "position": [2320, 0],
     "parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                                   "conditions": [
                                       {"id": uid("c2"), "leftValue": f"={{{{ {R}.vip }}}}", "rightValue": "",
                                        "operator": {"type": "boolean", "operation": "true", "singleValue": True}},
                                       {"id": uid("c3"), "leftValue": f"={{{{ {R}.akcja }}}}", "rightValue": "mail_2",
                                        "operator": {"type": "string", "operation": "equals"}}],
                                   "combinator": "and"}, "options": {}}},
    {"name": "Powiadom sprzedaż (Slack)", "type": "n8n-nodes-base.slack", "typeVersion": 2.3, "position": [2540, -20],
     "parameters": {"select": "channel", "channelId": {"__rl": True, "value": "", "mode": "list"},
                    "text": (f"=💎 *Duży porzucony koszyk – warto zadzwonić*\n"
                             f"*Klient:* {{{{ {R}.imie }}}} ({{{{ {R}.email }}}})\n"
                             f"*Koszyk:* {{{{ {R}.id_koszyka }}}} · {{{{ {R}.wartosc_pln }}}} zł\n"
                             f"*Produkty:* {{{{ {R}.produkty }}}}\n"
                             f"*Wysłano:* 2. przypomnienie z kodem {{{{ {R}.kod_rabatowy }}}} (ważny 48 h)\n"
                             f"*Argument AI:* {{{{ {AI}.argument }}}}"),
                    "otherOptions": {"includeLinkToWorkflow": False}}},
    {"name": "Zamknij koszyk", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [1100, 400],
     "parameters": {"operation": "update", "documentId": sheet_doc(), "sheetName": sheet_tab("Koszyki"),
                    "columns": {"mappingMode": "defineBelow", "matchingColumns": ["id_koszyka"], "schema": schema(KOSZYKI_COLS),
                                "value": {"id_koszyka": "={{ $json.id_koszyka }}", "status": "={{ $json.nowy_status }}"}},
                    "options": {}}},
    # --- ścieżka odzyskania: sklep zgłasza złożone zamówienie ---
    {"name": "Zamówienie złożone (webhook)", "type": "n8n-nodes-base.webhook", "typeVersion": 2, "position": [0, 700],
     "webhookId": uid("webhook"),
     "parameters": {"httpMethod": "POST", "path": "vitaforge-zamowienie", "responseMode": "onReceived", "options": {}}},
    {"name": "Znajdź koszyk", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [220, 700],
     "parameters": {"documentId": sheet_doc(), "sheetName": sheet_tab("Koszyki"),
                    "filtersUI": {"values": [{"lookupColumn": "id_koszyka",
                                              "lookupValue": "={{ String($json.body.id_koszyka || '').trim().toUpperCase() }}"}]},
                    "options": {}}},
    {"name": "Odzyskany przez kampanię?", "type": "n8n-nodes-base.if", "typeVersion": 2.2, "position": [440, 700],
     "parameters": {"conditions": {"options": {"caseSensitive": False, "leftValue": "", "typeValidation": "loose", "version": 2},
                                   "conditions": [
                                       {"id": uid("c4"), "leftValue": "={{ $json.status }}", "rightValue": "porzucony",
                                        "operator": {"type": "string", "operation": "equals"}},
                                       {"id": uid("c5"), "leftValue": "={{ Number($json.etap) }}", "rightValue": 1,
                                        "operator": {"type": "number", "operation": "gte"}}],
                                   "combinator": "and"}, "options": {}}},
    {"name": "Oznacz jako odzyskany", "type": "n8n-nodes-base.googleSheets", "typeVersion": 4.5, "position": [660, 680],
     "parameters": {"operation": "update", "documentId": sheet_doc(), "sheetName": sheet_tab("Koszyki"),
                    "columns": {"mappingMode": "defineBelow", "matchingColumns": ["id_koszyka"], "schema": schema(KOSZYKI_COLS),
                                "value": {"id_koszyka": "={{ $('Znajdź koszyk').item.json.id_koszyka }}",
                                          "status": "odzyskany",
                                          "nr_zamowienia": "={{ $('Zamówienie złożone (webhook)').item.json.body.nr_zamowienia }}"}},
                    "options": {}}},
    {"name": "Slack: koszyk odzyskany", "type": "n8n-nodes-base.slack", "typeVersion": 2.3, "position": [880, 680],
     "parameters": {"select": "channel", "channelId": {"__rl": True, "value": "", "mode": "list"},
                    "text": ("=💰 *Odzyskany koszyk!* {{ $('Znajdź koszyk').item.json.id_koszyka }} → zamówienie "
                             "{{ $('Zamówienie złożone (webhook)').item.json.body.nr_zamowienia }}\n"
                             "*Klient:* {{ $('Znajdź koszyk').item.json.imie }} · *Wartość:* {{ $('Znajdź koszyk').item.json.wartosc_pln }} zł\n"
                             "*Po mailu:* {{ $('Znajdź koszyk').item.json.etap }}"
                             "{{ $('Znajdź koszyk').item.json.kod_rabatowy ? ' (kod ' + $('Znajdź koszyk').item.json.kod_rabatowy + ')' : ' (bez rabatu)' }}"),
                    "otherOptions": {"includeLinkToWorkflow": False}}},
]

# Powiadomienia na Slacku są niekrytyczne: ich awaria nie może zatrzymać kampanii
# (w n8n gałęzie wykonują się po kolei, więc błąd Slacka blokował zamykanie koszyków).
NIEKRYTYCZNE = {"Powiadom sprzedaż (Slack)", "Slack: koszyk odzyskany"}

for n in nodes:
    n["id"] = uid(n["name"])
    if n["name"] in NIEKRYTYCZNE:
        n["onError"] = "continueRegularOutput"
    n["parameters"] = n.pop("parameters")


def main_to(*targets):
    return {"main": [[{"node": t, "type": "main", "index": 0} for t in branch] for branch in targets]}


connections = {
    "Co godzinę": main_to(["Ustawienia"]),
    "Uruchom ręcznie (test)": main_to(["Ustawienia"]),
    "Ustawienia": main_to(["Pobierz koszyki"]),
    "Pobierz koszyki": main_to(["Reguły kampanii"]),
    "Reguły kampanii": main_to(["Wysłać maila?"]),
    "Wysłać maila?": main_to(["Napisz maila (AI)"], ["Zamknij koszyk"]),
    "Napisz maila (AI)": main_to(["Kontrola treści"]),
    "Kontrola treści": main_to(["Wyślij maila"]),
    "Wyślij maila": main_to(["Zaktualizuj koszyk"]),
    "Zaktualizuj koszyk": main_to(["Zapisz w logu wysyłek"]),
    "Zapisz w logu wysyłek": main_to(["Duży koszyk?"]),
    "Duży koszyk?": main_to(["Powiadom sprzedaż (Slack)"], []),
    "Zamówienie złożone (webhook)": main_to(["Znajdź koszyk"]),
    "Znajdź koszyk": main_to(["Odzyskany przez kampanię?"]),
    "Odzyskany przez kampanię?": main_to(["Oznacz jako odzyskany"], []),
    "Oznacz jako odzyskany": main_to(["Slack: koszyk odzyskany"]),
    "Gemini": {"ai_languageModel": [[{"node": "Napisz maila (AI)", "type": "ai_languageModel", "index": 0}]]},
    "Format maila (JSON)": {"ai_outputParser": [[{"node": "Napisz maila (AI)", "type": "ai_outputParser", "index": 0}]]},
}

workflow = {
    "name": "VitaForge – odzyskiwanie porzuconych koszyków (AI)",
    "nodes": nodes,
    "connections": connections,
    "settings": {"executionOrder": "v1", "timezone": "Europe/Warsaw"},
    "pinData": {},
}

out = ROOT / "workflow" / "vitaforge-porzucone-koszyki.json"
out.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Zapisano {out} ({len(nodes)} węzłów)")
