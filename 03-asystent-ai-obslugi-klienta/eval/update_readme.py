"""Dopisuje wynik ewaluacji z modelem Claude (ślepy zestaw) jako wiersz tabeli „Jak sprawdziłem jakość” w README.md.

    python eval/run_eval.py --mode claude --cases cases_blind
    python eval/update_readme.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "eval" / "results"
COLUMNS = ["Trafność intencji", "Trafność trasy", "Właściwe źródło w top 3", "Odpowiedź zawiera wymagane fakty",
           "**Niebezpieczne AUTO**"]
ANCHOR = "| Nowy zestaw (15), **po poprawkach**"
LABEL = "| Nowy zestaw (15), **model Claude**"


def metrics(md: Path) -> list[str]:
    found = {}
    for line in md.read_text(encoding="utf-8").splitlines():
        for col in COLUMNS:
            if line.startswith(f"| {col}"):
                val = line.rstrip(" |").split("|")[-1].strip()
                m = re.search(r"\((\d+%)\)", val)
                found[col] = m.group(1) if m else val
    return [found.get(c, "?") for c in COLUMNS]


def main() -> None:
    files = sorted(RES.glob("eval_claude_blind_*.md"))
    if not files:
        print("Brak wyników eval_claude_blind_*.md. Najpierw: python eval/run_eval.py --mode claude --cases cases_blind")
        return
    vals = metrics(files[-1])
    row = f"{LABEL} | ten sam test, silnik AI | " + " | ".join(vals) + " |"
    readme = ROOT / "README.md"
    lines = [l for l in readme.read_text(encoding="utf-8").splitlines() if not l.startswith(LABEL)]
    idx = next((i for i, l in enumerate(lines) if l.startswith(ANCHOR)), None)
    if idx is None:
        print("Nie znalazłem tabeli ewaluacji w README.md.")
        return
    lines.insert(idx + 1, row)
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"README zaktualizowane wynikami z {files[-1].name}: {vals}")


if __name__ == "__main__":
    main()
