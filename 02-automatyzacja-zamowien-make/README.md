# Automatyczna obsługa zamówień w Make

**Zamówienie samo przechodzi przez kolejne kroki: sprawdzenie danych klienta, stan magazynu, faktura, etykieta InPost i mail do klienta z numerem przesyłki. Człowiek zajmuje się tylko wyjątkami, a dostawcy raz dziennie dostają listę towaru do zamówienia.**

Make · Shopify · Fakturownia · InPost · Google Sheets · Gmail · Slack · Python (symulator zamówień i testy)

![Główny scenariusz w Make](docs/screenshots/01-scenariusz-glowny.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w projekcie
> [Cotygodniowy raport sprzedaży](../01-dashboard-sprzedazowy). Raport pokazuje, *co się dzieje*
> w sprzedaży, a ta automatyzacja *obsługuje* każde zamówienie, zanim ktokolwiek musi na nie spojrzeć.

---

## W skrócie

| | |
|---|---|
| **Problem** | Każde zamówienie to kilka minut przepisywania danych między systemami, a pomyłki kosztują (zwrócone paczki, sprzedany towar, którego nie ma). |
| **Rozwiązanie** | Trzy scenariusze w Make obsługują zamówienie od początku do końca i angażują człowieka tylko tam, gdzie potrzebna jest jego decyzja. |
| **Efekt** | Test na 21 zamówieniach: wszystkie trafiły na właściwą ścieżkę, bez żadnego błędu, ok. 4 sekundy od zamówienia do maila z fakturą. |

## Problem

W małym sklepie internetowym każde zamówienie to kilka ręcznych kroków w różnych systemach:

1. sprawdzić, czy dane klienta są kompletne (kod pocztowy, telefon, paczkomat),
2. sprawdzić stan magazynu,
3. wystawić fakturę w programie do faktur,
4. utworzyć przesyłkę u kuriera i skopiować numer do śledzenia,
5. wysłać klientowi maila z fakturą i numerem przesyłki,
6. pilnować, czego zaczyna brakować, i pamiętać o zamówieniu u dostawcy.

Przy 40 zamówieniach dziennie i ok. 5 minutach na zamówienie to **ponad 3 godziny dziennie** przepisywania danych (szacunek).
Do tego dochodzą błędy: paczka z literówką w kodzie pocztowym wraca do sklepu, wyprzedany produkt zostaje sprzedany,
a nieodebrana paczka za pobraniem na 1800 zł to koszt wysyłki w obie strony i towar zablokowany na dwa tygodnie.

## Jak to działa

Każde nowe zamówienie ze sklepu trafia do Make i jest kierowane na **jedną z pięciu ścieżek**:

| Ścieżka | Kiedy | Co się dzieje |
|---|---|---|
| **A · Duplikat** | sklep wysłał to samo zamówienie drugi raz | zamówienie jest pomijane i odnotowane w arkuszu, nie powstaje druga faktura |
| **B · Błędne dane** | np. zły kod pocztowy albo brak telefonu | obsługa sklepu dostaje maila z listą problemów, zanim paczka wyjdzie |
| **C · Do sprawdzenia** | kilka sygnałów ryzyka naraz (np. nowy klient, duża kwota, płatność przy odbiorze, wysyłka do innego miasta) | zamówienie czeka, a zespół dostaje powiadomienie na Slacku z powodami |
| **D1 · Brak towaru** | w zamówieniu jest wyprzedany produkt | klient od razu dostaje informację o opóźnieniu, zespół wiadomość na Slacku |
| **D2 · Realizacja** | wszystko w porządku | faktura → przesyłka InPost → mail do klienta z fakturą i numerem przesyłki → zapis w arkuszu i aktualizacja magazynu |

```mermaid
flowchart LR
    SH["Nowe zamówienie<br/>w sklepie"] --> V["Sprawdzenie danych<br/>+ ocena ryzyka"]
    V --> DS{"Już<br/>obsłużone?"}
    DS -->|tak| A["A · Duplikat"]
    DS -->|nie| R{Rozdzielenie}
    R -->|błędne dane| B["B · Mail do obsługi"]
    R -->|wysokie ryzyko| C["C · Slack: decyzja człowieka"]
    R -->|OK| M["Sprawdzenie magazynu"]
    M -->|brak| D1["D1 · Mail do klienta<br/>o opóźnieniu"]
    M -->|dostępne| F["Faktura"] --> P["Przesyłka InPost"] --> E["Mail do klienta"] --> L["Arkusz + magazyn"]
    L -.-> S3["Codziennie 8:00:<br/>mail do dostawców"]
```

Projekt składa się z trzech scenariuszy:

| Scenariusz | Kiedy działa | Co robi |
|---|---|---|
| **01 · Obsługa zamówienia** | przy każdym nowym zamówieniu | wszystkie kroki opisane wyżej (29 modułów, 5 ścieżek) |
| **02 · Bramka** | na żądanie | udaje systemy Fakturownia i InPost na potrzeby testów (w prawdziwym sklepie wystarczy podmienić dwa adresy) oraz przyjmuje cotygodniowy raport sprzedaży z [projektu 1](../01-dashboard-sprzedazowy) i rozsyła go mailem i na Slacku |
| **03 · Zamówienia do dostawców** | codziennie o 8:00 | sprawdza, których produktów jest za mało, i wysyła **jeden** mail z tabelą do każdego dostawcy |

### Co wyróżnia to rozwiązanie

- **Żadne zamówienie nie zostanie zafakturowane dwa razy.** Sklep czasem wysyła to samo zamówienie ponownie, gdy nie dostanie potwierdzenia. Make zapamiętuje obsłużone zamówienia i pomija powtórki.
- **Zamówienia obsługiwane po kolei.** Dwóch klientów nie kupi tej samej, ostatniej sztuki.
- **Stan magazynu zmieniany na samym końcu.** Jeśli system faktur przestanie działać w połowie, magazyn się nie rozjedzie, a Make ponowi próbę (3 razy co 5 minut).
- **Ocena ryzyka punktowa, a nie zero-jedynkowa.** Jeden sygnał (duże zamówienie, prezent wysłany do innego miasta) nie blokuje klienta. Zamówienie wstrzymuje dopiero kilka sygnałów naraz.
- **Gotowe do podłączenia prawdziwych systemów.** Make wysyła zapytania w dokładnie takim formacie, jakiego wymagają Fakturownia i InPost, więc przejście na prawdziwe konta nie zmienia logiki.
- **Wyniki da się sprawdzić.** Symulator w Pythonie tworzy zamówienia testowe i dla każdego zapisuje, na którą ścieżkę *powinno* trafić. Po teście porównuję to z tym, co faktycznie zrobił Make.

## Połączenie z raportem sprzedaży (projekt 1)

Oba projekty działają na tych samych danych i na tym samym koncie Make:

1. Raport tygodniowy wykrywa **prawdopodobny brak towaru** (kreatyna 500 g na Allegro: wcześniej ok. 20 szt. tygodniowo, teraz 0).
2. Raport trafia do bramki w Make razem z listą podejrzanych produktów.
3. Bramka sprawdza te produkty w arkuszu `Magazyn`, który scenariusz 01 aktualizuje przy każdym zamówieniu.
4. Mail i wiadomość na Slacku dostają dopisek *„KRE-500: stan w magazynie 0 szt.”*, a scenariusz 03 zamawia towar u dostawcy.

## Efekt

| Przed | Po |
|---|---|
| ok. 5 minut ręcznej pracy na zamówienie (szacunek) | 0 minut dla zwykłych zamówień; człowiek zajmuje się tylko wyjątkami |
| błędny kod pocztowy wychodzi dopiero, gdy paczka wraca | zamówienie zatrzymane przed wysyłką, obsługa dostaje maila z listą problemów |
| sprzedaż towaru, którego nie ma | klient od razu dostaje informację o opóźnieniu, nikt nie pakuje niepełnej paczki |
| podejrzane paczki za pobraniem wysyłane w ciemno | zamówienie wstrzymane, a na Slacku alert z powodami |
| „czy zamówiłem już u dostawcy?” | jeden mail dziennie do każdego dostawcy, status w arkuszu, żadnych podwójnych zamówień |

### Wyniki testów

Test na żywo w Make, 24.11.2026: 21 zamówień z symulatora, w tym jedno wysłane dwukrotnie.

| Co sprawdzałem | Wynik |
|---|---|
| Zamówienia na właściwej ścieżce | **21/21** (12× realizacja, 1× brak towaru, 4× błędne dane, 3× do sprawdzenia, 1× duplikat) |
| Uruchomienia zakończone błędem | **0** |
| Czas od zamówienia do maila z fakturą i numerem przesyłki | **ok. 3,7 s** |
| Drugie uruchomienie zamówień do dostawców tego samego dnia | **0 maili** (żadnych podwójnych zamówień) |
| Przekazanie raportu z projektu 1 (29.11.2026) | mail, Slack i arkusz w 3,5 s |

![Arkusz z zamówieniami po teście](docs/screenshots/04-arkusz-zamowienia.png)

<table><tr>
<td width="50%"><img src="docs/screenshots/06-mail-potwierdzenie.png" alt="Mail do klienta"></td>
<td width="50%"><img src="docs/screenshots/07-slack.png" alt="Powiadomienia na Slacku"></td>
</tr><tr><td align="center">Potwierdzenie dla klienta</td><td align="center">Powiadomienia na Slacku</td></tr></table>

### Czego nauczyło mnie wdrożenie

- **Niektóre formuły w Make potrafią zablokować cały scenariusz**, zanim przyjdzie pierwsze zamówienie. Sprawdzanie kodu pocztowego, telefonu i e-maila przepisałem na prostsze funkcje tekstowe, co przy okazji jest czytelniejsze dla osoby, która przejmie scenariusz.
- **Numer zamówienia trzeba zapisywać jako tekst.** Zapisany jako liczba nie był odnajdywany, więc powtórzone zamówienie przechodziło dalej. Po poprawce test z duplikatem przeszedł.
- **Wyszukiwanie w arkuszu bez wyników nie zwraca „nic”, tylko pusty wiersz.** Bez dodatkowego filtra scenariusz próbował zaktualizować nieistniejący wiersz.
- **Darmowy plan Make pozwala na 2 aktywne scenariusze.** Dlatego raport z projektu 1 dostał osobną ścieżkę w istniejącej bramce, zamiast trzeciego scenariusza, a zamówienia do dostawców uruchamiam ręcznie (na płatnym planie działałyby codziennie o 8:00 bez zmian w logice).
- **Make nie zakłada kanałów na Slacku** przy tym typie połączenia. Kanał trzeba utworzyć ręcznie, a Make tylko do niego pisze.

## Możliwe rozszerzenia

- Zatwierdzenie podejrzanego zamówienia jednym wpisem w arkuszu uruchamia jego realizację.
- Mail „paczka w drodze” po zmianie statusu przesyłki i prośba o opinię 7 dni po doręczeniu.
- Pilne ostrzeżenia z raportu tygodniowego jako zadania w Trello lub Asanie.
- Podpięcie [asystenta AI obsługi klienta](../03-asystent-ai-obslugi-klienta) (projekt 3) do skrzynki sklepu.
- Zamówienia z Allegro obsługiwane tym samym scenariuszem.

---

## Dla osób technicznych

<details>
<summary><b>Uruchomienie, struktura projektu i szczegóły</b></summary>

Szczegóły moduł po module są w [`docs/instrukcja-budowy.md`](docs/instrukcja-budowy.md), a reguły w [`docs/reguly-biznesowe.md`](docs/reguly-biznesowe.md).

### Uruchomienie

```bash
pip install -r requirements.txt
python sheets/build_sheet.py          # (opcjonalnie) świeży szablon arkusza = reset magazynu
python simulator/send_orders.py       # próbnie: 12 zamówień testowych do samples/, bez wysyłki
```

Wysyłka do Make (po zbudowaniu scenariuszy według [instrukcji](docs/instrukcja-budowy.md)):

```bash
python simulator/send_orders.py --scenario mix --count 20 --url https://hook.eu1.make.com/XXXX --inbox twoj.mail@gmail.com
python simulator/send_orders.py --scenario risk        # pojedyncze przypadki: ok | invalid | risk | stockout | duplicate
```

`--inbox` zamienia adresy klientów na aliasy Twojej skrzynki (`twoj.mail+vf12345@gmail.com`), więc wszystkie maile do „klientów” trafiają do Ciebie. Adres i skrzynkę można też wpisać do pliku `.env` (wzór: `.env.example`).

Przykładowy wynik:

```
nr         wartość  ryzyko  oczekiwana trasa     opis
#23957      223.00       0  D2: realizacja       poprawne zamówienie
#23958      183.00       0  D1: brak towaru      zawiera wyprzedany produkt KRE-500
#23963      150.99       0  A: duplikat          duplikat: ponowna dostawa webhooka
#23964     1824.00     135  C: do weryfikacji    podejrzane: nowy klient, jednorazowy e-mail, 12 szt., inne miasto, pobranie
#23966      124.99       0  B: błędne dane       błędne dane (zip)
```

### Szczegóły rozwiązania

- Wyzwalacz: webhook Shopify `orders/create`; ocena ryzyka 0–135 pkt (6 sygnałów z wagami, wstrzymanie od 50 pkt).
- Idempotencja: data store z kluczem `vf{{id}}` (tekst), ponowione webhooki są logowane i pomijane.
- Sequential processing, Break handler z 3 ponowieniami co 5 min, incomplete executions.
- Mock API w scenariuszu 02 (`?mock=…`) odpowiada w formacie Fakturowni i InPost ShipX; `kind=weekly_report` obsługuje raport z projektu 1.
- Operacje Make: 19–22 na zwykłe zamówienie (+2 w bramce), 5–7 na ścieżkach A–C.

### Struktura projektu

```
├── simulator/
│   ├── send_orders.py        # symulator webhooków Shopify: 5 scenariuszy, tryb próbny, manifest z oczekiwaną trasą
│   ├── rules.py              # reguły walidacji i ryzyka (te same co w Make)
│   ├── catalog.py            # katalog, stany startowe, dostawcy
│   └── products.csv          # ten sam katalog co w projekcie 1
├── sheets/
│   ├── VitaForge_Operacje.xlsx   # szablon do importu w Google Sheets (5 zakładek)
│   └── build_sheet.py
├── make/
│   ├── blueprints/           # scenariusze 01, 02 i 03 gotowe do importu w Make
│   └── build_gateway_blueprint.py
├── samples/                  # przykładowe zamówienia + manifest.csv
└── docs/
    ├── instrukcja-budowy.md  # wszystkie 3 scenariusze moduł po module, z formułami
    ├── reguly-biznesowe.md   # walidacja, punktacja ryzyka, magazyn
    ├── testy.md              # przypadki testowe
    └── opis-do-cv.md
```

### Kompetencje

- **Make**: router z wykluczającymi się ścieżkami, filtry, iteratory i agregatory, data store, obsługa błędów, przetwarzanie sekwencyjne
- **Integracje**: REST API, webhooki, przekształcanie danych między formatami Shopify, Fakturowni i InPost
- **Analiza procesu**: rozpisanie procesu „przed” i „po”, reguły ryzyka oparte na realnych kosztach e-commerce
- **Niezawodność i testy**: brak podwójnej obsługi, odporna kolejność kroków, symulator z oczekiwanymi wynikami

</details>

---

<details>
<summary><b>English summary</b></summary>

**End-to-end e-commerce order automation in Make** for a fictional supplements store. A Shopify `orders/create` webhook
triggers a 29-module scenario that validates customer data (email, postcode, phone, parcel locker), scores fraud/non-delivery
risk (6 weighted signals, hold at ≥50 pts), prevents double processing with a data store (Shopify retries webhooks),
checks stock per line item, issues an invoice (Fakturownia API format), creates an InPost ShipX shipment, emails the customer,
logs everything to Google Sheets and decrements stock last so a mid-run API failure cannot corrupt inventory (Break handler,
3 retries, incomplete executions, sequential processing). A daily scenario groups low-stock items per supplier and sends one
purchase-order email each. A shared webhook gateway also receives the weekly sales report from the dashboard project, confirms
its stock-out alerts against the inventory sheet and distributes it by email, Slack and a KPI history sheet. A Python simulator generates realistic Shopify payloads, including invalid, risky, out-of-stock and
duplicate orders, and records the expected route for every order, so results can be verified against Make's execution history (21/21 correct in a live test).
</details>

**Autor:** Patryk Stańczuk · projekt portfolio
