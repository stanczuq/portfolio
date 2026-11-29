# Automatyzacja obsługi zamówień e-commerce w Make

**Od nowego zamówienia do faktury, etykiety InPost i maila do klienta, bez ręcznej pracy. Z walidacją danych, oceną ryzyka, kontrolą magazynu i automatycznym zamawianiem u dostawców.**

Make · Google Sheets · Gmail · Slack · REST API (Fakturownia, InPost ShipX) · Python (symulator i testy)

![Scenariusz główny w Make](docs/screenshots/01-scenariusz-glowny.png)

> Projekt dla fikcyjnego sklepu z suplementami **VitaForge**, tego samego co w projekcie
> [Dashboard sprzedażowy z raportem](../01-dashboard-sprzedazowy). Dashboard pokazuje, *co się dzieje*
> w sprzedaży. Ta automatyzacja *obsługuje* każde zamówienie, zanim ktokolwiek musi na nie spojrzeć.

---

## Problem biznesowy

W małym sklepie internetowym każde zamówienie to kilka ręcznych kroków w różnych systemach:

1. sprawdzić, czy dane klienta są kompletne (kod pocztowy, telefon, paczkomat),
2. sprawdzić stan magazynu,
3. wystawić fakturę w programie do faktur,
4. utworzyć przesyłkę u kuriera i skopiować numer śledzenia,
5. wysłać klientowi maila z fakturą i numerem przesyłki,
6. pilnować, czego zaczyna brakować, i pamiętać o zamówieniu u dostawcy.

Przy 40 zamówieniach dziennie i ok. 5 minutach na zamówienie to **ponad 3 godziny dziennie** przepisywania danych (szacunek).
Do tego dochodzą błędy: paczka z literówką w kodzie pocztowym wraca, wyprzedany produkt zostaje sprzedany,
a nieodebrane pobranie za 1800 zł to koszt wysyłki w dwie strony i towar zablokowany na dwa tygodnie.

## Rozwiązanie

Trzy scenariusze Make, które przejmują cały proces i angażują człowieka tylko tam, gdzie decyzja wymaga oceny.

```mermaid
flowchart LR
    SH["Sklep (Shopify)<br/>webhook orders/create"] --> V["Walidacja danych<br/>+ ocena ryzyka<br/>(0–135 pkt)"]
    V --> DS{"Data store:<br/>już przetworzone?"}
    DS -->|tak| A["A · Duplikat<br/>zignoruj, zaloguj"]
    DS -->|nie| R{Router}
    R -->|błędy danych| B["B · Mail do obsługi<br/>log w arkuszu"]
    R -->|"ryzyko ≥ 50"| C["C · Wstrzymaj<br/>Slack + arkusz<br/>decyzja człowieka"]
    R -->|OK| M["Sprawdź magazyn<br/>(każda pozycja)"]
    M -->|brak| D1["D1 · Mail do klienta<br/>o opóźnieniu + Slack"]
    M -->|dostępne| F["Faktura<br/>(Fakturownia API)"] --> P["Przesyłka<br/>(InPost ShipX API)"] --> E["Mail do klienta<br/>faktura + tracking"] --> L["Log + zdjęcie<br/>ze stanu"]
    L -.-> S3["Scenariusz 03 · codziennie 8:00<br/>stany ≤ progu → mail do dostawcy"]
    L -.-> MG[("Arkusz: Magazyn")]
    RAP["Raport tygodniowy<br/>z dashboardu (projekt 1)"] --> BR["02 · Bramka webhooków"] --> MG
    BR --> OUT["Gmail z PDF · Slack #sprzedaz<br/>· historia KPI"]
```

| Scenariusz | Wyzwalacz | Co robi |
|---|---|---|
| **01 · Przyjęcie i realizacja zamówienia** | webhook z Shopify | 29 modułów, 5 tras: walidacja, ryzyko, idempotencja, magazyn, faktura, przesyłka, komunikacja |
| **02 · Bramka webhooków** | webhook | `?mock=…` udaje Fakturownię i InPost w ich formacie odpowiedzi (produkcja = podmiana 2 adresów); `kind=weekly_report` przyjmuje raport tygodniowy z [dashboardu](../01-dashboard-sprzedazowy), potwierdza braki stanem z zakładki `Magazyn` i rozsyła go (Gmail z PDF, Slack, historia KPI) |
| **03 · Stany → zamówienia do dostawców** | codziennie 8:00 | produkty poniżej progu grupuje per dostawca i wysyła **jeden** mail z tabelą do każdego |

Szczegóły, moduł po module, są w [`docs/instrukcja-budowy.md`](docs/instrukcja-budowy.md), a reguły w [`docs/reguly-biznesowe.md`](docs/reguly-biznesowe.md).

### Decyzje projektowe, które robią różnicę

- **Idempotencja.** Shopify ponawia webhooki, gdy nie dostanie odpowiedzi. Data store pamięta przetworzone ID, więc żadne zamówienie nie zostanie zafakturowane dwa razy.
- **Sequential processing.** Zamówienia są przetwarzane po kolei, więc dwóch klientów nie kupi tej samej ostatniej sztuki.
- **Stan zdejmowany na końcu.** Jeśli API faktur padnie w połowie, magazyn się nie rozjedzie, a wykonanie czeka w *incomplete executions* na ponowienie (3 próby co 5 min).
- **Ryzyko punktowe zamiast pojedynczych reguł.** Jeden sygnał (duże zamówienie, prezent do innego miasta) nie blokuje klienta. Wstrzymuje dopiero kombinacja sygnałów.
- **Kontraktowy mock API.** Scenariusz 01 wysyła zapytania w prawdziwym formacie Fakturowni i InPost ShipX, a mock odpowiada w ich formacie. Przejście na produkcję nie zmienia logiki.
- **Symulator jako wyrocznia testów.** `simulator/rules.py` to te same reguły co w Make. Dla każdego zamówienia testowego zapisuje, co Make *powinien* zrobić, więc wynik da się porównać.

## Połączenie z dashboardem sprzedażowym (projekt 1)

Oba projekty działają na tych samych danych i tym samym koncie Make:

1. Dashboard co poniedziałek wykrywa w danych sprzedażowych **możliwy brak towaru** (kreatyna 500 g na Allegro: ~20 szt. tygodniowo, a teraz 0).
2. GitHub Actions wysyła raport na webhook bramki (`kind=weekly_report`) razem z listą podejrzanych SKU.
3. Bramka sprawdza te SKU w zakładce `Magazyn`, którą na bieżąco aktualizuje scenariusz 01 przy każdym zamówieniu.
4. E-mail i wiadomość na Slacku dostają dopisek *„KRE-500: stan w magazynie 0 szt.”*: alert z danych sprzedażowych jest potwierdzony danymi operacyjnymi, a scenariusz 03 zamawia towar u dostawcy.

Szczegóły trasy: [`01-dashboard-sprzedazowy/automation/make-scenariusz.md`](../01-dashboard-sprzedazowy/automation/make-scenariusz.md).

## Efekt

| Przed | Po |
|---|---|
| ~5 min ręcznej pracy na zamówienie (szacunek) | 0 min dla zamówień na trasie D2; człowiek zajmuje się tylko wyjątkami |
| błędny kod pocztowy wychodzi przy zwrocie paczki | zamówienie zatrzymane przed wysyłką, obsługa dostaje maila z listą problemów |
| sprzedaż wyprzedanego towaru | klient od razu dostaje informację o opóźnieniu, nikt nie pakuje niepełnej paczki |
| podejrzane pobrania wysyłane w ciemno | wstrzymanie i alert na Slacku z powodami (np. 135 pkt: 6 sygnałów) |
| „zamówiłem już u dostawcy?” | jeden mail dziennie do każdego dostawcy, status w arkuszu, zero podwójnych zamówień |

### Wyniki testów

Test na żywo w Make, 24.11.2026: 21 webhooków z symulatora (`--scenario mix --count 20`, w tym ponowiona dostawa jednego zamówienia).

| Metryka | Wynik |
|---|---|
| Zgodność trasy z oczekiwaną (manifest symulatora vs arkusz) | **21/21** (12× D2, 1× D1, 4× B, 3× C, 1× A) |
| Wykonania zakończone błędem | **0** |
| Średni czas obsługi zamówienia D2 (faktura + przesyłka + mail + arkusz + magazyn) | **ok. 3,7 s** |
| Operacje Make na zamówienie D2 | 19–22 (+2 w Mock API) |
| Trasy A–C | 5–7 operacji |
| Scenariusz 03: drugie uruchomienie tego samego dnia | **0 maili** (żadnych podwójnych zamówień u dostawców) |
| Bramka po dodaniu trasy raportu (29.11.2026) | trasy mock bez zmian (201/201/400); raport z dashboardu: e-mail, Slack i arkusz w 3,5 s, 9 operacji |

![Zakładka Zamówienia po teście](docs/screenshots/04-arkusz-zamowienia.png)

<table><tr>
<td width="50%"><img src="docs/screenshots/06-mail-potwierdzenie.png" alt="Mail do klienta"></td>
<td width="50%"><img src="docs/screenshots/07-slack.png" alt="Alerty na Slacku"></td>
</tr><tr><td align="center">Potwierdzenie dla klienta</td><td align="center">Alerty na Slacku</td></tr></table>

---

### Czego nauczyło mnie wdrożenie (rzeczy, których nie ma w dokumentacji)

- **Wyrażenia regularne w formułach Make wywracały cały scenariusz** („Cannot initialize the scenario”), zanim przyszło pierwsze zamówienie. Walidację kodu pocztowego, telefonu i e-maila przepisałem na funkcje tekstowe (`length`, `substring`, `contains`), co dodatkowo jest czytelniejsze dla osoby, która przejmie scenariusz.
- **Klucz w data store musi być tekstem.** ID zamówienia z Shopify to liczba i sprawdzenie „czy już przetworzone” go nie znajdowało, więc ponowiony webhook przechodził dalej. Klucz `vf{{id}}` naprawił idempotencję, co potwierdził test z duplikatem.
- **„Search rows” bez wyników zwraca pusty pakiet**, a nie zero pakietów. Bez filtra za tym modułem scenariusz 03 próbował aktualizować wiersz „undefined”.
- **Plan Free pozwala na 2 aktywne scenariusze.** Aktywne są 01 i bramka webhooków (02), a scenariusz 03 uruchamiam przyciskiem *Run once* (na płatnym planie działa codziennie o 8:00 bez zmian w logice). Raport tygodniowy z dashboardu też potrzebował aktywnego webhooka, więc zamiast trzeciego scenariusza dostał własną trasę w bramce: router kieruje żądania po parametrze `mock` albo polu `kind`.
- **Połączenie Slack „user” nie tworzy kanałów** (brak uprawnienia `channels:write`). Kanał `#sprzedaz` trzeba założyć ręcznie, a Make tylko do niego pisze.

---

## Uruchomienie

```bash
pip install -r requirements.txt
python sheets/build_sheet.py          # (opcjonalnie) świeży szablon arkusza = reset magazynu
python simulator/send_orders.py       # dry run: 12 zamówień testowych do samples/, bez wysyłki
```

Wysyłka do Make (po zbudowaniu scenariuszy według [instrukcji](docs/instrukcja-budowy.md)):

```bash
python simulator/send_orders.py --scenario mix --count 20 --url https://hook.eu1.make.com/XXXX --inbox twoj.mail@gmail.com
python simulator/send_orders.py --scenario risk        # pojedyncze przypadki: ok | invalid | risk | stockout | duplicate
```

`--inbox` zamienia e-maile klientów na aliasy Twojej skrzynki (`twoj.mail+vf12345@gmail.com`), więc wszystkie maile do „klientów” trafią do Ciebie.
Adres i skrzynkę możesz też wpisać do pliku `.env` (wzór: `.env.example`).

Przykładowy wynik:

```
nr         wartość  ryzyko  oczekiwana trasa     opis
#23957      223.00       0  D2: realizacja       poprawne zamówienie
#23958      183.00       0  D1: brak towaru      zawiera wyprzedany produkt KRE-500
#23963      150.99       0  A: duplikat          duplikat: ponowna dostawa webhooka
#23964     1824.00     135  C: do weryfikacji    podejrzane: nowy klient, jednorazowy e-mail, 12 szt., inne miasto, pobranie
#23966      124.99       0  B: błędne dane       błędne dane (zip)
```

## Struktura projektu

```
├── simulator/
│   ├── send_orders.py        # symulator webhooków Shopify: 5 scenariuszy, dry run, manifest z oczekiwaną trasą
│   ├── rules.py              # reguły walidacji i ryzyka (lustro modułu 3 w Make)
│   ├── catalog.py            # katalog, stany startowe, dostawcy
│   └── products.csv          # ten sam katalog co w dashboardzie
├── sheets/
│   ├── VitaForge_Operacje.xlsx   # szablon do importu w Google Sheets (5 zakładek)
│   └── build_sheet.py
├── make/
│   ├── blueprints/           # 01, 02 (bramka: Mock API + raport) i 03: gotowe do importu (Import blueprint)
│   └── build_gateway_blueprint.py
├── samples/                  # przykładowe payloady zamówień + manifest.csv
└── docs/
    ├── instrukcja-budowy.md  # wszystkie 3 scenariusze moduł po module, z formułami
    ├── reguly-biznesowe.md   # walidacja, punktacja ryzyka, magazyn
    ├── testy.md              # 8 przypadków testowych + lista zrzutów ekranu
    └── opis-do-cv.md
```

## Kompetencje

- **Automatyzacja procesów w Make**: router z wykluczającymi się trasami, filtry, iteratory i agregatory (w tym grupowanie), data store, error handlery, incomplete executions, sequential processing
- **Integracje API**: REST/JSON, webhooki, mapowanie danych między formatami Shopify → Fakturownia → InPost ShipX, mock kontraktowy
- **Analiza procesu biznesowego**: mapowanie procesu AS-IS → TO-BE, reguły ryzyka oparte na realnych kosztach e-commerce (pobrania, odsprzedawcy)
- **Niezawodność**: idempotencja, kolejność operacji odporna na awarie, ponowienia
- **Testowanie**: symulator danych, przypadki brzegowe, oczekiwane wyniki zapisane przed testem

## Możliwe rozszerzenia

- Decyzja „Zatwierdź” w arkuszu `Do weryfikacji` uruchamia realizację (Google Sheets › Watch rows → ten sam ciąg co trasa D2)
- Śledzenie statusu przesyłki (InPost tworzy etykietę asynchronicznie) i mail „paczka w drodze”
- Prośba o opinię 7 dni po doręczeniu
- Alert krytyczny z raportu tygodniowego jako zadanie w Trello/Asana (rozszerzenie trasy raportu w bramce)
- Klasyfikacja maili od klientów przez LLM i podpięcie [Asystenta AI obsługi klienta](../03-asystent-ai-obslugi-klienta) (projekt 3)
- Zamówienia z Allegro (REST API) obsługiwane tym samym scenariuszem po normalizacji do formatu Shopify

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
its stock-out alerts against the live inventory sheet and distributes it by email, Slack and a KPI history sheet. A Python simulator generates realistic Shopify payloads including invalid, risky, out-of-stock and
duplicate orders, and records the expected route for every order so results can be verified against Make's execution history.
</details>

**Autor:** Patryk Stańczuk · projekt portfolio
