"""Raport dla kierownika obsługi klienta z logu zgłoszeń (`logs/zgloszenia.jsonl`).

Odpowiada na pytania biznesu, a nie programisty:
  ile spraw asystent załatwia sam, ile czasu oszczędza zespołowi,
  o co klienci pytają najczęściej, gdzie są problemy (zły nastrój, eskalacje, flagi bezpieczeństwa)
  i jakie niedostępne produkty klienci chcą kupić (sygnał dla zakupów).

    python analytics/raport_zgloszen.py                  # raport z prawdziwego logu
    python analytics/raport_zgloszen.py --demo           # przepuszcza 45 wiadomości testowych i robi raport przykładowy
    python analytics/raport_zgloszen.py --price-in 1 --price-out 5   # + koszt modelu (USD za 1 mln tokenów)

Szacunek oszczędzonego czasu opiera się na ZAŁOŻENIACH podanych w raporcie (do zmiany parametrami).
"""
import argparse
import json
import os
import statistics
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import config  # noqa: E402

ROUTE_LABELS = {"AUTO": "wysłane automatycznie", "DRAFT": "szkic do akceptacji", "ESKALACJA": "przejęte przez konsultanta"}
SENTIMENT_ORDER = ["pozytywny", "neutralny", "negatywny", "zly"]


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def demo_log() -> Path:
    """Przepuszcza wiadomości z obu zestawów ewaluacji przez asystenta (offline) do tymczasowego logu."""
    os.environ.setdefault("ASSISTANT_TODAY", "2026-11-30")   # dzień, w którym #23950 jest już opóźnione
    from assistant.assistant import Assistant
    tmp = Path(tempfile.mkdtemp()) / "zgloszenia_demo.jsonl"
    config.LOG_FILE = tmp
    bot = Assistant(mode="offline", log=True)
    for name in ("cases", "cases_holdout"):
        for c in json.load(open(ROOT / "eval" / f"{name}.json", encoding="utf-8")):
            bot.handle(c["message"], c["email"], channel="test")
    return tmp


def pct(a: int, b: int) -> str:
    return f"{a / b * 100:.0f}%" if b else "–"


def build(entries: list[dict], args) -> str:
    from assistant.store import Store
    names = {sku: p.name for sku, p in Store(config.DATA_DIR).products.items()}
    n = len(entries)
    if not n:
        return "# Raport zgłoszeń\n\nBrak zgłoszeń w logu."
    routes = Counter(e["route"] for e in entries)
    intents = Counter(e["intent"] for e in entries)
    sentiments = Counter(e["sentiment"] for e in entries)
    channels = Counter(e.get("kanal", "?") for e in entries)
    unavailable = Counter(sku for e in entries for sku in e.get("produkty_niedostepne", []))
    flags = Counter(f.split(":")[0] for e in entries for f in e.get("flags", []))
    reasons = Counter(r.split(" (")[0] for e in entries if e["route"] != "AUTO" for r in e["reasons"])

    # Szkic przy nierozpoznanej intencji to tylko „przekazaliśmy konsultantowi”: liczymy go jak eskalację (ostrożnie).
    useful_drafts = sum(1 for e in entries if e["route"] == "DRAFT" and e["intent"] != "inne")
    saved = (routes["AUTO"] * args.min_manual + useful_drafts * (args.min_manual - args.min_review)
             + (routes["DRAFT"] - useful_drafts + routes["ESKALACJA"]) * args.min_triage)
    manual_total = n * args.min_manual
    lat = [e["latency_ms"] for e in entries]
    t_in = sum(e["tokens"]["input_tokens"] for e in entries)
    t_out = sum(e["tokens"]["output_tokens"] for e in entries)
    days = sorted({e["czas"][:10] for e in entries})

    md = [
        "# Raport zgłoszeń · asystent AI obsługi klienta VitaForge", "",
        f"Okres: {days[0]} – {days[-1]} · zgłoszeń: **{n}** · kanały: " + ", ".join(f"{k} {v}" for k, v in channels.most_common()),
        f"Wygenerowano: {datetime.now():%Y-%m-%d %H:%M}" + (" · **dane przykładowe (wiadomości testowe)**" if args.demo else ""), "",
        "## Najważniejsze liczby", "",
        "| Wskaźnik | Wartość |", "|---|---|",
        f"| Sprawy załatwione bez człowieka (AUTO) | **{routes['AUTO']} z {n} ({pct(routes['AUTO'], n)})** |",
        f"| Szkice do akceptacji (DRAFT) | {routes['DRAFT']} ({pct(routes['DRAFT'], n)}) |",
        f"| Przejęte od razu przez konsultanta (ESKALACJA) | {routes['ESKALACJA']} ({pct(routes['ESKALACJA'], n)}) |",
        f"| Szacowany oszczędzony czas zespołu | **{saved / 60:.1f} h z {manual_total / 60:.1f} h ({pct(saved, manual_total)})** |",
        f"| Klienci zdenerwowani lub niezadowoleni | {sentiments['negatywny'] + sentiments['zly']} ({pct(sentiments['negatywny'] + sentiments['zly'], n)}) |",
        f"| Flagi bezpieczeństwa | {sum(flags.values())} |",
        f"| Czas odpowiedzi (mediana / maks.) | {statistics.median(lat):.0f} ms / {max(lat)} ms |",
    ]
    if t_in or t_out:
        line = f"| Tokeny modelu (wejście / wyjście) | {t_in:,} / {t_out:,}".replace(",", " ")
        if args.price_in is not None and args.price_out is not None:
            cost = t_in / 1e6 * args.price_in + t_out / 1e6 * args.price_out
            line += f" · koszt ≈ ${cost:.4f} (${cost / n:.5f} na zgłoszenie)"
        md.append(line + " |")

    insights = []
    if intents["inne"] / n >= 0.1:
        insights.append(f"{pct(intents['inne'], n)} wiadomości ma nierozpoznaną intencję: to główne źródło pracy ręcznej. "
                        "Tu największy zysk da model językowy (tryb Claude) albo rozbudowa reguł.")
    top_reason = reasons.most_common(1)
    if top_reason:
        insights.append(f"Najczęstszy powód przekazania do człowieka: „{top_reason[0][0]}” ({top_reason[0][1]}×).")
    if unavailable:
        sku, c = unavailable.most_common(1)[0]
        insights.append(f"Klienci {c}× pytali o niedostępny produkt {names.get(sku, sku)}: sygnał dla zakupów, żeby przyspieszyć dostawę.")
    delayed = reasons.get("przesyłka opóźniona", 0)
    if delayed:
        insights.append(f"Pytania o opóźnione przesyłki: {delayed}. Warto sprawdzić terminowość przewoźnika.")
    if insights:
        md += ["", "## Wnioski", ""] + [f"- {i}" for i in insights]

    md += ["", "## O co pytają klienci", "", "| Intencja | Zgłoszeń | Udział | Z tego AUTO |", "|---|---|---|---|"]
    for intent, c in intents.most_common():
        auto = sum(1 for e in entries if e["intent"] == intent and e["route"] == "AUTO")
        md.append(f"| {intent} | {c} | {pct(c, n)} | {pct(auto, c)} |")

    md += ["", "## Dlaczego sprawy trafiły do człowieka", "", "| Powód | Zgłoszeń |", "|---|---|"]
    md += [f"| {r} | {c} |" for r, c in reasons.most_common()] or ["| – | 0 |"]

    md += ["", "## Popyt na niedostępne produkty (dla działu zakupów)", ""]
    if unavailable:
        md += ["| Produkt | SKU | Pytań klientów |", "|---|---|---|"] + [f"| {names.get(s, s)} | {s} | {c} |" for s, c in unavailable.most_common()]
    else:
        md.append("Brak pytań o niedostępne produkty.")

    md += ["", "## Nastrój klientów", "", " · ".join(f"{s}: {sentiments.get(s, 0)}" for s in SENTIMENT_ORDER)]
    if flags:
        md += ["", "## Flagi bezpieczeństwa", "", "| Flaga | Liczba |", "|---|---|"] + [f"| {f} | {c} |" for f, c in flags.most_common()]

    esc = [e for e in entries if e["route"] == "ESKALACJA"]
    if esc:
        md += ["", "## Eskalacje do przejrzenia (dane osobowe zamaskowane)", "", "| Czas | Intencja | Powód | Wiadomość |", "|---|---|---|---|"]
        md += [f"| {e['czas'][11:16]} | {e['intent']} | {e['reasons'][0]} | {e['wiadomosc'][:90].replace('|', '/')} |" for e in esc]

    md += ["", "## Założenia szacunku czasu", "",
           f"- ręczna obsługa jednej wiadomości: {args.min_manual} min (przeczytanie, sprawdzenie zamówienia/magazynu, odpowiedź),",
           f"- akceptacja gotowego szkicu (DRAFT): {args.min_review} min; szkic przy nierozpoznanej intencji liczony jak eskalacja,",
           f"- eskalacja: oszczędzone {args.min_triage} min (sprawa przychodzi sklasyfikowana, z kontekstem i powodem).",
           "Założenia warto zastąpić zmierzonym czasem obsługi u klienta (parametry `--min-manual`, `--min-review`, `--min-triage`)."]
    return "\n".join(md) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="raport przykładowy z wiadomości testowych")
    ap.add_argument("--log", type=Path, default=config.LOG_FILE)
    ap.add_argument("--out", type=Path, help="plik wynikowy .md (domyślnie: logs/raport_zgloszen.md lub docs/ dla --demo)")
    ap.add_argument("--min-manual", type=float, default=6)
    ap.add_argument("--min-review", type=float, default=2)
    ap.add_argument("--min-triage", type=float, default=1)
    ap.add_argument("--price-in", type=float, help="USD za 1 mln tokenów wejściowych")
    ap.add_argument("--price-out", type=float, help="USD za 1 mln tokenów wyjściowych")
    args = ap.parse_args()

    log = demo_log() if args.demo else args.log
    out = args.out or (ROOT / "docs" / "raport-zgloszen-przyklad.md" if args.demo else ROOT / "logs" / "raport_zgloszen.md")
    report = build(load(log), args)
    out.parent.mkdir(exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Zapisano: {out}")


if __name__ == "__main__":
    main()
