# Odzyskiwanie porzuconych koszyków z AI w n8n

**Co godzinę workflow sprawdza porzucone koszyki i wysyła klientom maksymalnie dwa przypomnienia. Kto dostaje maila, kiedy i z jakim rabatem, decydują reguły. AI pisze treść dopasowaną do produktów w koszyku, duże koszyki trafiają do sprzedaży na Slacku, a webhook ze sklepu liczy, ile koszyków wróciło dzięki kampanii.**

n8n (self-hosted, Docker) · Google Gemini API · Google Sheets · Gmail · Slack · Webhook · JavaScript (Code node)

![Workflow w n8n po przebiegu testowym: 12 koszyków, 5 maili, 2 zamknięte kampanie](docs/screenshots/01-workflow.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w projektach 01–05 (ten sam katalog, ta sama wyprzedana kreatyna `KRE-500`).
> Działa w całości na darmowych narzędziach: n8n na własnym komputerze, darmowy plan Gemini API, Google i Slack.

---

## Problem biznesowy

W sklepach internetowych większość koszyków zostaje porzucona przed płatnością. Mały sklep zwykle albo nic z tym nie robi,
albo wysyła wszystkim ten sam mail z rabatem. Oba podejścia kosztują:

- **brak przypomnienia:** klient, który odszedł, bo zadzwonił telefon, nie wraca, a sprzedaż przepada,
- **rabat dla wszystkich od razu:** obniża marżę także u klientów, którzy wróciliby sami, i uczy porzucać koszyk „po kod”,
- **ten sam szablon dla każdego:** mail o „produktach w koszyku” nie mówi nic o tym, po co klient je wybrał.

## Rozwiązanie

```mermaid
flowchart LR
    T["Co godzinę<br/>(albo ręcznie)"] --> U["Ustawienia<br/>progi, tryb testowy"]
    U --> S["Google Sheets<br/>koszyki"]
    S --> R["Code: reguły kampanii<br/>kto, kiedy, jaka oferta"]
    R --> Q{"Mail?"}
    Q -->|mail 1 / mail 2| AI["Gemini<br/>temat, treść, argument (JSON)"]
    AI --> K["Code: kontrola treści<br/>zakazane słowa, kody, podpis"]
    K --> G["Gmail<br/>do klienta"]
    G --> UP["Sheets: etap kampanii<br/>+ log wysyłek"]
    UP --> V{"Koszyk ≥ 400 zł?"}
    V -->|tak| SL["Slack #sprzedaz<br/>warto zadzwonić"]
    Q -->|zamknij| Z["Sheets: status<br/>wygasły / brak towaru"]
    W["Webhook ze sklepu<br/>zamówienie złożone"] --> F["Sheets: znajdź koszyk"]
    F --> A{"Był mail<br/>z kampanii?"}
    A -->|tak| O["status: odzyskany<br/>+ Slack 💰"]
```

### Reguły kampanii

| Sytuacja | Akcja | Oferta |
|---|---|---|
| koszyk porzucony co najmniej 1 h temu, jeszcze bez maila | **mail 1**: przypomnienie | bez rabatu |
| 24 h po mailu 1, nadal bez zakupu, koszyk **od 200 zł** | **mail 2** | kod `WRACAM10-…`: 10% rabatu, ważny 48 h |
| 24 h po mailu 1, nadal bez zakupu, koszyk **poniżej 200 zł** | **mail 2** | kod `DOSTAWA-…`: darmowa dostawa, ważny 48 h |
| 72 h po mailu 2 bez zakupu | koniec kampanii | status `wygasly` |
| w koszyku są **tylko** produkty wyprzedane (`KRE-500`) | koniec kampanii, bez maila | status `brak_towaru` |
| część produktów wyprzedana | mail jak wyżej | AI pisze, że produktu chwilowo nie ma i powiadomimy o dostępności |
| brak zgody marketingowej, błędny e-mail, koszyk już kupiony | pomijany | — |
| mail 2 do koszyka **od 400 zł** | dodatkowo **Slack** dla sprzedaży | — |

Wszystkie progi (godziny, kwoty, lista wyprzedanych SKU, adres sklepu) są w węźle **Ustawienia**, więc zmienia je osoba z marketingu, bez dotykania kodu.

### Decyzje projektowe

- **AI nie ustala rabatów.** Kod liczy ofertę z wartości koszyka i przekazuje ją modelowi jako gotowy fakt („NIE wymyślaj innych rabatów”). Model odpowiada za język: nawiązanie do produktów, ton, jasne wezwanie do działania. Sklep kontroluje marżę, a model nie może „obiecać” 20%, bo tak brzmiało lepiej.
- **Rabat dopiero w drugim mailu, a jego rodzaj zależy od koszyka.** Część klientów wraca po samym przypomnieniu. Dla małych koszyków darmowa dostawa jest atrakcyjniejsza niż 10% od kilkudziesięciu złotych, a dla dużych 10% jest silniejszym argumentem.
- **Kontrola treści przed wysyłką.** Między AI a Gmailem jest węzeł, który sprawdza każdy mail: oświadczenia zdrowotne („wspiera”, „zadba o…”, „odporność”), fałszywą presję, kod rabatowy inny niż wyliczony przez reguły, brak kodu w mailu 2 i rabat w mailu 1. Jeśli coś jest nie tak, klient dostaje bezpieczny szablon zamiast tekstu AI, a powód trafia do logu. Drobne rzeczy (podpis dopisany przez model, temat małą literą) są poprawiane automatycznie.
- **Nie zachęcamy do kupna czegoś, czego nie ma.** Koszyk z samą wyprzedaną kreatyną kończy kampanię bez maila. Gdy wyprzedana jest tylko część koszyka, AI dostaje to jako fakt i pisze o tym wprost.
- **Zgodność i dobre praktyki.** Mail tylko przy zgodzie marketingowej, maksymalnie 2 wiadomości, stopka z wypisem dodawana przez workflow (nie przez AI). W promptcie zakaz obietnic zdrowotnych (suplementy) i fałszywej presji („ostatnie sztuki”, „tylko dziś”).
- **Stan kampanii w danych, nie w pamięci workflow.** Etap (0/1/2), data ostatniego maila i kod są zapisywane w arkuszu. Workflow może się wyłączyć albo zmienić, a kampania i tak wie, co już wysłała, i nie wyśle drugi raz tego samego maila.
- **Mierzalny efekt.** Webhook „zamówienie złożone” oznacza koszyk jako odzyskany tylko wtedy, gdy klient dostał wcześniej mail z kampanii. Zakupy bez maila nie są przypisywane kampanii.
- **Awaria powiadomienia nie zatrzymuje kampanii.** Węzły Slacka mają ustawione *On Error → Continue*. W n8n gałęzie wykonują się po kolei, więc bez tego błąd Slacka w gałęzi „mail” blokował zamknięcie wygasłych koszyków (wyszło w teście, opis niżej).
- **Bezpieczny test na prawdziwym koncie.** W trybie testowym wszystkie maile idą na adres testowy, a temat zaczyna się od `[TEST → adres klienta]`. Bez wpisanego adresu testowego workflow się zatrzymuje, zamiast wysłać maile do klientów.
- **Koszt 0 zł.** n8n self-hosted w Dockerze, darmowy plan Gemini (`gemini-3.5-flash-lite`), darmowe Google i Slack. W firmie przełączyłbym Gemini na plan płatny (w darmowym Google może używać przesyłanych danych do ulepszania modeli, a to dane klientów) i wysyłał maile przez narzędzie do mailingu (np. Brevo) zamiast Gmaila, ze względu na limity i dostarczalność.

## Wyniki testów

### Test reguł (bez n8n)

[`tests/test_reguly.js`](tests/test_reguly.js) uruchamia kod węzła „Reguły kampanii” na 12 koszykach testowych i 8 przypadkach brzegowych (data jako numer seryjny Google Sheets, data `6.12.2026 01:30`, nieczytelna data, błędny e-mail, zgoda `TAK`, kwota `250,00`, tryb testowy). **20/20 przypadków zgodnych z oczekiwaniami.**

```
OK   KOS-2001  oczekiwano mail_1                   wynik mail_1
OK   KOS-2003  oczekiwano mail_2:rabat_10          wynik mail_2:rabat_10  kod WRACAM10-2003
OK   KOS-2004  oczekiwano mail_2:darmowa_dostawa   wynik mail_2:darmowa_dostawa  kod DOSTAWA-2004
OK   KOS-2005  oczekiwano mail_2:rabat_10:vip      wynik mail_2:rabat_10:vip  kod WRACAM10-2005
OK   KOS-2006  oczekiwano zamknij:brak_towaru      wynik zamknij:brak_towaru
OK   KOS-2007  oczekiwano mail_1:niedostepne       wynik mail_1:niedostepne
OK   KOS-2008  oczekiwano pomin                    wynik pomin   (brak zgody)
OK   KOS-2009  oczekiwano zamknij:wygasly          wynik zamknij:wygasly
...
Wszystkie testy przeszły
```

### Test w n8n na prawdziwych kontach (6 grudnia 2026)

Workflow uruchomiony w n8n (Docker) z Gemini, Gmailem, Google Sheets i Slackiem, na 12 koszykach testowych, w trybie testowym (maile na skrzynkę autora). Trzy przebiegi, każdy z wnioskiem:

| Przebieg | Co się stało | Wniosek i poprawka |
|---|---|---|
| 1 · prompt v1 | reguły: **7/7 decyzji poprawnych**, 5 maili wysłanych, arkusz zaktualizowany; ale 3 z 5 maili AI zawierały **oświadczenia zdrowotne** („kwasy tłuszczowe zadbają o prawidłowe funkcjonowanie organizmu”, „witamina wspiera regenerację”), 2 miały dopisany podpis, a wszystkie tematy były małymi literami | sam zakaz w promptcie nie wystarcza → nowy węzeł **Kontrola treści** i prompt v2 (opisuj, *kiedy i jak* klient używa produktu, nie jak działa) |
| 2 · prompt v2 + kontrola | **5/5 maili przeszło kontrolę bez poprawek**; webhook: koszyk po mailu z kodem → `odzyskany`, zakup bez maila kampanii → nie przypisany kampanii | błąd Slacka (bot nie był na kanale) zatrzymał przebieg, zanim wykonała się gałąź „zamknij” → Slack ustawiony jako niekrytyczny |
| 3 · końcowy | status **success**: 12 koszyków → 7 akcji, 5 maili (5/5 przez kontrolę, 13–15 s na cały przebieg), 2 koszyki zamknięte (`brak_towaru`, `wygasly`); webhook dla KOS-2003 → `odzyskany`, zamówienie VF-2101; Slack nadal bez dostępu do kanału, ale **kampania przeszła do końca** | zakładka logu musi mieć wiersz nagłówków: na zupełnie pustej zakładce n8n zapisał dane z poprzedniego węzła zamiast zmapowanych kolumn (stąd szablon `data/wysylki-szablon.csv`) |

Kontrola treści jest sprawdzona na **prawdziwych odpowiedziach Gemini** z przebiegów 1 i 2 ([`tests/test_kontrola.js`](tests/test_kontrola.js), 15/15): wszystkie 3 problematyczne maile z v1 zostają zatrzymane, wszystkie 5 maili z v2 przechodzi.

| Mail do klienta (mail 2 z kodem, tryb testowy) | Log wysyłek w Google Sheets |
|---|---|
| ![Mail wygenerowany przez Gemini dla koszyka KOS-2003](docs/screenshots/04-mail-do-klienta.png) | ![Log wysyłek: etap, oferta, kod, temat, argument AI, wynik kontroli](docs/screenshots/03-log-wysylek.png) |

![Arkusz koszyków po przebiegu: etapy kampanii, kody, statusy odzyskany / brak_towaru / wygasly](docs/screenshots/02-arkusz-koszyki.png)

Pełny log z przebiegu końcowego: [`data/log-wysylek-testy.csv`](data/log-wysylek-testy.csv).

**Czego kontrola treści nie łapie (i co dalej):** pilnuje zgodności, a nie jakości języka. W przebiegu 3 Gemini zrobił literówkę („pomogimy”), raz nie odmienił imienia („Cześć Łukasz”), a w mailu z wyprzedaną kreatyną najpierw opisał, jak jej używać, a dopiero potem napisał, że jej nie ma. Następny krok to ocena próbki maili (drugi model jako recenzent albo cotygodniowy przegląd 10 losowych maili przez człowieka) i poprawki promptu na tej podstawie.



## Zawartość folderu

| Plik | Co to jest |
|---|---|
| [`workflow/vitaforge-porzucone-koszyki.json`](workflow/vitaforge-porzucone-koszyki.json) | workflow do zaimportowania w n8n (bez danych logowania) |
| [`src/reguly-kampanii.js`](src/reguly-kampanii.js) | kod węzła „Reguły kampanii” (jedno źródło prawdy dla workflow i testów) |
| [`src/build_workflow.py`](src/build_workflow.py) | skrypt, który składa plik workflow z kodu reguł i promptu |
| [`data/generuj_koszyki.py`](data/generuj_koszyki.py) | generuje 12 koszyków testowych z czasami liczonymi od „teraz” |
| [`data/koszyki.csv`](data/koszyki.csv) · [`data/wysylki-szablon.csv`](data/wysylki-szablon.csv) | dane do zakładek `Koszyki` i `Wysylki` w arkuszu (szablon logu zawiera wymagany wiersz nagłówków) |
| [`data/log-wysylek-testy.csv`](data/log-wysylek-testy.csv) | log wysyłek z przebiegu końcowego |
| [`src/kontrola-tresci.js`](src/kontrola-tresci.js) | kod węzła „Kontrola treści” (sprawdza mail od AI przed wysyłką) |
| [`tests/test_reguly.js`](tests/test_reguly.js) · [`tests/test_kontrola.js`](tests/test_kontrola.js) | testy reguł i kontroli treści bez n8n |
| [`tests/odpowiedzi-ai-prompt-v1.json`](tests/odpowiedzi-ai-prompt-v1.json) · [`v2`](tests/odpowiedzi-ai-prompt-v2.json) | prawdziwe odpowiedzi Gemini z testów, przed i po poprawce promptu |
| [`docs/opis-do-cv.md`](docs/opis-do-cv.md) | opis projektu do CV i na rozmowę |

## Uruchomienie

1. **n8n w Dockerze:**
   ```bash
   docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
   ```
2. **Dane testowe:** `python data/generuj_koszyki.py` (tuż przed testem, bo czasy liczą się od teraz).
3. **Arkusz Google** z dwiema zakładkami: `Koszyki` (import `data/koszyki.csv`) i `Wysylki` (import `data/wysylki-szablon.csv`; zakładka musi mieć wiersz nagłówków, inaczej n8n zapisze złe kolumny).
4. **Import:** w n8n *Import from file* → `workflow/vitaforge-porzucone-koszyki.json`, potem w każdym węźle wybierz dane logowania (Google Sheets, Gmail, Gemini, Slack), arkusz i kanał.
5. **Ustawienia:** wpisz swój adres w `email_testowy` (tryb testowy jest domyślnie włączony).
6. **Test kampanii:** *Execute workflow* od węzła „Uruchom ręcznie (test)”.
7. **Test odzyskania:** aktywuj workflow i wyślij zamówienie do webhooka:
   ```bash
   curl -X POST http://localhost:5678/webhook/vitaforge-zamowienie \
        -H "Content-Type: application/json" \
        -d '{"id_koszyka": "KOS-2003", "nr_zamowienia": "VF-2101"}'
   ```
8. **Testy bez n8n:** `npm i luxon && node tests/test_reguly.js && node tests/test_kontrola.js`.

## Kierunek rozwoju

- koszyki z API Shopify / WooCommerce (porzucone checkouty) zamiast arkusza; zmienia się tylko węzeł „Pobierz koszyki”,
- wysyłka przez Brevo / Klaviyo z szablonem HTML i zdjęciami produktów,
- test A/B tematów maili (dwa warianty z AI, losowy przydział, porównanie odzysków),
- tygodniowy raport skuteczności na Slacka: liczba maili, odzyskane koszyki i kwota, osobno dla maila 1 i maila 2 z rabatem,
- ocena jakości języka na próbce maili (drugi model jako recenzent albo przegląd przez człowieka),
- połączenie z [projektem 05](../05-zwroty-reklamacje-n8n): klient z otwartą reklamacją nie dostaje maili sprzedażowych.

---

<sub>**English:** An n8n abandoned-cart recovery workflow for a fictional e-commerce store. Every hour it reads carts from Google Sheets; a Code node applies the campaign rules (marketing consent, a first reminder after 1 h, a second one after 24 h with an offer computed from the cart value – 10% off from 200 PLN, free shipping below – closing the campaign after 72 h, and no emails for carts that contain only out-of-stock products). Google Gemini (structured JSON output) writes a subject and body tailored to the products in the cart without being allowed to invent discounts. Emails go out through Gmail, the campaign stage and a send log are stored in Google Sheets, carts from 400 PLN are flagged to sales on Slack, and a webhook from the store marks a cart as recovered only if the customer received a campaign email first. A content-check node blocks health claims, fake urgency and invented discount codes before sending (tested on real Gemini outputs: in the first live run 3 of 5 emails contained health claims, after the prompt fix 5 of 5 passed). The rules are covered by 20 tests; a test mode routes every email to a test address. Runs entirely on free tiers.</sub>
