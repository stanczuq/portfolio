# Obsługa zwrotów i reklamacji z AI w n8n

**Klient wypełnia formularz, a po kilku sekundach dostaje odpowiedź mailem. O tym, czy zwrot jest przyjęty, decydują reguły regulaminu. AI ocenia zgłoszenie i pisze wiadomość, a reklamacje i zdenerwowani klienci trafiają do zespołu na Slacku.**

n8n (self-hosted, Docker) · Google Gemini API · Google Sheets · Gmail · Slack · JavaScript (Code node)

![Workflow w n8n po przetworzeniu reklamacji](docs/screenshots/01-workflow.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w projektach 01–03.
> Działa w całości na darmowych narzędziach: n8n na własnym komputerze, darmowy plan Gemini API, Google i Slack.

---

## Problem biznesowy

Zwroty i reklamacje w małym sklepie obsługuje się zwykle ręcznie: ktoś czyta maila, szuka zamówienia,
liczy, czy minęło 14 dni od dostawy, pisze odpowiedź i wpisuje sprawę do arkusza.
To kilka minut na zgłoszenie, a do tego dwa ryzyka:

- **niespójne decyzje:** jeden pracownik przyjmie zwrot po terminie, drugi nie,
- **zdenerwowany klient czeka w kolejce** tak samo jak klient, któremu po prostu nie smakuje białko, a to on najczęściej zostawia złą opinię.

## Rozwiązanie

```mermaid
flowchart LR
    F["Formularz n8n<br/>zwrot / reklamacja"] --> S["Google Sheets<br/>znajdź zamówienie"]
    S --> R["Code: reguły<br/>dni od dostawy → ścieżka"]
    R --> AI["Gemini<br/>kategoria, sentyment,<br/>priorytet, treść maila"]
    AI --> G["Gmail<br/>odpowiedź do klienta"]
    G --> L["Google Sheets<br/>log zgłoszeń"]
    L --> Q{"Reklamacja<br/>lub priorytet wysoki?"}
    Q -->|tak| SL["Slack #reklamacje<br/>podsumowanie dla zespołu"]
    Q -->|nie| E(("koniec"))
```

| Ścieżka | Kiedy | Co dostaje klient | Co dostaje zespół |
|---|---|---|---|
| `zwrot_akceptacja` | zwrot do 14 dni od dostawy | potwierdzenie i adres do odesłania | wpis w logu |
| `zwrot_po_terminie` | zwrot po 14 dniach | uprzejme wyjaśnienie, propozycja reklamacji, jeśli produkt jest wadliwy | wpis w logu |
| `reklamacja` | każda reklamacja | potwierdzenie przyjęcia, termin 14 dni | **powiadomienie na Slacku** |
| `brak_zamowienia` | numer nie istnieje | prośba o sprawdzenie numeru | wpis w logu |
| `nie_dostarczone` | paczka jeszcze w drodze | informacja, że zwrot można zgłosić po odbiorze | wpis w logu |

Każde zgłoszenie z **priorytetem wysokim** (np. bardzo zdenerwowany klient) też trafia na Slacka, niezależnie od ścieżki.

### Decyzje projektowe

- **AI nie podejmuje decyzji, tylko je komunikuje.** Czy zwrot jest w terminie, liczy kod (węzeł Code), a nie model. Model dostaje gotową decyzję z dopiskiem „NIE zmieniaj jej” i odpowiada za język: ton, empatię, jasność. Dzięki temu decyzje są powtarzalne i zgodne z regulaminem, a model nie może „obiecać” zwrotu po terminie.
- **Ustrukturyzowana odpowiedź AI.** Structured Output Parser wymusza JSON z polami `kategoria`, `sentyment`, `priorytet`, `podsumowanie`, `odpowiedz_do_klienta`. Każde pole trafia do osobnej kolumny w arkuszu, więc zgłoszenia można filtrować i liczyć.
- **Zespół widzi tylko to, co wymaga człowieka.** Na Slacka trafiają reklamacje i sprawy o wysokim priorytecie, z jednozdaniowym podsumowaniem od AI, a nie każde zgłoszenie.
- **Odporność na różne formaty danych.** Data dostawy z arkusza może przyjść jako `2026-12-03`, `3.12.2026` albo numer seryjny daty z Google Sheets, a parser obsługuje wszystkie trzy. Numer zamówienia jest normalizowany (`vf-1001` → `VF-1001`).
- **Koszt 0 zł.** n8n self-hosted w Dockerze, darmowy plan Gemini (model `gemini-3.5-flash-lite`), darmowe Google i Slack. W firmie przełączyłbym Gemini na plan płatny: w darmowym planie Google może używać przesyłanych danych do ulepszania swoich modeli, czego przy prawdziwych danych klientów (RODO) nie chcemy.

## Wyniki testów

Pięć zgłoszeń, po jednym na każdą ścieżkę, wysłanych przez formularz (6 grudnia 2026). Wszystkie przeszły bez błędów, w 5–10 s każde.

| Zgłoszenie | Ścieżka (reguły) | Ocena AI | Slack |
|---|---|---|---|
| VF-1001 · zwrot białka, „nie smakuje”, 3 dni po dostawie | zwrot przyjęty | nie spełnia oczekiwań · neutralny · niski | — |
| VF-1004 · reklamacja pasa, „pękł po dwóch treningach!”, ton wzburzony | reklamacja | uszkodzony produkt · **negatywny · wysoki** | ✅ |
| VF-1016 · zwrot hantli 45 dni po dostawie | zwrot po terminie | zmiana decyzji · neutralny · niski | — |
| VF-1101 · numer zamówienia, którego nie ma w systemie | brak zamówienia | niezgodność z zamówieniem · neutralny · średni | — |
| VF-1019 · rezygnacja z paczki, która jeszcze nie dotarła | zamówienie w drodze | zmiana decyzji · neutralny · niski | — |

Pełny log z arkusza (adresy e-mail zamienione na przykładowe): [`data/log-zgloszen-testy.csv`](data/log-zgloszen-testy.csv).

Odpowiedź wygenerowana dla reklamacji VF-1004:

> Cześć Piotrze, bardzo przepraszam za zaistniałą sytuację i kłopot związany z uszkodzeniem pasa treningowego. Rozumiem Twoje niezadowolenie, zwłaszcza przy tej cenie. Potwierdzam przyjęcie Twojego zgłoszenia reklamacyjnego do zamówienia VF-1004. Nasz zespół rozpatrzy reklamację w ciągu 14 dni i w razie potrzeby może poprosić Cię o przesłanie zdjęć produktu. Zrobimy wszystko, aby sprawa została rozwiązana jak najszybciej. Zespół obsługi klienta VitaForge.

**Wniosek z testów:** w zgłoszeniu VF-1101 klientka wybrała „zwrot”, choć opisała pomyłkę sklepu (inny smak niż zamówiony), czyli w praktyce reklamację. AI poprawnie rozpoznało kategorię „niezgodność z zamówieniem”, ale ścieżkę wybiera typ z formularza. Następny krok to reguła: gdy kategoria AI to „uszkodzony produkt” albo „niezgodność z zamówieniem”, zgłoszenie idzie do zespołu jak reklamacja, bez względu na wybrany typ.

| Formularz dla klienta | Wynik analizy AI w n8n |
|---|---|
| ![Formularz zgłoszenia](docs/screenshots/02-formularz.png) | ![Analiza AI: wejście, prompt i JSON wyjściowy](docs/screenshots/03-analiza-ai.png) |

![Historia wykonań: 5 testów zakończonych sukcesem](docs/screenshots/04-wykonania.png)

## Zawartość folderu

| Plik | Co to jest |
|---|---|
| [`workflow/vitaforge-zwroty-reklamacje.json`](workflow/vitaforge-zwroty-reklamacje.json) | workflow do zaimportowania w n8n (bez danych logowania) |
| [`data/zamowienia.csv`](data/zamowienia.csv) | 20 fikcyjnych zamówień: 12 w terminie zwrotu, 6 po terminie, 2 w drodze |
| [`data/zgloszenia-szablon.csv`](data/zgloszenia-szablon.csv) | nagłówki zakładki z logiem zgłoszeń |
| [`data/log-zgloszen-testy.csv`](data/log-zgloszen-testy.csv) | log z 5 testów |
| [`docs/opis-do-cv.md`](docs/opis-do-cv.md) | opis projektu do CV i na rozmowę |

## Uruchomienie

1. **n8n w Dockerze:**
   ```bash
   docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
   ```
   Potem otwórz `http://localhost:5678` i załóż konto.
2. **Arkusz Google** z dwiema zakładkami: `Zamowienia` (zaimportuj `data/zamowienia.csv`) i `Zgloszenia` (zaimportuj `data/zgloszenia-szablon.csv`).
3. **Dostępy w n8n (Credentials):** Google Sheets i Gmail (OAuth2, projekt w Google Cloud z włączonymi Sheets, Gmail i Drive API), Slack (bot z uprawnieniem `chat:write`, zaproszony na kanał), Google Gemini (klucz z AI Studio).
4. **Import:** w n8n wybierz *Import from file* i plik `workflow/vitaforge-zwroty-reklamacje.json`, potem w każdym węźle wybierz swoje dane logowania, arkusz i kanał Slack.
5. **Test:** kliknij *Execute workflow* i wypełnij formularz, np. numerem `VF-1001`.

## Kierunek rozwoju

- reguła z wniosku z testów: kategoria AI może podnieść zwykły zwrot do reklamacji,
- formularz osadzony w sklepie (Shopify) zamiast osobnej strony, z danymi zamówienia pobieranymi przez API sklepu zamiast z arkusza,
- akceptacja reklamacji przyciskiem na Slacku, która automatycznie wysyła klientowi decyzję i etykietę zwrotną (InPost, jak w [projekcie 02](../02-automatyzacja-zamowien-make)),
- tygodniowe podsumowanie z logu: liczba zwrotów i reklamacji na produkt jako sygnał jakości dla zakupów.

---

<sub>**English:** An n8n workflow that handles returns and complaints for a fictional e-commerce store. A customer submits a form; the workflow looks up the order in Google Sheets, a Code node applies the store's 14-day return policy and picks one of five paths, and Google Gemini (structured JSON output) classifies the request (category, sentiment, priority, one-line summary) and drafts the customer email, without being allowed to change the rule-based decision. The reply goes out through Gmail, every request is logged to Google Sheets, and complaints or high-priority cases are posted to Slack. Five test cases, one per path, all ran successfully. Runs entirely on free tiers (self-hosted n8n in Docker, Gemini API free tier).</sub>
