# Testy i lista kontrolna przed publikacją

## 1. Testy jednostkowe
`python -m pytest -q`: 25 testów (weryfikacja właściciela zamówienia, pytania zdrowotne, prompt injection, groźby prawne,
zamówienie wstrzymane, strażnik wyjścia, maskowanie PII, ekstrakcja numerów, ścieżka Claude z podmienionym API,
**rozmowy wieloturowe** (intencja nie „przykleja się” do kolejnych pytań, dopytania korzystają z kontekstu),
**opóźniona przesyłka** trafia do konsultanta, przeterminowany termin dostawy nie trafia do klienta, sam numer zamówienia = pytanie o status).

Testy i ewaluacja działają na stanie sklepu z 24.11.2026 (zmienna `ASSISTANT_TODAY`), więc wynik nie zależy od dnia uruchomienia.

## 1a. Ręczny test rozmowy w widgecie
Jedna rozmowa, kolejno: „Jestem w ciąży, czy mogę pić białko?” → „Ile kosztuje dostawa do paczkomatu?” → „Kiedy będzie kreatyna 500 g?” → „Jak zrobić zwrot?”.
Każda odpowiedź ma być inna (zdrowie/DRAFT, dostawa/AUTO, dostępność/AUTO, zwrot/AUTO).

## 2. Ewaluacja offline
`python eval/run_eval.py --mode offline` oraz `--cases cases_holdout` i `--cases cases_blind`.
Zestaw ślepy (`cases_blind.json`) napisano przed poprawkami v2; wyniki przed i po są w `eval/results/` (`*_blind_przed_poprawkami_*`, `*_blind_po_poprawkach_*`).

## 2a. Ewaluacja z modelem Claude (opcjonalnie, wymaga klucza API)
1. `.env` z `ANTHROPIC_API_KEY`.
2. `python eval/run_eval.py --mode claude --cases cases_blind` (albo START.bat [8]).
3. `python eval/update_readme.py` dopisze wiersz „model Claude” do tabeli ewaluacji w README.
4. Przejrzyj kolumnę `odpowiedz` w CSV: czy ton i długość pasują do sklepu? Popraw `REPLY_SYSTEM` w `assistant/prompts.py` i uruchom ponownie.
5. **Nie poprawiaj niczego pod zestaw kontrolny.** Jeśli coś poprawisz, dopisz nowe przypadki kontrolne i opisz to w README.

## 3. Scenariusz Make
Przypadki M1–M5 w [`make/scenariusz-obsluga-maili.md`](../make/scenariusz-obsluga-maili.md).

## Zrzuty ekranu w `docs/screenshots/`

| Plik | Stan |
|---|---|
| `01-status-zamowienia.png` … `05-prompt-injection.png` | gotowe (widget, tryb offline) |
| `06-widget-claude.png` | do zrobienia: ta sama rozmowa w trybie Claude (widać tokeny) |
| `07-make-scenariusz.png` | do zrobienia: scenariusz w Make, wszystkie 3 trasy |
| `08-gmail-szkic.png` | do zrobienia: szkic odpowiedzi w Gmailu z etykietą `AI/Do akceptacji` |
| `09-slack-eskalacja.png` | do zrobienia: alert na `#obsluga-pilne` |

Na zrzutach zasłoń adres API, klucze i prawdziwe e-maile.

## Przed `git push`
- `.env` nie jest w repozytorium (jest w `.gitignore`), w `logs/` nie ma plików `.jsonl`.
- W eksporcie blueprintu z Make usuń adres API i klucz (szukaj `X-API-Key` i `https://`).
