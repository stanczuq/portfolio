# Odzyskiwanie porzuconych koszyków z AI w n8n

**Gdy klient zostawi pełny koszyk, dostaje najwyżej dwa przypomnienia. Reguły ustalają, kto dostaje maila, kiedy i z jakim rabatem, a AI pisze treść dopasowaną do produktów w koszyku. Każdy mail jest sprawdzany przed wysyłką, duże koszyki trafiają do działu sprzedaży na Slacku, a sklep widzi, ile koszyków wróciło dzięki kampanii.**

n8n · Google Gemini API · Google Sheets · Gmail · Slack · JavaScript

![Proces w n8n po teście: 12 koszyków, 5 maili, 2 zakończone kampanie](docs/screenshots/01-workflow.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w pozostałych projektach (ten sam katalog, ta sama wyprzedana kreatyna `KRE-500`).
> Działa w całości na darmowych narzędziach: n8n zainstalowanym na moim komputerze, darmowym planie Gemini API, kontach Google i Slack.

---

## W skrócie

| | |
|---|---|
| **Problem** | Większość koszyków zostaje porzucona przed płatnością, a sklep albo nic z tym nie robi, albo wysyła wszystkim ten sam mail z rabatem. |
| **Rozwiązanie** | Dwa przemyślane przypomnienia: rabat tylko w drugim i tylko taki, jaki ustalił sklep; AI pisze treść, a automatyczna kontrola sprawdza ją przed wysyłką. |
| **Efekt** | W pierwszym teście 3 z 5 maili od AI zawierało niedozwolone obietnice zdrowotne. Po dodaniu kontroli treści wszystkie 5 było poprawnych. 35 testów, koszt 0 zł. |

## Problem

W sklepach internetowych większość koszyków zostaje porzucona przed płatnością. Mały sklep zwykle albo nic z tym nie robi,
albo wysyła wszystkim ten sam mail z rabatem. Oba podejścia kosztują:

- **brak przypomnienia:** klient, który odszedł, bo zadzwonił telefon, już nie wraca, a sprzedaż przepada,
- **rabat dla wszystkich od razu:** zmniejsza zysk także u klientów, którzy wróciliby sami, i uczy porzucać koszyk „po kod”,
- **ten sam szablon dla każdego:** mail o „produktach w koszyku” nic nie mówi o tym, po co klient je wybrał.

## Jak to działa

```mermaid
flowchart LR
    T["Co godzinę"] --> S["Google Sheets:<br/>porzucone koszyki"]
    S --> R["Reguły kampanii:<br/>kto, kiedy, jaka oferta"]
    R --> Q{"Wysłać<br/>mail?"}
    Q -->|tak| AI["AI (Gemini):<br/>temat i treść"]
    AI --> K["Kontrola treści"]
    K --> G["Gmail:<br/>mail do klienta"]
    G --> UP["Zapis w arkuszu"]
    UP --> V{"Koszyk<br/>od 400 zł?"}
    V -->|tak| SL["Slack:<br/>warto zadzwonić"]
    Q -->|koniec kampanii| Z["Zapis statusu"]
    W["Sklep: klient<br/>złożył zamówienie"] --> A{"Dostał wcześniej<br/>mail z kampanii?"}
    A -->|tak| O["koszyk odzyskany<br/>+ Slack"]
```

### Reguły kampanii

| Sytuacja | Co się dzieje | Oferta |
|---|---|---|
| koszyk porzucony co najmniej godzinę temu, jeszcze bez maila | **mail 1**: przypomnienie | bez rabatu |
| dobę po mailu 1 nadal bez zakupu, koszyk **od 200 zł** | **mail 2** | kod na 10% rabatu, ważny 48 godzin |
| dobę po mailu 1 nadal bez zakupu, koszyk **poniżej 200 zł** | **mail 2** | kod na darmową dostawę, ważny 48 godzin |
| 3 dni po mailu 2 bez zakupu | koniec kampanii | — |
| w koszyku są **tylko** wyprzedane produkty | koniec kampanii, bez maila | — |
| część produktów jest wyprzedana | mail jak wyżej | AI pisze, że produktu chwilowo nie ma i sklep da znać, gdy wróci |
| brak zgody na maile marketingowe, błędny adres e-mail, koszyk już kupiony | koszyk pomijany | — |
| mail 2 do koszyka **od 400 zł** | dodatkowo powiadomienie na Slacku dla działu sprzedaży | — |

Wszystkie progi (godziny, kwoty, lista wyprzedanych produktów) są zebrane w jednym miejscu, w ustawieniach procesu, więc może je zmienić osoba z marketingu, bez programowania.

### Co wyróżnia to rozwiązanie

- **AI nie ustala rabatów.** Ofertę wylicza reguła na podstawie wartości koszyka i przekazuje ją AI jako gotowy fakt. AI odpowiada za język: nawiązanie do produktów, ton i zachętę do powrotu. Sklep kontroluje swój zysk, a AI nie może obiecać 20% rabatu, „bo tak lepiej brzmiało”.
- **Rabat dopiero w drugim mailu i dopasowany do koszyka.** Część klientów wraca po samym przypomnieniu. Przy małych koszykach darmowa dostawa jest atrakcyjniejsza niż 10% od kilkudziesięciu złotych, a przy dużych 10% to mocniejszy argument.
- **Kontrola treści przed wysyłką.** Każdy mail od AI jest sprawdzany: czy nie obiecuje działania zdrowotnego suplementów, czy nie wywiera fałszywej presji („ostatnie sztuki”, „tylko dziś”), czy kod rabatowy jest tym, który wyliczyła reguła. Jeśli coś jest nie tak, klient dostaje bezpieczny, gotowy szablon, a powód zostaje zapisany. Drobiazgi, jak temat zaczynający się małą literą, są poprawiane automatycznie.
- **Bez zachęcania do kupna czegoś, czego nie ma.** Koszyk z samym wyprzedanym produktem kończy kampanię bez maila.
- **Zgodność z prawem i dobre praktyki.** Maile tylko do osób, które się na nie zgodziły, najwyżej dwa, zawsze z możliwością wypisania się.
- **Nic nie wyśle się dwa razy.** Etap kampanii każdego koszyka jest zapisany w arkuszu, więc nawet po wyłączeniu i zmianie procesu klient nie dostanie drugi raz tego samego maila.
- **Mierzalny efekt.** Gdy klient złoży zamówienie, sklep oznacza koszyk jako odzyskany tylko wtedy, gdy wcześniej dostał mail z kampanii. Zakupy bez maila nie są przypisywane kampanii.
- **Awaria powiadomień nie zatrzymuje kampanii.** Błąd Slacka nie blokuje reszty procesu (wyszło to w teście, opis niżej).
- **Bezpieczny test na prawdziwym koncie.** W trybie testowym wszystkie maile trafiają na adres testowy, a bez wpisanego adresu testowego proces się zatrzymuje, zamiast wysłać maile do klientów.
- **Koszt 0 zł.** W prawdziwej firmie przełączyłbym AI na plan płatny (w darmowym Google może wykorzystywać przesyłane dane do ulepszania modeli, a to dane klientów) i wysyłał maile przez narzędzie do mailingu, np. Brevo, zamiast Gmaila.

## Wyniki testów

### Test reguł

Reguły kampanii sprawdziłem automatycznym testem na 12 koszykach testowych i 8 nietypowych przypadkach (różne formaty dat, błędny e-mail, zgoda zapisana jako `TAK`, kwota z przecinkiem). **20 z 20 przypadków dało oczekiwany wynik.**

### Test na prawdziwych kontach (6 grudnia 2026)

Proces uruchomiony w n8n z Gemini, Gmailem, Google Sheets i Slackiem, na 12 koszykach testowych, w trybie testowym (maile na moją skrzynkę). Trzy przebiegi, każdy z wnioskiem:

| Przebieg | Co się stało | Wniosek i poprawka |
|---|---|---|
| 1 · pierwsza wersja polecenia dla AI | reguły: **7 z 7 decyzji poprawnych**, 5 maili wysłanych, arkusz zaktualizowany; ale **3 z 5 maili od AI obiecywały działanie zdrowotne** („witamina wspiera regenerację”), mimo zakazu w poleceniu | sam zakaz nie wystarcza → nowy krok **kontroli treści** i nowe polecenie dla AI: opisuj, *kiedy i jak* klient używa produktu, a nie jak działa |
| 2 · nowe polecenie + kontrola | **5 z 5 maili przeszło kontrolę bez poprawek**; koszyk po mailu z kodem → odzyskany, zakup bez maila → nieprzypisany kampanii | błąd Slacka zatrzymał resztę procesu → Slack ustawiony tak, by jego błąd nie blokował kampanii |
| 3 · końcowy | **wszystko zakończone sukcesem**: 12 koszyków → 5 maili (wszystkie przez kontrolę), 2 kampanie zamknięte, jeden koszyk oznaczony jako odzyskany; mimo braku dostępu do Slacka **kampania przeszła do końca** | arkusz zapisu musi mieć wiersz nagłówków, inaczej n8n zapisuje dane w złych kolumnach (dlatego w projekcie jest gotowy szablon) |

Kontrolę treści sprawdziłem też na **prawdziwych odpowiedziach AI** z przebiegów 1 i 2 (15 z 15 testów): wszystkie 3 problematyczne maile z pierwszej wersji zostają zatrzymane, a wszystkie 5 maili z nowej wersji przechodzi.

| Mail do klienta (drugi mail z kodem, tryb testowy) | Zapis wysyłek w Google Sheets |
|---|---|
| ![Mail napisany przez AI dla koszyka KOS-2003](docs/screenshots/04-mail-do-klienta.png) | ![Zapis wysyłek: etap, oferta, kod, temat, wynik kontroli](docs/screenshots/03-log-wysylek.png) |

![Arkusz koszyków po teście: etapy kampanii, kody i statusy](docs/screenshots/02-arkusz-koszyki.png)

Pełny zapis z przebiegu końcowego: [`data/log-wysylek-testy.csv`](data/log-wysylek-testy.csv).

**Czego kontrola treści nie wyłapuje (i co dalej):** pilnuje zasad, a nie poprawności języka. W przebiegu 3 AI zrobiło literówkę („pomogimy”), raz nie odmieniło imienia („Cześć Łukasz”), a w mailu z wyprzedaną kreatyną najpierw opisało, jak jej używać, a dopiero potem napisało, że jej nie ma. Następny krok to regularna ocena próbki maili (przez drugi model AI albo cotygodniowy przegląd 10 losowych maili przez człowieka) i poprawianie polecenia dla AI na tej podstawie.

## Kierunek rozwoju

- koszyki pobierane prosto ze sklepu (Shopify, WooCommerce) zamiast z arkusza,
- wysyłka przez narzędzie do mailingu (Brevo, Klaviyo) z ładnym szablonem i zdjęciami produktów,
- test A/B tematów maili: dwie wersje od AI i porównanie, która odzyskuje więcej koszyków,
- tygodniowy raport skuteczności na Slacku: liczba maili, odzyskane koszyki i kwota,
- połączenie z [projektem 05](../05-zwroty-reklamacje-n8n): klient z otwartą reklamacją nie dostaje maili sprzedażowych.

---

## Dla osób technicznych

<details>
<summary><b>Uruchomienie, zawartość folderu i szczegóły</b></summary>

### Szczegóły rozwiązania

- n8n self-hosted w Dockerze; reguły i kontrola treści w węzłach Code (JavaScript); model `gemini-3.5-flash-lite` ze strukturalną odpowiedzią JSON (temat, treść, argument).
- Kody rabatowe: `WRACAM10-…` (10%) i `DOSTAWA-…` (darmowa dostawa); statusy koszyka: `odzyskany`, `wygasly`, `brak_towaru`.
- Węzły Slacka z ustawieniem *On Error → Continue* (gałęzie w n8n wykonują się po kolei, więc błąd w jednej blokował kolejną).
- Tryb testowy: temat maila zaczyna się od `[TEST → adres klienta]`.

### Zawartość folderu

| Plik | Co to jest |
|---|---|
| [`workflow/vitaforge-porzucone-koszyki.json`](workflow/vitaforge-porzucone-koszyki.json) | proces do zaimportowania w n8n (bez danych logowania) |
| [`src/reguly-kampanii.js`](src/reguly-kampanii.js) | kod reguł kampanii (ten sam w procesie i w testach) |
| [`src/kontrola-tresci.js`](src/kontrola-tresci.js) | kod kontroli treści maila przed wysyłką |
| [`src/build_workflow.py`](src/build_workflow.py) | skrypt, który składa plik procesu z kodu reguł i polecenia dla AI |
| [`data/generuj_koszyki.py`](data/generuj_koszyki.py) | generuje 12 koszyków testowych z czasami liczonymi od „teraz” |
| [`data/koszyki.csv`](data/koszyki.csv) · [`data/wysylki-szablon.csv`](data/wysylki-szablon.csv) | dane do zakładek `Koszyki` i `Wysylki` w arkuszu |
| [`data/log-wysylek-testy.csv`](data/log-wysylek-testy.csv) | zapis wysyłek z przebiegu końcowego |
| [`tests/test_reguly.js`](tests/test_reguly.js) · [`tests/test_kontrola.js`](tests/test_kontrola.js) | testy reguł i kontroli treści bez n8n |
| [`tests/odpowiedzi-ai-prompt-v1.json`](tests/odpowiedzi-ai-prompt-v1.json) · [`v2`](tests/odpowiedzi-ai-prompt-v2.json) | prawdziwe odpowiedzi Gemini z testów, przed poprawką polecenia i po niej |
| [`docs/opis-do-cv.md`](docs/opis-do-cv.md) | opis projektu do CV i na rozmowę |

### Uruchomienie

1. **n8n w Dockerze:**
   ```bash
   docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
   ```
2. **Dane testowe:** `python data/generuj_koszyki.py` (tuż przed testem, bo czasy liczą się od teraz).
3. **Arkusz Google** z dwiema zakładkami: `Koszyki` (import `data/koszyki.csv`) i `Wysylki` (import `data/wysylki-szablon.csv`; zakładka musi mieć wiersz nagłówków).
4. **Import:** w n8n *Import from file* → `workflow/vitaforge-porzucone-koszyki.json`, a potem w każdym węźle wybierz dane logowania (Google Sheets, Gmail, Gemini, Slack), arkusz i kanał.
5. **Ustawienia:** wpisz swój adres w `email_testowy` (tryb testowy jest domyślnie włączony).
6. **Test kampanii:** *Execute workflow* od węzła „Uruchom ręcznie (test)”.
7. **Test odzyskania koszyka:** aktywuj proces i wyślij zamówienie do webhooka:
   ```bash
   curl -X POST http://localhost:5678/webhook/vitaforge-zamowienie \
        -H "Content-Type: application/json" \
        -d '{"id_koszyka": "KOS-2003", "nr_zamowienia": "VF-2101"}'
   ```
8. **Testy bez n8n:** `npm i luxon && node tests/test_reguly.js && node tests/test_kontrola.js`.

</details>

---

<sub>**English:** An n8n abandoned-cart recovery workflow for a fictional e-commerce store. Every hour it reads carts from Google Sheets; a Code node applies the campaign rules (marketing consent, a first reminder after 1 h, a second one after 24 h with an offer computed from the cart value – 10% off from 200 PLN, free shipping below – closing the campaign after 72 h, and no emails for carts that contain only out-of-stock products). Google Gemini (structured JSON output) writes a subject and body tailored to the products in the cart without being allowed to invent discounts. Emails go out through Gmail, the campaign stage and a send log are stored in Google Sheets, carts from 400 PLN are flagged to sales on Slack, and a webhook from the store marks a cart as recovered only if the customer received a campaign email first. A content-check node blocks health claims, fake urgency and invented discount codes before sending (tested on real Gemini outputs: in the first live run 3 of 5 emails contained health claims; after the prompt fix 5 of 5 passed). The rules are covered by 20 tests; a test mode routes every email to a test address. Runs entirely on free tiers.</sub>
