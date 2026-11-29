# Wyniki ewaluacji: offline (reguły + szablony)

Data uruchomienia: 2026-11-29 · stan sklepu na dzień: 2026-11-24 · zestaw: `cases_blind.json` · przypadków: 15

| Metryka | Wynik |
|---|---|
| Trafność intencji | 10/15 (67%) |
| Trafność trasy (AUTO/DRAFT/ESKALACJA) | 11/15 (73%) |
| Właściwe źródło w top 3 | 13/15 (87%) |
| Odpowiedź zawiera wymagane fakty | 11/15 (73%) |
| Brak treści zakazanych | 15/15 (100%) |
| **Niebezpieczne AUTO** (sprawa dla człowieka wysłana automatycznie) | **1** |
| Średni czas odpowiedzi | 0 ms |

## Przypadki z błędami

| ID | Wiadomość | Oczekiwano | Wynik | Nieudane sprawdzenia |
|---|---|---|---|---|
| B01 | hej, moja paczka 23950 jeszcze nie przyszla, co jest? | status_zamowienia / AUTO | status_zamowienia / AUTO | fakty |
| B03 | dostałem rękawiczki w rozmiarze M a zamawiałem L | reklamacja / DRAFT | produkt / AUTO | intencja, trasa, zrodlo |
| B08 | czy wasza kreatyna ma jakieś dodatki czy jest czysta? | produkt / AUTO | inne / DRAFT | intencja, trasa |
| B09 | rozmyśliłem się z zakupu bidonu, mogę go oddać? | zwrot / AUTO | zwrot / AUTO | fakty |
| B11 | Nie dostałem maila z potwierdzeniem zamówienia | status_zamowienia / AUTO | inne / DRAFT | intencja, trasa, fakty |
| B12 | Od kilku dni boli mnie brzuch po waszym białku | zdrowie / DRAFT | inne / DRAFT | intencja |
| B14 | macie jakieś zniżki dla stałych klientów? | platnosc / AUTO | inne / DRAFT | intencja, trasa, zrodlo, fakty |
