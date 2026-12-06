# Automatyzacja w Make – dystrybucja raportu tygodniowego

Python liczy KPI i generuje raport. **Make odpowiada za komunikację**: kto dostaje raport, w jakiej formie
i jak alert łączy się z resztą operacji sklepu. Zmiana odbiorców, kanału czy treści wiadomości nie wymaga programisty.

> **Tryb demo:** tak działało to w trakcie budowy i testów. W portfolio harmonogram w GitHub Actions i wysyłka do Make są wyłączone, a workflow uruchamia się tylko ręcznie i nic nie wysyła (szczegóły w [README projektu](../README.md)).

Raport trafia do **tego samego konta Make co [automatyzacja zamówień](../../02-automatyzacja-zamowien-make)** (projekt 2)
i korzysta z jej danych: zanim raport wyjdzie, Make sprawdza produkty z alertu „możliwy brak towaru” w zakładce
`Magazyn`, którą prowadzi scenariusz zamówień. Alert z danych sprzedażowych zostaje więc potwierdzony stanem magazynu.

```mermaid
flowchart LR
    GH["GitHub Actions<br/>pon. 7:00 (w demo wyłączone)<br/>run_all.py + testy"] -->|"POST multipart<br/>kind=weekly_report<br/>KPI + alerty + PDF"| WH["Webhook bramki<br/>(scenariusz 02, projekt 2)"]
    WH --> RT{Router}
    RT -->|"?mock=invoice / shipment"| MK["Mock API Fakturowni i InPost<br/>(dla scenariusza 01)"]
    RT -->|"kind = weekly_report"| MG["Google Sheets<br/>zakładka Magazyn"] --> AG["Agregator +<br/>potwierdzenie braków"]
    AG --> GM["Gmail<br/>e-mail HTML + PDF"] --> SL["Slack<br/>#sprzedaz"] --> GS["Google Sheets<br/>KPI tygodniowe"] --> RS["Odpowiedź 200<br/>dla GitHub Actions"]
```

## Dlaczego raport jest trasą w scenariuszu 02, a nie osobnym scenariuszem

Plan Free w Make pozwala na **2 aktywne scenariusze**, a scenariusz z webhookiem musi być aktywny, żeby odebrać dane.
Aktywne muszą być już 01 (przyjęcie zamówienia) i 02 (Mock API, z którego korzysta 01). Zamiast wyłączać
któryś z nich, scenariusz 02 stał się **bramką webhooków**: jeden adres, router kieruje żądanie po parametrze
`mock` albo polu `kind`. Na płatnym planie trasę raportu można przenieść do osobnego scenariusza bez zmian w modułach.

## Trasa „raport tygodniowy” moduł po module

| # | Moduł | Konfiguracja |
|---|---|---|
| 1 | **Webhooks › Custom webhook** (wspólny z Mock API) | Adres jest sekretem `MAKE_WEBHOOK_URL` w repozytorium GitHub. Pola z `src/notify.py`: `kind`, `week`, `date_from`, `date_to`, `revenue`, `revenue_change_pct`, `orders`, `mer`, `gross_margin_pct`, `contribution`, `critical_alerts`, `stockout_skus`, `alerts_json`, `slack_text`, `email_html`, plik `report_pdf`. |
| 10 | **Google Sheets › Search rows** | Filtr trasy: `{{1.kind}}` = `weekly_report`. Arkusz `VitaForge_Operacje`, zakładka `Magazyn` (projekt 2), wszystkie produkty. |
| 11 | **Array aggregator** | Dla każdego produktu: `sku` i linia „SKU nazwa: stan w magazynie X szt., status u dostawcy …”. |
| 12 | **Tools › Set multiple variables** | `stock_txt` = `{{join(map(11.array; "line"; "sku"; 1.stockout_skus); "; ")}}`, czyli linie tylko dla SKU z alertów braku towaru. Do tego wersje HTML (do e-maila) i Slack. |
| 13 | **Gmail › Send an email** | Treść: `{{replace(1.email_html; "<!--MAKE_STOCK-->"; 12.stock_html)}}`, czyli e-mail z Pythona z dopisanym potwierdzeniem z magazynu. Załącznik: `{{1.report_pdf.name}}` / `{{1.report_pdf.data}}`. |
| 14 | **Slack › Create a message** | Kanał `#sprzedaz`, tekst `{{1.slack_text}}` + linia `:package: Magazyn: …`. |
| 15 | **Google Sheets › Add a row** | Zakładka `KPI tygodniowe`: tydzień, daty, przychód, zmiana %, zamówienia, MER, marża po prowizjach %, marża po logistyce i reklamie, alerty krytyczne, potwierdzenie z magazynu, czas zapisu. Historia, z której można zbudować np. raport w Looker Studio. |
| 16 | **Webhooks › Webhook response** | `200 {"status": "ok"}`, więc `notify.py` i log GitHub Actions widzą, że raport doszedł. |

Gotowy blueprint całej bramki: [`02-automatyzacja-zamowien-make/make/blueprints/02-bramka-mock-api-raport.blueprint.json`](../../02-automatyzacja-zamowien-make/make/blueprints/02-bramka-mock-api-raport.blueprint.json).

### Wynik testu (29.11.2026)

| Test | Wynik |
|---|---|
| Raport 2026-W47 wysłany przez GitHub Actions (sekret `MAKE_WEBHOOK_URL`) | testy 10/10 → Make `200 ok` po 3,5 s, **9 operacji**, status *Success* |
| E-mail z PDF | doszedł, z ramką „Potwierdzenie z magazynu”: KRE-500, stan 0 szt. |
| Slack `#sprzedaz` | podsumowanie tygodnia + linia `:package: Magazyn: KRE-500 …` |
| Google Sheets › `KPI tygodniowe` | nowy wiersz dla 2026-W47 |
| Regresja tras Mock API (projekt 2) | `?mock=invoice` → 201 z numerem faktury, `?mock=shipment` → 201 z numerem przesyłki, nieznane żądanie → 400 |

### Obsługa błędów
- Po stronie Pythona `notify.py` zwraca błąd (`raise_for_status`), gdy Make nie odpowie 200, więc nieudane wysłanie jest widoczne w logu GitHub Actions.
- Workflow wysyła raport do Make dopiero po przejściu testów (`pytest`), więc błędne liczby nie trafią do odbiorców.
- Żądanie, które nie jest ani mockiem, ani raportem, dostaje odpowiedź 400 z opisem (trasa „Nieznane żądanie”).

### Zużycie operacji
Jeden raport to ok. 9 operacji (webhook, zmienne, wyszukanie w arkuszu, agregator, zmienne, Gmail, Slack, arkusz, odpowiedź), czyli ok. 40 operacji miesięcznie.

### Rozszerzenie: zadania dla alertów krytycznych
Na płatnym planie lub przy większym budżecie operacji: **JSON › Parse JSON** (`{{1.alerts_json}}`) → **Iterator** →
filtr `level = critical` → **Trello › Create a card** (lub Asana). Każdy alert krytyczny staje się zadaniem z właścicielem i terminem.

## Scenariusz 2 (wdrożenie produkcyjne): zbieranie prawdziwych danych

W wersji demo dane generuje `generate_data.py`. U klienta zastępuje go scenariusz Make uruchamiany codziennie o 2:00:

| # | Moduł | Rola |
|---|---|---|
| 1 | **Shopify › Search orders** (lub WooCommerce › Watch orders) | zamówienia ze sklepu WWW z ostatniej doby |
| 2 | **HTTP › Make a request** do REST API Allegro (`GET /order/checkout-forms`) z połączeniem OAuth 2.0 | zamówienia Allegro |
| 3 | **Amazon Seller Central** (SP-API, raport `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL`) | zamówienia Amazon.pl |
| 4 | **Facebook Ads / Google Ads › Get insights** + raporty Allegro Ads | dzienne wydatki reklamowe |
| 5 | **Tools › Set variable / Array aggregator** → **CSV › Create CSV** | ujednolicenie do formatu `orders_raw.csv` i `marketing_spend.csv` |
| 6 | **GitHub › Create or update a file** (lub Google Drive › Upload) | zapis plików do `data/raw/` |
| 7 | (w poniedziałki) **HTTP › Make a request** `POST /repos/{owner}/{repo}/actions/workflows/{plik}/dispatches` z body `{"ref": "main"}` i tokenem GitHub (uprawnienie *Actions: write*) | uruchomienie pipeline'u na nowych danych. Plik workflow: `weekly-report.yml` (samodzielne repozytorium projektu) lub `dashboard-weekly-report.yml` (repozytorium portfolio). Workflow zawsze działa z `--skip-generate`, czyli na plikach z `data/raw/`. |

Pipeline czyszczący (`clean_data.py`) jest celowo napisany pod „brudne” dane z kilku kanałów – mieszane formaty dat,
przecinki dziesiętne z Allegro, duplikaty z podwójnego eksportu – dlatego podmiana źródła nie wymaga zmian w raportowaniu.
