# Jak pokazać ten projekt w CV i na rozmowie

## Do CV (sekcja „Projekty”)

**Odzyskiwanie porzuconych koszyków z AI | n8n, Google Gemini API, Google Sheets, Gmail, Slack, webhook**
- Zbudowałem w n8n (self-hosted w Dockerze) kampanię przypomnień o porzuconych koszykach, która co godzinę sprawdza koszyki i wysyła do 2 spersonalizowanych maili na klienta.
- Kto dostaje maila, kiedy i z jaką ofertą, wyznaczają reguły w kodzie (zgoda marketingowa, odstępy 1 h / 24 h, rabat 10% od 200 zł albo darmowa dostawa poniżej, wygaszenie po 72 h, brak maili przy wyprzedanym towarze), a model Gemini pisze treść dopasowaną do produktów w koszyku (JSON: temat, treść, argument sprzedażowy).
- Duże koszyki (od 400 zł) trafiają na Slacka do sprzedaży, a webhook ze sklepu oznacza koszyk jako odzyskany tylko wtedy, gdy zakup nastąpił po mailu z kampanii (atrybucja do mierzenia skuteczności).
- Dodałem węzeł kontroli treści po tym, jak test na prawdziwym koncie pokazał, że 3 z 5 maili od AI zawierały oświadczenia zdrowotne mimo zakazu w promptcie; kontrola blokuje je (i obce kody rabatowe), a po poprawce promptu 5/5 maili przechodzi bez zmian.
- Logikę pokryłem testami (20 przypadków reguł, 15 przypadków kontroli treści na prawdziwych odpowiedziach Gemini); tryb testowy kieruje wszystkie maile na adres testowy.

Wersja skrócona (1 linijka):
> Kampania porzuconych koszyków w n8n: reguły decydują o wysyłce i rabacie, Gemini pisze spersonalizowany mail (JSON), kontrola treści blokuje oświadczenia zdrowotne i obce kody, Gmail, Google Sheets, Slack i webhook mierzący odzyskaną sprzedaż; koszt 0 zł.

## Na rozmowie: 2 minuty

1. **Problem:** ok. 70% koszyków w e-commerce jest porzucanych, a mały sklep zwykle nie ma na to żadnego procesu albo wysyła wszystkim ten sam rabat.
2. **Pokaż workflow:** co godzinę → arkusz → reguły → AI → Gmail → aktualizacja koszyka i log → Slack dla dużych koszyków; osobno webhook „zamówienie złożone”.
3. **Jedna decyzja projektowa:** AI nie wymyśla rabatów. Wysokość oferty liczy kod z wartości koszyka, model dostaje ją jako gotowy fakt i odpowiada tylko za treść. Tak sklep kontroluje marżę.
4. **Pokaż wynik:** mail do klienta z białkiem i omegą (kod 10%) obok maila z wyprzedaną kreatyną, gdzie AI uczciwie pisze, że produktu chwilowo nie ma.
5. **Co dalej:** dane koszyków z API Shopify / WooCommerce zamiast arkusza, test A/B tematów maili, raport skuteczności (odzyskana kwota / liczba maili).

Pytania, na które warto mieć odpowiedź:
- *Skąd w prawdziwym sklepie brać koszyki?* Shopify i WooCommerce mają webhooki i API porzuconych koszyków (checkouts). Arkusz w projekcie zastępuje to API, workflow zmienia się tylko w węźle „Pobierz koszyki”.
- *A RODO i spam?* Mail idzie tylko do osób ze zgodą marketingową, maksymalnie 2 wiadomości, każda ze stopką i linkiem wypisu. W produkcji wysyłkę robiłbym przez narzędzie do mailingu (np. Brevo) zamiast Gmaila, ze względu na limity i dostarczalność.
- *Czemu rabat dopiero w drugim mailu?* Część klientów wraca sama po przypomnieniu. Rabat od razu uczy klientów porzucać koszyk, żeby dostać kod, i obniża marżę bez potrzeby.
- *Jak AI nie napisze czegoś niezgodnego z prawem?* Sam prompt nie wystarczył: w pierwszym teście Gemini napisał, że omega-3 „zadba o prawidłowe funkcjonowanie organizmu”, choć prompt tego zabraniał. Dlatego po AI jest węzeł kontroli treści (kod, nie model), który taki mail zatrzymuje i wysyła bezpieczny szablon. Oferta i kod też pochodzą z reguł, a kontrola sprawdza, czy model nie wpisał innego kodu.
- *Jaki był najtrudniejszy problem?* Błąd, którego nie było widać w testach jednostkowych: w n8n gałęzie IF wykonują się po kolei, więc awaria Slacka w gałęzi „mail” zatrzymywała gałąź „zamknij koszyk”. Powiadomienia ustawiłem jako niekrytyczne (On Error → Continue).
- *Jak mierzysz skuteczność?* Webhook ze sklepu oznacza koszyk jako odzyskany tylko wtedy, gdy wcześniej wysłano maila. Z arkusza widać, ile koszyków wróciło po mailu 1, a ile po mailu 2 z rabatem.
- *Czym różni się od projektu ze zwrotami?* Tamten reaguje na zdarzenie (formularz). Ten jest procesem cyklicznym z pamięcią stanu (etap kampanii w arkuszu) i dwoma wejściami: harmonogramem i webhookiem.
