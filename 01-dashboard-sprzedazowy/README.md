# Dashboard sprzedażowy z automatycznym raportem tygodniowym

**Automatyzacja raportowania dla sklepu e-commerce sprzedającego w 3 kanałach (Sklep WWW, Allegro, Amazon.pl)**

Python · pandas · HTML/SVG · Make · GitHub Actions · pytest

![Dashboard](docs/screenshots/dashboard_hero.png)

> Dane pochodzą z fikcyjnego sklepu z suplementami **VitaForge**. Generator tworzy realistyczny rok sprzedaży:
> sezonowość, Black Friday, rosnący kanał Amazon, klientów powracających, zwroty, wydatki reklamowe
> oraz typowe błędy w eksportach z marketplace'ów. Projekt był budowany i testowany na tych danych demo.

---

## Problem biznesowy

Właściciel sklepu sprzedającego jednocześnie na własnej stronie, Allegro i Amazonie co poniedziałek:

- ręcznie pobiera eksporty z trzech paneli i z kont reklamowych,
- skleja je w Excelu, poprawia formaty dat, przecinki, duplikaty,
- liczy przychód i marżę, za każdym razem trochę inaczej,
- **dowiaduje się o problemach z opóźnieniem**, np. że bestseller nie sprzedaje się na Allegro od tygodnia, bo skończył się towar albo wygasła oferta.

Takie raportowanie zajmuje kilka godzin tygodniowo, liczby są niespójne, a decyzje zapadają za późno.

## Rozwiązanie

Pipeline uruchamiany jednym poleceniem (i jako workflow w GitHub Actions):

1. **czyści i łączy dane** z trzech kanałów sprzedaży i czterech platform reklamowych (z raportem jakości danych),
2. **liczy KPI według jednej definicji**: przychód, marża po prowizjach (CM1), koszty logistyki, MER, marża po logistyce i reklamie (CM3), zwroty, klienci powracający,
3. **wykrywa problemy regułami biznesowymi**: braki towaru, spadki kanałów, niski MER, wysokie zwroty; każdy tydzień jest porównywany ze średnią z 4 poprzednich, a reguły są sprawdzone testem wstecznym na całym roku,
4. **aktualizuje interaktywny dashboard** (filtry okresu, kanału i kategorii, porównanie z poprzednim okresem, alerty tygodnia),
5. **generuje raport PDF i e-mail** z rekomendowanymi działaniami,
6. **uruchamia testy**, a dopiero potem **przekazuje raport do Make**, na to samo konto co [automatyzacja zamówień](../02-automatyzacja-zamowien-make). Make sprawdza produkty z alertu braku towaru w zakładce `Magazyn` prowadzonej przez tamtą automatyzację, a potem wysyła e-mail z PDF, podsumowanie na Slacku (#sprzedaz) i zapisuje wiersz w historii KPI w Google Sheets.

### Przykład: co wyłapał raport za tydzień 2026-W47

| | |
|---|---|
| 🔴 **Możliwy brak towaru: Kreatyna monohydrat 500 g (Allegro)** | wcześniej ~20 szt. (1 620 zł) tygodniowo, w tym tygodniu 0 szt. |
| 🟡 **Spadek przychodu: Allegro −21% vs średnia 4 tyg.** | 11 230 zł wobec średnio 14 176 zł; brak kreatyny tłumaczy ok. 55% spadku |

Make dopisuje do e-maila i wiadomości na Slacku stan z magazynu prowadzonego przez [automatyzację zamówień](../02-automatyzacja-zamowien-make): *KRE-500: stan w magazynie 0 szt.* Alert z danych sprzedażowych zostaje potwierdzony danymi operacyjnymi.

Raport nie tylko mówi „mamy spadek”, ale też liczy, jaką jego część tłumaczy konkretna przyczyna. Sam spadek Allegro mieści się jeszcze w normalnej zmienności tego kanału, więc jest oznaczony jako „do obserwacji”. Alertem krytycznym jest brak towaru, bo przy dotychczasowej sprzedaży tydzień bez zamówień zdarza się przypadkiem rzadziej niż raz na 1000 tygodni. Właściciel dostaje konkretne zadanie „sprawdź stan magazynowy i ofertę”, a nie tabelę do samodzielnej analizy.

<table><tr>
<td width="50%"><img src="docs/screenshots/raport_pdf.png" alt="Raport PDF"></td>
<td width="50%"><img src="docs/screenshots/email_raport.png" alt="E-mail z raportem"></td>
</tr><tr><td align="center">Raport PDF (2 strony A4)</td><td align="center">E-mail do wysyłki przez Make</td></tr></table>

### Jak dobrałem progi alertów: test wsteczny

Pierwsza wersja porównywała tydzień z poprzednim tygodniem. Uruchomiona wstecz na wszystkich 47 tygodniach dała **16 fałszywych alertów krytycznych**, czyli alarm „wymaga działania” średnio co 3 tygodnie bez powodu. Przy ~100 zamówieniach tygodniowo w kanale zmienność ±15–20% jest normalna. Po zmianach (średnia z 4 tygodni, dwa poziomy spadku, brak towaru liczony z rozkładu Poissona) został **1 fałszywy alert krytyczny w roku**, a prawdziwy incydent z W47 nadal jest wykrywany. Pilnuje tego `tests/test_alerts.py`.

## Efekt

| Przed | Po |
|---|---|
| kilka godzin ręcznej pracy co tydzień | raport generowany automatycznie, człowiek tylko czyta alerty |
| różne wersje „przychodu” w różnych arkuszach | jedna definicja KPI w kodzie (`src/kpis.py`), a test pilnuje, że dashboard pokazuje te same liczby |
| problemy widoczne po fakcie | alerty z konkretnym działaniem, potwierdzone stanem magazynu, bez zalewu fałszywych alarmów |
| brak wiedzy, który kanał naprawdę zarabia | marża po prowizjach, logistyce i reklamie dla każdego kanału |

Przykładowy wniosek z danych (cały rok): sklep WWW przynosi najwięcej przychodu (52%), ale przy MER ~3,6× i wysokich kosztach reklamy zostawia ~17% przychodu po wszystkich kosztach zmiennych. Allegro ma 36% przychodu, ale **~33% marży po logistyce i reklamie** i daje ponad połowę całej marży firmy. Amazon (~13%) jest najmniej rentowny przez prowizję 15% i opłaty FBA.

> **MER ≠ ROAS kampanii.** MER to cały przychód kanału podzielony przez wydatki reklamowe kanału. Allegro ma MER ~19×, bo większość sprzedaży na Allegro jest organiczna. Do oceny pojedynczych kampanii służy ROAS z panelu reklamowego. Szczegóły w [słowniku KPI](docs/slownik-kpi.md).

---

## Dashboard

Otwórz `dashboard/index.html` w przeglądarce. Działa offline, bez serwera i bez instalacji.

- **Alerty tygodnia** z raportu poniedziałkowego (liczone w Pythonie, te same co w PDF i e-mailu)
- **Filtry**: okres (7 dni / 4 / 13 / 26 / 52 tygodnie), kanały, kategoria produktu
- **6 KPI** ze zmianą względem poprzedniego okresu tej samej długości: przychód, zamówienia, AOV, MER, marża po logistyce i reklamie, zwroty
- **Trend przychodu** według kanału (dziennie lub tygodniowo, zależnie od okresu) z tooltipem
- **Kanały**: udział, marża, MER, AOV oraz tabela rentowności CM1 → logistyka → reklama → CM3
- **Top 10 produktów** ze zmianą do poprzedniego okresu
- **Kategorie**: przychód i marża %
- **Heatmapa** dzień tygodnia × godzina, czyli kiedy wysyłać newsletter i kampanie
- **Klienci nowi i powracający** tydzień po tygodniu
- Tryb jasny i ciemny, paleta kolorów sprawdzona pod kątem daltonizmu, układ responsywny

![Dashboard – tydzień, tryb ciemny](docs/screenshots/dashboard_7dni_ciemny.png)

## Uruchomienie

```bash
pip install -r requirements.txt
python run_all.py            # dane demo → czyszczenie → dashboard → raport → Make (dry run)
python -m pytest -q tests    # testy: czyszczenie, test wsteczny alertów, zgodność dashboardu z raportem
```

Wymagany Python 3.10+. Do wygenerowania PDF potrzebny jest Google Chrome lub Chromium (bez niego powstanie wersja HTML gotowa do druku). Test zgodności dashboardu wymaga Node.js (bez niego jest pomijany).

```bash
python run_all.py --week 2026-W46      # raport za wybrany tydzień
python run_all.py --skip-generate      # na eksportach wgranych do data/raw/ (tak działa harmonogram)
python run_all.py --skip-notify        # bez wysyłki do Make
MAKE_WEBHOOK_URL=https://hook.eu1.make.com/... python src/notify.py   # faktyczna wysyłka do Make
```

Bez `MAKE_WEBHOOK_URL` krok wysyłki działa w trybie *dry run* i tylko pokazuje, co zostałoby wysłane.

Test na żywo (29.11.2026): workflow w GitHub Actions → testy 10/10 → Make odpowiedział po 3,5 s (9 operacji). E-mail z PDF, wiadomość na Slacku i wiersz w historii KPI doszły, a alert braku kreatyny został potwierdzony stanem magazynu (0 szt.). Szczegóły w [`automation/make-scenariusz.md`](automation/make-scenariusz.md).

### Harmonogram (GitHub Actions)

Workflow jest w `.github/workflows/dashboard-weekly-report.yml` w katalogu głównym repo. W portfolio działa w **trybie demo**: uruchamia się tylko ręcznie (Actions → *Run workflow*), przelicza dane z `data/raw/`, uruchamia testy i commituje odświeżony dashboard oraz raport. Harmonogram tygodniowy i wysyłka do Make (e-mail, Slack) są wyłączone, żeby nic nie wychodziło na zewnątrz; włącza się je, dodając z powrotem `schedule` (`cron: "0 6 * * 1"`, poniedziałek 7:00) i krok `python src/notify.py` z sekretem `MAKE_WEBHOOK_URL`. Na danych demo raport zawsze dotyczy ostatniego tygodnia w danych (2026-W47). W produkcji `data/raw/` zasila codzienny scenariusz Make (opis w `automation/make-scenariusz.md`), a `run_all.py` ostrzega, gdy dane są starsze niż tydzień.

## Struktura projektu

```
├── run_all.py                    # cały pipeline jednym poleceniem
├── src/
│   ├── config.py                 # kanały, prowizje, koszty logistyki, progi alertów
│   ├── generate_data.py          # generator realistycznych danych demo
│   ├── clean_data.py             # czyszczenie + raport jakości danych
│   ├── kpis.py                   # definicje KPI i reguły alertów (jedno źródło prawdy)
│   ├── build_dashboard.py        # buduje dashboard/index.html
│   ├── build_report.py           # raport PDF, e-mail HTML, summary.json
│   ├── notify.py                 # wysyłka do webhooka Make
│   └── templates/dashboard_template.html
├── tests/                        # czyszczenie, test wsteczny alertów, zgodność dashboard = raport
├── data/
│   ├── raw/                      # „brudne” eksporty: zamówienia, katalog, wydatki reklamowe
│   └── processed/                # dane po czyszczeniu + data_quality_report.md
├── dashboard/index.html          # gotowy dashboard
├── reports/2026-W47/             # przykładowy raport: PDF, HTML, e-mail, JSON
├── automation/make-scenariusz.md # scenariusze Make moduł po module
└── docs/                         # architektura, słownik KPI, opis do CV, zrzuty ekranu
```

## Czyszczenie danych

Surowy eksport zawiera błędy typowe dla integracji z marketplace'ami. Wynik z ostatniego uruchomienia:

| Krok | Wierszy |
|---|---:|
| Usunięte duplikaty (podwójny eksport) | 287 |
| Usunięte zamówienia testowe | 14 |
| Pominięte pozycje anulowanych zamówień | 457 |
| Ujednolicone daty `DD.MM.RRRR` → ISO | 1 575 |
| Ujednolicone nazwy kanałów (wielkość liter, spacje) | 1 376 |
| Odtworzony brakujący kanał z numeru zamówienia | 108 |
| Poprawione ceny z przecinkiem dziesiętnym (Allegro) | 8 175 |
| Oczyszczone nazwy produktów | 1 157 |

Pełny raport: [`data/processed/data_quality_report.md`](data/processed/data_quality_report.md)

## Dokumentacja

- [Architektura i decyzje projektowe](docs/architektura.md)
- [Słownik KPI, reguły alertów i ograniczenia danych](docs/slownik-kpi.md)
- [Scenariusze Make, moduł po module](automation/make-scenariusz.md)

## Czego dotyczy ten projekt (kompetencje)

- **Analiza biznesowa e-commerce**: dobór KPI pod decyzje (CM1/CM3, MER vs ROAS, zwroty, retencja), świadomość ograniczeń danych
- **Data engineering w małej skali**: ETL w pandas, walidacja i raport jakości danych, jedno źródło prawdy dla metryk
- **Weryfikacja własnej pracy**: test wsteczny reguł alertów, test zgodności dashboardu z raportem, testy w harmonogramie przed wysyłką
- **Automatyzacja procesów**: harmonogram w GitHub Actions, webhook, scenariusz Make (router, filtry, iterator, obsługa błędów)
- **Wizualizacja danych**: dashboard bez bibliotek BI, czytelne wykresy, dostępność, tryb ciemny
- **Myślenie produktowe**: raport mówi, *co zrobić*, a nie tylko *co się stało*

## Ograniczenia i możliwe rozszerzenia

- Dane są demonstracyjne. Podłączenie prawdziwych API (Shopify, Allegro REST, Amazon SP-API) jest opisane w `automation/make-scenariusz.md`, a eksporty z marketplace'ów trzeba przeliczyć z cen brutto na netto.
- Koszty logistyki to założenia na zamówienie (`config.py`), do zastąpienia fakturami przewoźnika i raportem opłat FBA.
- Klienci powracający: w produkcji liczeni osobno dla każdego kanału (Amazon maskuje dane kupującego).
- Alert *przed* brakiem towaru (dni zapasu z zakładki `Magazyn`), a nie tylko potwierdzenie stanem po tygodniu zerowej sprzedaży.
- Kohorty zakupów powtórnych (30/60/90 dni) i LTV:CAC, kluczowe dla produktów, które się kończą.
- Porównanie rok do roku po zebraniu ponad roku danych (obecne porównania nie korygują sezonowości).
- Komentarz do raportu generowany przez LLM (Claude / GPT) na podstawie `summary.json`.

---

<details>
<summary><b>English summary</b></summary>

**Sales dashboard with an automated weekly report** for a multi-channel e-commerce store (own web shop, Allegro, Amazon.pl).
A Python/pandas pipeline cleans messy marketplace exports (duplicates, mixed date formats, decimal commas, test orders),
computes KPIs from a single definition (net revenue, contribution margin after channel fees (CM1), after fulfilment and ads (CM3),
MER, return rate, returning customers) and detects issues with business rules (likely stock-outs, channel revenue drops, low MER).
Alerts compare each week with a 4-week baseline. A backtest over the full year cut false critical alerts from 16 to 1 while still catching
the planted stock-out. It produces a self-contained interactive HTML dashboard (no BI licence, works offline; a test runs the dashboard's JS in Node
and checks it matches the Python numbers), a 2-page PDF report with recommended actions, and an HTML email. A GitHub Actions workflow runs the pipeline and tests (manual trigger in this demo; in production it runs weekly
and posts the results to a Make webhook shared with the order-automation project: Make confirms stock-out alerts against the live inventory sheet, then emails the PDF, posts to Slack and logs KPIs to Google Sheets). Demo data is generated for a fictional supplements store.
</details>

**Autor:** Patryk Stańczuk · projekt portfolio
