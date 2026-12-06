# Architektura rozwiązania

```mermaid
flowchart TB
    subgraph Źródła["Źródła danych (demo: generate_data.py)"]
        S1[Sklep WWW<br/>Shopify / WooCommerce]
        S2[Allegro<br/>REST API]
        S3[Amazon.pl<br/>SP-API]
        S4[Meta / Google /<br/>Allegro / Amazon Ads]
    end

    subgraph Raw["data/raw"]
        R1[orders_raw.csv]
        R2[marketing_spend.csv]
        R3[products.csv<br/>katalog + koszty zakupu]
    end

    S1 & S2 & S3 --> R1
    S4 --> R2

    R1 & R2 & R3 --> C["clean_data.py<br/>deduplikacja · testy · daty · kanały<br/>przecinki dziesiętne · marża · logistyka · nowy/powracający"]
    C --> P1[orders_clean.csv]
    C --> P2[marketing_clean.csv]
    C --> DQ[data_quality_report.md]

    P1 & P2 --> K["kpis.py<br/>definicje KPI + reguły alertów"]
    K --> D["build_dashboard.py<br/>→ dashboard/index.html<br/>(interaktywny, offline,<br/>alerty tygodnia z kpis.py)"]
    K --> RP["build_report.py<br/>→ PDF · e-mail HTML · summary.json"]
    K --> T["tests/<br/>czyszczenie · test wsteczny alertów<br/>zgodność dashboard = raport"]
    RP --> N["notify.py<br/>→ webhook Make<br/>(w demo wyłączone)"]
    N --> M["Make (bramka z projektu 2):<br/>Magazyn → Gmail · Slack ·<br/>Google Sheets"]

    GH["GitHub Actions<br/>uruchamiany ręcznie<br/>(harmonogram pon. 7:00 wyłączony w demo)"] -.uruchamia.-> C
    D -.commit do repo.-> GP["GitHub Pages<br/>(z gałęzi main)"]
```

## Decyzje projektowe

| Decyzja | Uzasadnienie |
|---|---|
| **Python do obliczeń, Make do komunikacji** | Logika KPI jest wersjonowana i testowalna w kodzie. Odbiorcy, kanały i treści wiadomości zmienia się w Make bez programisty. |
| **Jeden moduł KPI** (`kpis.py`) | Jedna definicja „przychodu” czy „marży” w całej firmie, koniec dyskusji, czyja tabelka ma rację. Dashboard liczy te same wzory w JS na potrzeby filtrów, a test uruchamia jego kod w Node.js i porównuje z Pythonem. Alerty liczy tylko Python, a dashboard je wyświetla. |
| **Alerty względem średniej z 4 tygodni** | Porównanie z jednym tygodniem dawało w teście wstecznym 16 fałszywych alertów krytycznych rocznie. Brak towaru wykrywany probabilistycznie (rozkład Poissona), a nie stałym progiem sztuk. |
| **Logistyka jako jawne założenie** | Koszt wysyłki na zamówienie w `config.py`, opisany jako założenie. Bez niego marża kanałów byłaby zawyżona o ~9 p.p. |
| **Raport jako trasa w bramce webhooków projektu 2** | Plan Free w Make ma limit 2 aktywnych scenariuszy. Jedna bramka obsługuje Mock API dla zamówień i raport, a raport korzysta z zakładki `Magazyn` prowadzonej przez automatyzację zamówień, żeby potwierdzić alert braku towaru. |
| **Workflow commituje wyniki zamiast wdrażać Pages** | W repozytorium portfolio GitHub Pages serwuje całą stronę z gałęzi. Osobne wdrożenie samego `dashboard/` nadpisałoby stronę portfolio. |
| **Dashboard jako jeden plik HTML bez bibliotek** | Działa offline, otwiera się w każdej przeglądarce, hosting za 0 zł (GitHub Pages), brak licencji BI. Przy większej skali ten sam `orders_clean.csv` można podpiąć do Looker Studio lub Power BI. |
| **Wykresy w SVG pisane od zera** | Pełna kontrola nad czytelnością: jedna oś Y, etykiety bezpośrednie przy liniach, paleta sprawdzona pod kątem daltonizmu, tryb ciemny, tooltipy. |
| **Raport PDF z HTML przez Chrome headless** | Ten sam szablon do podglądu w przeglądarce i do druku; polskie znaki i fonty bez problemów. |
| **Raport jakości danych przy każdym uruchomieniu** | Widać, ile wierszy poprawiono i dlaczego – zaufanie do liczb. |
| **Progi alertów w konfiguracji** | Biznes ustala, co jest „problemem”, bez zmian w kodzie. |
