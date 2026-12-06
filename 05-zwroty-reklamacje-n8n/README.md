# Obsługa zwrotów i reklamacji z AI w n8n

**Klient wypełnia formularz i po kilku sekundach dostaje odpowiedź mailem. O przyjęciu zwrotu decyduje regulamin, a AI ocenia zgłoszenie i pisze wiadomość. Reklamacje i zdenerwowani klienci trafiają do zespołu na Slacku.**

n8n · Google Gemini API · Google Sheets · Gmail · Slack · Docker

![Proces w n8n po obsłużeniu reklamacji](docs/screenshots/01-workflow.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w projektach 01–03.
> Działa w całości na darmowych narzędziach: n8n zainstalowanym na moim komputerze, darmowym planie Gemini API, kontach Google i Slack.

---

## W skrócie

| | |
|---|---|
| **Problem** | Każde zgłoszenie zwrotu to kilka minut ręcznej pracy, decyzje bywają niespójne, a zdenerwowany klient czeka w kolejce tak samo jak wszyscy. |
| **Rozwiązanie** | Formularz, po którym reguła sprawdza termin zwrotu, AI ocenia zgłoszenie i pisze odpowiedź, a pilne sprawy od razu trafiają do zespołu. |
| **Efekt** | Wszystkie 5 możliwych sytuacji przetestowanych bez błędów, odpowiedź do klienta w 5–10 sekund, koszt 0 zł. |

## Problem

Zwroty i reklamacje w małym sklepie obsługuje się zwykle ręcznie: ktoś czyta maila, szuka zamówienia,
liczy, czy minęło 14 dni od dostawy, pisze odpowiedź i wpisuje sprawę do arkusza.
To kilka minut na każde zgłoszenie, a do tego dwa ryzyka:

- **niespójne decyzje:** jeden pracownik przyjmie zwrot po terminie, drugi nie,
- **zdenerwowany klient czeka w kolejce** tak samo jak klient, któremu po prostu nie smakuje białko, a to właśnie on najczęściej zostawia złą opinię.

## Jak to działa

```mermaid
flowchart LR
    F["Formularz<br/>zwrot lub reklamacja"] --> S["Google Sheets<br/>wyszukanie zamówienia"]
    S --> R["Reguła:<br/>ile dni od dostawy?"]
    R --> AI["AI (Gemini):<br/>ocena zgłoszenia<br/>i treść maila"]
    AI --> G["Gmail:<br/>odpowiedź do klienta"]
    G --> L["Google Sheets:<br/>zapis zgłoszenia"]
    L --> Q{"Reklamacja<br/>lub pilna sprawa?"}
    Q -->|tak| SL["Slack:<br/>podsumowanie dla zespołu"]
    Q -->|nie| E(("koniec"))
```

| Sytuacja | Co dostaje klient | Co dostaje zespół |
|---|---|---|
| zwrot do 14 dni od dostawy | potwierdzenie i adres do odesłania | wpis w arkuszu |
| zwrot po 14 dniach | uprzejme wyjaśnienie i propozycję reklamacji, jeśli produkt jest wadliwy | wpis w arkuszu |
| reklamacja | potwierdzenie przyjęcia i informację o terminie rozpatrzenia (14 dni) | **powiadomienie na Slacku** |
| numer zamówienia nie istnieje | prośbę o sprawdzenie numeru | wpis w arkuszu |
| paczka jeszcze w drodze | informację, że zwrot można zgłosić po odebraniu paczki | wpis w arkuszu |

Każde zgłoszenie oznaczone przez AI jako **pilne** (np. bardzo zdenerwowany klient) też trafia na Slacka, niezależnie od sytuacji.

### Co wyróżnia to rozwiązanie

- **AI nie podejmuje decyzji, tylko je przekazuje.** To, czy zwrot mieści się w terminie, sprawdza reguła, a nie AI. Model dostaje gotową decyzję z zakazem jej zmieniania i odpowiada tylko za język: ton, empatię, jasność. Dzięki temu decyzje są zawsze zgodne z regulaminem, a AI nie może „obiecać” zwrotu po terminie.
- **Uporządkowana ocena zgłoszenia.** AI zwraca zawsze te same pola: kategorię, nastrój klienta, priorytet i jednozdaniowe podsumowanie. Każde pole trafia do osobnej kolumny w arkuszu, więc zgłoszenia łatwo przefiltrować i policzyć.
- **Zespół widzi tylko to, co wymaga człowieka.** Na Slacka trafiają reklamacje i pilne sprawy, z krótkim podsumowaniem od AI, a nie każde zgłoszenie.
- **Odporność na różne formaty danych.** Data dostawy w arkuszu może być zapisana na trzy różne sposoby i każdy jest poprawnie odczytany. Numer zamówienia wpisany małymi literami też zostanie znaleziony.
- **Koszt 0 zł.** W prawdziwej firmie przełączyłbym AI na plan płatny: w darmowym planie Google może wykorzystywać przesyłane dane do ulepszania swoich modeli, a przy prawdziwych danych klientów (RODO) tego nie chcemy.

## Wyniki testów

Pięć zgłoszeń, po jednym na każdą sytuację, wysłanych przez formularz 6 grudnia 2026. Wszystkie przeszły bez błędów, każde w 5–10 sekund.

| Zgłoszenie | Decyzja reguły | Ocena AI | Slack |
|---|---|---|---|
| VF-1001 · zwrot białka, „nie smakuje”, 3 dni po dostawie | zwrot przyjęty | produkt nie spełnia oczekiwań · nastrój neutralny · priorytet niski | — |
| VF-1004 · reklamacja pasa, „pękł po dwóch treningach!”, ton wzburzony | reklamacja | uszkodzony produkt · **nastrój negatywny · priorytet wysoki** | ✅ |
| VF-1016 · zwrot hantli 45 dni po dostawie | zwrot po terminie | zmiana decyzji · neutralny · niski | — |
| VF-1101 · numer zamówienia, którego nie ma w systemie | brak zamówienia | niezgodność z zamówieniem · neutralny · średni | — |
| VF-1019 · rezygnacja z paczki, która jeszcze nie dotarła | paczka w drodze | zmiana decyzji · neutralny · niski | — |

Pełny zapis z arkusza (adresy e-mail zamienione na przykładowe): [`data/log-zgloszen-testy.csv`](data/log-zgloszen-testy.csv).

Odpowiedź napisana przez AI dla reklamacji VF-1004:

> Cześć Piotrze, bardzo przepraszam za zaistniałą sytuację i kłopot związany z uszkodzeniem pasa treningowego. Rozumiem Twoje niezadowolenie, zwłaszcza przy tej cenie. Potwierdzam przyjęcie Twojego zgłoszenia reklamacyjnego do zamówienia VF-1004. Nasz zespół rozpatrzy reklamację w ciągu 14 dni i w razie potrzeby może poprosić Cię o przesłanie zdjęć produktu. Zrobimy wszystko, aby sprawa została rozwiązana jak najszybciej. Zespół obsługi klienta VitaForge.

**Wniosek z testów:** w zgłoszeniu VF-1101 klientka wybrała „zwrot”, choć opisała pomyłkę sklepu (inny smak niż zamówiony), czyli w praktyce reklamację. AI poprawnie rozpoznało „niezgodność z zamówieniem”, ale o ścieżce decyduje typ wybrany w formularzu. Następny krok: gdy AI rozpozna uszkodzony produkt albo niezgodność z zamówieniem, zgłoszenie trafi do zespołu jak reklamacja, bez względu na wybrany typ.

| Formularz dla klienta | Ocena zgłoszenia przez AI w n8n |
|---|---|
| ![Formularz zgłoszenia](docs/screenshots/02-formularz.png) | ![Ocena AI: dane wejściowe, polecenie i wynik](docs/screenshots/03-analiza-ai.png) |

![Historia uruchomień: 5 testów zakończonych sukcesem](docs/screenshots/04-wykonania.png)

## Kierunek rozwoju

- reguła z wniosku z testów: ocena AI może zamienić zwykły zwrot w reklamację,
- formularz osadzony bezpośrednio w sklepie, a dane zamówienia pobierane ze sklepu zamiast z arkusza,
- akceptacja reklamacji przyciskiem na Slacku, po której klient automatycznie dostaje decyzję i etykietę zwrotną (InPost, jak w [projekcie 02](../02-automatyzacja-zamowien-make)),
- tygodniowe podsumowanie: liczba zwrotów i reklamacji na produkt jako sygnał jakości dla działu zakupów.

---

## Dla osób technicznych

<details>
<summary><b>Uruchomienie, zawartość folderu i szczegóły</b></summary>

### Szczegóły rozwiązania

- n8n self-hosted w Dockerze; reguły w węźle Code (JavaScript); model `gemini-3.5-flash-lite`.
- Structured Output Parser wymusza JSON z polami `kategoria`, `sentyment`, `priorytet`, `podsumowanie`, `odpowiedz_do_klienta`.
- Ścieżki: `zwrot_akceptacja`, `zwrot_po_terminie`, `reklamacja`, `brak_zamowienia`, `nie_dostarczone`.
- Parser daty obsługuje `2026-12-03`, `3.12.2026` i numer seryjny daty z Google Sheets; numer zamówienia jest normalizowany (`vf-1001` → `VF-1001`).

### Zawartość folderu

| Plik | Co to jest |
|---|---|
| [`workflow/vitaforge-zwroty-reklamacje.json`](workflow/vitaforge-zwroty-reklamacje.json) | proces do zaimportowania w n8n (bez danych logowania) |
| [`data/zamowienia.csv`](data/zamowienia.csv) | 20 fikcyjnych zamówień: 12 w terminie zwrotu, 6 po terminie, 2 w drodze |
| [`data/zgloszenia-szablon.csv`](data/zgloszenia-szablon.csv) | nagłówki zakładki ze zgłoszeniami |
| [`data/log-zgloszen-testy.csv`](data/log-zgloszen-testy.csv) | zapis 5 testów |
| [`docs/opis-do-cv.md`](docs/opis-do-cv.md) | opis projektu do CV i na rozmowę |

### Uruchomienie

1. **n8n w Dockerze:**
   ```bash
   docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
   ```
   Potem otwórz `http://localhost:5678` i załóż konto.
2. **Arkusz Google** z dwiema zakładkami: `Zamowienia` (zaimportuj `data/zamowienia.csv`) i `Zgloszenia` (zaimportuj `data/zgloszenia-szablon.csv`).
3. **Dostępy w n8n (Credentials):** Google Sheets i Gmail (OAuth2, projekt w Google Cloud z włączonymi Sheets, Gmail i Drive API), Slack (bot z uprawnieniem `chat:write`, zaproszony na kanał), Google Gemini (klucz z AI Studio).
4. **Import:** w n8n wybierz *Import from file* i plik `workflow/vitaforge-zwroty-reklamacje.json`, a potem w każdym węźle wybierz swoje dane logowania, arkusz i kanał Slack.
5. **Test:** kliknij *Execute workflow* i wypełnij formularz, np. numerem `VF-1001`.

</details>

---

<sub>**English:** An n8n workflow that handles returns and complaints for a fictional e-commerce store. A customer submits a form; the workflow looks up the order in Google Sheets, a Code node applies the store's 14-day return policy and picks one of five paths, and Google Gemini (structured JSON output) classifies the request (category, sentiment, priority, one-line summary) and drafts the customer email without being allowed to change the rule-based decision. The reply goes out through Gmail, every request is logged to Google Sheets, and complaints or high-priority cases are posted to Slack. Five test cases, one per path, all ran successfully. Runs entirely on free tiers (self-hosted n8n in Docker, Gemini API free tier).</sub>
