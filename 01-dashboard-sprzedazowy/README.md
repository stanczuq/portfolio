# Cotygodniowy raport sprzedaży z dashboardem

**Sklep sprzedaje na własnej stronie, na Allegro i na Amazonie. Zamiast co tydzień ręcznie sklejać dane w Excelu, właściciel dostaje gotowy raport: co się zmieniło, gdzie sklep naprawdę zarabia i czego zaczyna brakować w magazynie.**

Python · Make · GitHub Actions · Gmail · Slack

![Dashboard](docs/screenshots/dashboard_hero.png)

🌐 **Dashboard na żywo: https://stanczuq.github.io/portfolio/01-dashboard-sprzedazowy/dashboard/**

> Dane pochodzą z fikcyjnego sklepu z suplementami **VitaForge**. Program generuje realistyczny rok sprzedaży:
> sezonowość, Black Friday, rosnący kanał Amazon, powracających klientów, zwroty, wydatki na reklamę
> oraz typowe błędy w plikach eksportowanych z marketplace'ów.

---

## W skrócie

| | |
|---|---|
| **Problem** | Co tydzień kilka godzin ręcznego łączenia danych z trzech kanałów sprzedaży, liczby niespójne, a problemy widać z opóźnieniem. |
| **Rozwiązanie** | Program sam zbiera i porządkuje dane, liczy wyniki zawsze według tych samych zasad, wykrywa problemy i przygotowuje dashboard, raport PDF oraz maila. |
| **Efekt** | Raport bez ręcznej pracy, z konkretnymi zadaniami do wykonania. Na danych z całego roku liczba fałszywych alarmów spadła z 16 do 1. |

## Problem

Właściciel sklepu, który sprzedaje jednocześnie na własnej stronie, na Allegro i na Amazonie, co poniedziałek:

- ręcznie pobiera pliki z trzech paneli sprzedażowych i z kont reklamowych,
- łączy je w Excelu, poprawia formaty dat, przecinki i powtórzone wiersze,
- liczy przychód i zysk, za każdym razem trochę inaczej,
- **dowiaduje się o problemach z opóźnieniem**, np. że bestseller od tygodnia nie sprzedaje się na Allegro, bo skończył się towar albo wygasła oferta.

Takie raportowanie zajmuje kilka godzin tygodniowo, liczby się nie zgadzają, a decyzje zapadają za późno.

## Jak to działa

Całość uruchamia się jednym poleceniem:

1. **Porządkuje dane** z trzech kanałów sprzedaży i czterech platform reklamowych: usuwa duplikaty i zamówienia testowe, ujednolica daty, ceny i nazwy. Każda poprawka jest zapisywana w raporcie jakości danych.
2. **Liczy najważniejsze wskaźniki zawsze tak samo**: przychód, zysk po prowizjach, kosztach wysyłki i reklamy, zwroty, powracających klientów.
3. **Wykrywa problemy**: braki towaru, spadki sprzedaży w kanale, zbyt drogą reklamę, dużo zwrotów. Każdy tydzień jest porównywany ze średnią z czterech poprzednich.
4. **Odświeża interaktywny dashboard** z filtrami okresu, kanału i kategorii.
5. **Przygotowuje raport PDF i maila** z listą rzeczy do zrobienia.
6. **Przekazuje raport do Make**, na to samo konto co [automatyzacja zamówień](../02-automatyzacja-zamowien-make). Make sprawdza w magazynie produkty, których podobno brakuje, a potem wysyła maila z PDF, krótkie podsumowanie na Slacku i zapisuje wyniki w historii w Google Sheets.

> W portfolio raport działa w **trybie demo**: uruchamia się tylko ręcznie i niczego nie wysyła na zewnątrz.

### Przykład: co wyłapał raport za tydzień 47

| | |
|---|---|
| 🔴 **Prawdopodobny brak towaru: kreatyna 500 g (Allegro)** | wcześniej ok. 20 szt. (1 620 zł) tygodniowo, w tym tygodniu 0 szt. |
| 🟡 **Spadek sprzedaży na Allegro o 21% względem średniej z 4 tygodni** | 11 230 zł zamiast średnio 14 176 zł; brak kreatyny odpowiada za ok. 55% spadku |

Make dopisuje do maila i wiadomości na Slacku stan z magazynu prowadzonego przez [automatyzację zamówień](../02-automatyzacja-zamowien-make): *KRE-500: stan w magazynie 0 szt.* Ostrzeżenie oparte na danych sprzedażowych zostaje więc potwierdzone przez dane z magazynu.

Raport nie mówi tylko „mamy spadek”. Liczy też, jaką część spadku tłumaczy konkretna przyczyna. Sam spadek na Allegro mieści się w normalnych wahaniach tego kanału, więc jest oznaczony jako „do obserwacji”. Pilny jest brak towaru: przy dotychczasowej sprzedaży tydzień bez żadnego zamówienia zdarza się przypadkiem rzadziej niż raz na 1000 tygodni. Właściciel dostaje konkretne zadanie: „sprawdź stan magazynu i ofertę”, a nie tabelę do samodzielnej analizy.

<table><tr>
<td width="50%"><img src="docs/screenshots/raport_pdf.png" alt="Raport PDF"></td>
<td width="50%"><img src="docs/screenshots/email_raport.png" alt="Mail z raportem"></td>
</tr><tr><td align="center">Raport PDF (2 strony A4)</td><td align="center">Mail z raportem</td></tr></table>

### Jak ograniczyłem fałszywe alarmy

Pierwsza wersja porównywała każdy tydzień tylko z poprzednim. Gdy sprawdziłem ją na wszystkich 47 tygodniach z danych, dała **16 fałszywych pilnych alarmów**, czyli średnio co trzy tygodnie alarm bez powodu. Przy ok. 100 zamówieniach tygodniowo w kanale wahania rzędu 15–20% są normalne. Po zmianach (porównanie ze średnią z 4 tygodni, dwa poziomy ostrzeżeń, rachunek prawdopodobieństwa dla braków towaru) został **1 fałszywy alarm w ciągu roku**, a prawdziwy problem z tygodnia 47 nadal jest wykrywany. Pilnuje tego automatyczny test.

## Efekt

| Przed | Po |
|---|---|
| kilka godzin ręcznej pracy co tydzień | raport przygotowuje się sam, człowiek tylko czyta ostrzeżenia |
| różne wersje „przychodu” w różnych arkuszach | jeden sposób liczenia, a test pilnuje, że dashboard i raport pokazują te same liczby |
| problemy widoczne po fakcie | ostrzeżenia z konkretnym zadaniem, potwierdzone stanem magazynu, bez zalewu fałszywych alarmów |
| brak wiedzy, który kanał naprawdę zarabia | zysk po prowizjach, wysyłce i reklamie osobno dla każdego kanału |

**Przykładowy wniosek z danych z całego roku:** własny sklep internetowy przynosi najwięcej przychodu (52%), ale przez wysokie koszty reklamy zostaje z niego tylko ok. 17% po wszystkich kosztach. Allegro daje 36% przychodu, ale aż ok. 33% zysku z każdej złotówki sprzedaży i **ponad połowę całego zysku sklepu**. Amazon (ok. 13% przychodu) jest najmniej opłacalny przez 15% prowizji i opłaty za magazyn Amazona.

---

## Dashboard

Plik `dashboard/index.html` otwiera się w zwykłej przeglądarce. Działa bez internetu i bez instalowania czegokolwiek.

- **Ostrzeżenia tygodnia**: te same co w raporcie PDF i w mailu
- **Filtry**: okres (7 dni, 4, 13, 26 lub 52 tygodnie), kanały sprzedaży, kategoria produktów
- **6 najważniejszych wskaźników** ze zmianą względem poprzedniego okresu: przychód, liczba zamówień, średnia wartość zamówienia, zwrot z wydatków na reklamę, zysk po wszystkich kosztach, zwroty
- **Wykres sprzedaży** w podziale na kanały
- **Porównanie kanałów**: udział w sprzedaży, zysk, koszty reklamy
- **10 najlepiej sprzedających się produktów** i wyniki kategorii
- **Mapa godzin zakupów**: w które dni i o jakich godzinach klienci kupują najwięcej, czyli kiedy wysyłać newsletter
- **Nowi i powracający klienci** tydzień po tygodniu
- Tryb jasny i ciemny, kolory czytelne także dla osób z zaburzeniami widzenia barw, wygodny widok na telefonie

![Dashboard, widok tygodnia w trybie ciemnym](docs/screenshots/dashboard_7dni_ciemny.png)

## Ograniczenia i możliwe rozszerzenia

- Dane są przykładowe. Sposób podłączenia prawdziwych sklepów (Shopify, Allegro, Amazon) jest opisany w [`automation/make-scenariusz.md`](automation/make-scenariusz.md).
- Koszty wysyłki to założenia na zamówienie; w prawdziwym sklepie zastąpiłyby je faktury od przewoźnika.
- Ostrzeżenie *przed* wyczerpaniem towaru (na ile dni wystarczy zapas), a nie dopiero po tygodniu bez sprzedaży.
- Analiza, jak często klienci wracają po kolejne opakowanie (ważne przy suplementach, które się kończą).
- Porównanie rok do roku, gdy zbierze się więcej niż rok danych.
- Krótki komentarz do raportu pisany przez AI.

---

## Dla osób technicznych

<details>
<summary><b>Uruchomienie, struktura projektu i szczegóły</b></summary>

### Uruchomienie

```bash
pip install -r requirements.txt
python run_all.py            # dane demo → czyszczenie → dashboard → raport → Make (próbnie, bez wysyłki)
python -m pytest -q tests    # testy: czyszczenie danych, alarmy na danych z całego roku, zgodność dashboardu z raportem
```

Wymagany Python 3.10+. Do wygenerowania PDF potrzebny jest Google Chrome lub Chromium (bez niego powstaje wersja HTML gotowa do druku). Test zgodności dashboardu wymaga Node.js (bez niego jest pomijany).

```bash
python run_all.py --week 2026-W46      # raport za wybrany tydzień
python run_all.py --skip-generate      # na plikach wgranych do data/raw/
python run_all.py --skip-notify        # bez przekazania do Make
MAKE_WEBHOOK_URL=https://hook.eu1.make.com/... python src/notify.py   # faktyczne przekazanie do Make
```

Bez `MAKE_WEBHOOK_URL` krok wysyłki działa próbnie i tylko pokazuje, co zostałoby wysłane.

**Test na żywo (29.11.2026):** GitHub Actions → testy 10/10 → Make odpowiedział po 3,5 s (9 operacji). Mail z PDF, wiadomość na Slacku i wiersz w historii doszły, a ostrzeżenie o braku kreatyny zostało potwierdzone stanem magazynu (0 szt.). Szczegóły w [`automation/make-scenariusz.md`](automation/make-scenariusz.md).

### Harmonogram (GitHub Actions)

Workflow jest w `.github/workflows/dashboard-weekly-report.yml` w katalogu głównym repozytorium. W portfolio uruchamia się tylko ręcznie (Actions → *Run workflow*): przelicza dane z `data/raw/`, uruchamia testy i zapisuje odświeżony dashboard oraz raport. Harmonogram tygodniowy i wysyłka do Make są wyłączone, żeby nic nie wychodziło na zewnątrz. Włącza się je, dodając z powrotem `schedule` (`cron: "0 6 * * 1"`, poniedziałek 7:00) i krok `python src/notify.py` z sekretem `MAKE_WEBHOOK_URL`.

### Struktura projektu

```
├── run_all.py                    # cały proces jednym poleceniem
├── src/
│   ├── config.py                 # kanały, prowizje, koszty wysyłki, progi ostrzeżeń
│   ├── generate_data.py          # generator danych demo
│   ├── clean_data.py             # czyszczenie + raport jakości danych
│   ├── kpis.py                   # definicje wskaźników i reguły ostrzeżeń (jedno źródło prawdy)
│   ├── build_dashboard.py        # buduje dashboard/index.html
│   ├── build_report.py           # raport PDF, mail HTML, summary.json
│   ├── notify.py                 # przekazanie do Make
│   └── templates/dashboard_template.html
├── tests/                        # czyszczenie, test na danych z całego roku, zgodność dashboardu z raportem
├── data/
│   ├── raw/                      # „brudne” pliki: zamówienia, katalog, wydatki na reklamę
│   └── processed/                # dane po czyszczeniu + data_quality_report.md
├── dashboard/index.html          # gotowy dashboard
├── reports/2026-W47/             # przykładowy raport: PDF, HTML, mail, JSON
├── automation/make-scenariusz.md # scenariusze Make krok po kroku
└── docs/                         # architektura, słownik wskaźników, opis do CV, zrzuty ekranu
```

### Czyszczenie danych

| Krok | Wierszy |
|---|---:|
| Usunięte duplikaty (podwójny eksport) | 287 |
| Usunięte zamówienia testowe | 14 |
| Pominięte pozycje anulowanych zamówień | 457 |
| Ujednolicone daty `DD.MM.RRRR` → `RRRR-MM-DD` | 1 575 |
| Ujednolicone nazwy kanałów (wielkość liter, spacje) | 1 376 |
| Odtworzony brakujący kanał na podstawie numeru zamówienia | 108 |
| Poprawione ceny z przecinkiem dziesiętnym (Allegro) | 8 175 |
| Oczyszczone nazwy produktów | 1 157 |

Pełny raport: [`data/processed/data_quality_report.md`](data/processed/data_quality_report.md)

### Pojęcia użyte w dashboardzie

- **CM1 / CM3**: zysk po prowizjach (CM1) oraz po prowizjach, wysyłce i reklamie (CM3).
- **MER**: cały przychód kanału podzielony przez wydatki na reklamę w tym kanale. To nie to samo co ROAS pojedynczej kampanii: Allegro ma MER ok. 19×, bo większość sprzedaży przychodzi tam bez reklamy.
- **AOV**: średnia wartość zamówienia.

Więcej w [słowniku wskaźników](docs/slownik-kpi.md) i w opisie [architektury](docs/architektura.md).

### Kompetencje

- **Analiza biznesowa e-commerce**: dobór wskaźników pod decyzje, świadomość ograniczeń danych
- **Przetwarzanie danych**: czyszczenie i łączenie danych w pandas, raport jakości danych, jedno źródło prawdy dla wskaźników
- **Sprawdzanie własnej pracy**: test reguł ostrzeżeń na danych z całego roku, test zgodności dashboardu z raportem
- **Automatyzacja**: harmonogram w GitHub Actions, webhook, scenariusz Make
- **Wizualizacja danych**: dashboard bez płatnych narzędzi BI, czytelne wykresy, tryb ciemny

</details>

---

<details>
<summary><b>English summary</b></summary>

**Weekly sales report with a dashboard** for a multi-channel e-commerce store (own web shop, Allegro, Amazon.pl).
A Python/pandas pipeline cleans messy marketplace exports (duplicates, mixed date formats, decimal commas, test orders),
computes KPIs from a single definition (net revenue, contribution margin after channel fees and after fulfilment and ads,
MER, return rate, returning customers) and detects issues with business rules (likely stock-outs, channel revenue drops, low MER).
Alerts compare each week with a 4-week baseline. A backtest over the full year cut false critical alerts from 16 to 1 while still catching
the planted stock-out. It produces a self-contained interactive HTML dashboard (no BI licence, works offline), a 2-page PDF report with recommended actions and an HTML email.
A GitHub Actions workflow runs the pipeline and tests (manual trigger in this demo; in production it would run weekly and post the results to a Make webhook
shared with the order-automation project, which confirms stock-out alerts against the inventory sheet, then emails the PDF, posts to Slack and logs KPIs to Google Sheets).
Demo data is generated for a fictional supplements store.
</details>

**Autor:** Patryk Stańczuk · projekt portfolio
