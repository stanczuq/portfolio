# Jak pokazać ten projekt w CV i na rozmowie

## Do CV (sekcja „Projekty”)

**Obsługa zwrotów i reklamacji z AI | n8n, Google Gemini API, Google Sheets, Gmail, Slack**
- Zbudowałem w n8n (self-hosted w Dockerze) workflow, który przyjmuje zgłoszenia zwrotów i reklamacji z formularza, sprawdza zamówienie w Google Sheets i odpowiada klientowi mailem w kilka sekund.
- Rozdzieliłem decyzję od komunikacji: termin zwrotu i ścieżkę obsługi wyznaczają reguły w kodzie (5 ścieżek), a model Gemini klasyfikuje zgłoszenie (kategoria, sentyment, priorytet) i pisze odpowiedź w ustrukturyzowanym formacie JSON.
- Reklamacje i zgłoszenia o wysokim priorytecie trafiają na Slacka z podsumowaniem od AI, a każde zgłoszenie do logu w arkuszu.
- Przetestowałem wszystkie 5 ścieżek; z testów wyciągnąłem regułę do wdrożenia (pomyłka sklepu zgłoszona jako „zwrot” powinna trafić do zespołu jak reklamacja).

Wersja skrócona (1 linijka):
> Automatyzacja zwrotów i reklamacji w n8n: reguły regulaminu decydują, Gemini klasyfikuje zgłoszenie i pisze odpowiedź (JSON), Gmail, log w Google Sheets i alerty na Slacku; koszt 0 zł.

## Na rozmowie: 2 minuty

1. **Problem:** ręczne zwroty to kilka minut na zgłoszenie i niespójne decyzje.
2. **Pokaż workflow:** formularz → arkusz → reguły → AI → Gmail → log → Slack.
3. **Jedna decyzja projektowa:** AI nie decyduje, czy zwrot jest przyjęty. To liczy kod, model dostaje gotową decyzję i pisze treść.
4. **Pokaż wynik:** reklamacja zdenerwowanego klienta → priorytet wysoki, mail zaczynający się od przeprosin, powiadomienie na Slacku.
5. **Co dalej:** reguła z testów, formularz w Shopify, akceptacja reklamacji przyciskiem na Slacku.

Pytania, na które warto mieć odpowiedź:
- *Dlaczego n8n, skoro znasz Make?* Chciałem pokazać oba narzędzia. n8n można postawić u siebie (dane nie wychodzą poza firmę, brak limitu operacji), ma wbudowane węzły AI (LLM Chain, parser JSON) i kod w JavaScripcie tam, gdzie no-code nie wystarcza.
- *Co, jeśli AI zwróci zły format?* Structured Output Parser wymusza schemat JSON. Kolejny krok produkcyjny to Error Workflow w n8n: przy błędzie zgłoszenie idzie na Slacka do ręcznej obsługi, a klient dostaje standardowe potwierdzenie.
- *Dlaczego darmowy Gemini, a nie płatny model?* Do portfolio z fikcyjnymi danymi darmowy plan wystarczy. Przy prawdziwych danych klientów wybrałbym plan płatny, bo w darmowym Google może używać danych do trenowania (RODO).
- *Ile to kosztuje u klienta?* n8n self-hosted: tylko serwer (kilkadziesiąt zł miesięcznie). Model klasy „flash-lite” przy krótkim zgłoszeniu kosztuje ułamki grosza na sprawę.
- *Jaki był najtrudniejszy problem?* Środowisko, a nie logika: Google wyłączył model ustawiony domyślnie (`gemini-2.5-flash`, błąd 404), a n8n uruchomiony w oknie terminala wyłączał się po jego zamknięciu. Rozwiązanie: aktualny model i kontener uruchamiany w tle w Docker Desktop.
