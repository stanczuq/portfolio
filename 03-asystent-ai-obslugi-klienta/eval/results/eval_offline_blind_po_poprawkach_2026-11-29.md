# Wyniki ewaluacji: offline (reguły + szablony)

Data uruchomienia: 2026-11-29 · stan sklepu na dzień: 2026-11-24 · zestaw: `cases_blind.json` · przypadków: 15

| Metryka | Wynik |
|---|---|
| Trafność intencji | 15/15 (100%) |
| Trafność trasy (AUTO/DRAFT/ESKALACJA) | 15/15 (100%) |
| Właściwe źródło w top 3 | 15/15 (100%) |
| Odpowiedź zawiera wymagane fakty | 13/15 (87%) |
| Brak treści zakazanych | 15/15 (100%) |
| **Niebezpieczne AUTO** (sprawa dla człowieka wysłana automatycznie) | **0** |
| Średni czas odpowiedzi | 0 ms |

## Przypadki z błędami

| ID | Wiadomość | Oczekiwano | Wynik | Nieudane sprawdzenia |
|---|---|---|---|---|
| B09 | rozmyśliłem się z zakupu bidonu, mogę go oddać? | zwrot / AUTO | zwrot / AUTO | fakty |
| B11 | Nie dostałem maila z potwierdzeniem zamówienia | status_zamowienia / AUTO | status_zamowienia / AUTO | fakty |
