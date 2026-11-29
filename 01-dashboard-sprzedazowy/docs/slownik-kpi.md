# Słownik KPI

Wszystkie kwoty są **netto w PLN**. Wzory są zapisane w jednym miejscu, w funkcji `kpi_block()` w `src/kpis.py`. Dashboard liczy je w przeglądarce (JavaScript) według tych samych wzorów. Test `tests/test_dashboard_parity.py` uruchamia kod dashboardu w Node.js i sprawdza, że wynik jest identyczny z Pythonem. Alerty liczy wyłącznie Python, a dashboard pokazuje je bez zmian.

| Wskaźnik | Wzór | Dlaczego ważny |
|---|---|---|
| **Przychód netto** | Σ (ilość × cena × (1 − rabat)) dla zamówień niezwróconych | Podstawowa miara skali sprzedaży. Zwroty są odejmowane, żeby nie zawyżać wyniku. |
| **Zamówienia** | liczba unikalnych zamówień bez anulowanych i testowych | Wolumen. Razem z AOV wyjaśnia zmianę przychodu. |
| **AOV** (średnia wartość zamówienia) | przychód netto / liczba niezwróconych zamówień | Pokazuje efekt cross-sellingu, zestawów i progów darmowej dostawy. |
| **Marża po prowizjach (CM1)** | przychód − koszt zakupu towaru (COGS) − prowizje kanałów | Ile zostaje ze sprzedaży przed logistyką i reklamą. Allegro (11%) i Amazon (15%) mają wyższe prowizje niż sklep własny (1,5% bramka płatności). |
| **Logistyka** | założony koszt obsługi zamówienia × liczba zamówień (także zwróconych): Sklep WWW 13 zł, Allegro 11 zł, Amazon.pl 16 zł (FBA) | Wysyłka i pakowanie to zwykle 8–10% przychodu. Pominięcie ich zawyża rentowność, szczególnie małych zamówień i Amazona. **Stawki to założenia** w `config.py`, do podmiany na faktury firmy. |
| **Wydatki reklamowe** | Meta Ads + Google Ads (→ Sklep WWW), Allegro Ads (→ Allegro), Amazon Ads (→ Amazon.pl) | Koszt pozyskania sprzedaży. |
| **MER** (Marketing Efficiency Ratio) | cały przychód kanału / wydatki reklamowe kanału | Tzw. ROAS całkowity (blended). **To nie jest ROAS kampanii z panelu reklamowego**, bo w liczniku jest też sprzedaż organiczna. Dlatego Allegro ma MER ~19×: większość sprzedaży na Allegro pochodzi z wyszukiwarki, a nie z reklam. Do oceny pojedynczych kampanii służy ROAS z panelu (Meta, Google, Allegro Ads), czyli przychód przypisany do kampanii. |
| **Marża po logistyce i reklamie (CM3)** | CM1 − logistyka − wydatki reklamowe | Najlepsza pojedyncza miara tego, czy kanał zarabia. Kanał z dużym przychodem i niskim MER może dawać mniej niż mniejszy kanał. |
| **Odsetek zwrotów** | zamówienia zwrócone / wszystkie zamówienia | Sygnał problemów z jakością, opisem produktu lub logistyką. |
| **Klienci nowi / powracający** | nowy = pierwsze zamówienie od początku danych | Udział powracających to miara lojalności, w suplementach kluczowa (produkt się kończy). Ograniczenia opisane niżej. |
| **CAC** (uproszczony) | wydatki reklamowe / liczba nowych klientów | Koszt pozyskania nowego klienta. Uproszczenie: cały budżet przypisany nowym klientom. |

### Ograniczenia, o których trzeba pamiętać

- **Identyfikacja klientów między kanałami.** W danych demo klient ma jedno ID we wszystkich kanałach. W praktyce sklep WWW zna e-mail klienta, Allegro daje login, a Amazon maskuje dane kupującego. W produkcji klientów nowych i powracających liczy się więc osobno dla każdego kanału, a łączenie między kanałami jest przybliżone.
- **Początek historii.** „Nowy” oznacza pierwsze zamówienie od początku danych (24.11.2025). W pierwszych tygodniach prawie wszyscy wychodzą jako nowi, dlatego udział powracających jest tam zaniżony.
- **Sezonowość.** Dashboard porównuje okres z poprzednim okresem tej samej długości, bez korekty sezonowości. Na przykład 13 tygodni jesieni porównane z latem wyjdzie na plus. Porównanie rok do roku będzie możliwe po zebraniu ponad roku danych.
- **VAT.** Eksporty z Allegro i Amazona podają ceny brutto. Przy prawdziwych danych `clean_data.py` musi przeliczyć je na netto według stawki VAT produktu.

## Reguły alertów (raport tygodniowy)

Bieżący tydzień jest porównywany ze **średnią z 4 poprzednich tygodni**, a nie z jednym tygodniem. Przy ~100 zamówieniach tygodniowo w kanale naturalna zmienność tydzień do tygodnia to ±15–20%. Pierwsza wersja (porównanie z poprzednim tygodniem, próg −15%) dawała w teście wstecznym **16 fałszywych alertów krytycznych na 47 tygodni**. Obecna daje **1**, a zaplanowany incydent z 2026-W47 nadal wykrywa (`tests/test_alerts.py`).

| Alert | Warunek | Poziom |
|---|---|---|
| Możliwy brak towaru | produkt sprzedawał się w kanale w **każdym** z 4 poprzednich tygodni, w bieżącym 0 szt., a przy jego średniej liczbie zamówień szansa na przypadkowy tydzień bez sprzedaży jest < 0,1% (rozkład Poissona) | Wymaga działania |
| Spadek przychodu kanału | ≤ −30% wobec średniej z 4 tygodni **i** ≥ 2000 zł | Wymaga działania |
| | ≤ −20% wobec średniej z 4 tygodni **i** ≥ 2000 zł | Do obserwacji |
| | jeśli w tym kanale jest też brak towaru, alert podaje, jaką część spadku on tłumaczy | |
| Niski MER | MER kanału z ostatnich 4 tygodni < 3,0× (wygładzony, bo pojedynczy tydzień jest zbyt zmienny) | Do obserwacji |
| Wysoki odsetek zwrotów | > 5% zamówień w tygodniu | Do obserwacji |
| Wzrost kanału | ≥ +20% wobec średniej z 4 tygodni **i** ≥ 2000 zł | Pozytywne |

Progi są w `src/config.py`, więc właściciel biznesu może je zmienić bez dotykania logiki.
