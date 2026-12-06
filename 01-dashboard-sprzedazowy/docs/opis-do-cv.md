# Jak pokazać ten projekt w CV, na LinkedIn i na rozmowie

## Do CV (sekcja „Projekty”)

**Cotygodniowy raport sprzedaży z dashboardem | Python, pandas, Make, GitHub Actions**
- Zaprojektowałem pipeline ETL łączący dane z 3 kanałów sprzedaży (sklep WWW, Allegro, Amazon) i 4 platform reklamowych. Czyści ~24 tys. wierszy (duplikaty, formaty dat, zamówienia testowe, przecinki dziesiętne) i przy każdym uruchomieniu tworzy raport jakości danych.
- Zdefiniowałem KPI pod decyzje biznesowe: marża po prowizjach, po logistyce i po reklamie (CM1/CM3), MER, zwroty, retencja. Definicje są w jednym module, a test automatyczny pilnuje, że dashboard i raport pokazują te same liczby.
- Zaprojektowałem alerty (spadek kanału, brak towaru, niski MER) i sprawdziłem je testem wstecznym na całym roku. Zmiana punktu odniesienia z poprzedniego tygodnia na średnią z 4 tygodni oraz probabilistyczne wykrywanie braków towaru zmniejszyły liczbę fałszywych alertów krytycznych z 16 do 1 rocznie.
- Zbudowałem interaktywny dashboard HTML/SVG działający offline bez licencji BI oraz cotygodniowy raport PDF i e-mail z rekomendowanymi działaniami, dystrybuowany przez Make (e-mail z PDF, Slack, historia KPI w Google Sheets) z harmonogramem w GitHub Actions. W portfolio harmonogram i wysyłka są wyłączone (tryb demo, uruchomienie ręczne), żeby nic nie wychodziło na zewnątrz. Alert braku towaru jest w Make potwierdzany stanem z magazynu prowadzonego przez moją automatyzację zamówień (projekt 2).

Wersja skrócona (1 linijka):
> Automatyczny raport sprzedaży e-commerce dla 3 kanałów: ETL w Pythonie, KPI rentowności kanałów, alerty braków towaru sprawdzone testem wstecznym i dystrybucja przez Make.

## Post na LinkedIn (szkic)

> Ile czasu zajmuje Ci poniedziałkowy raport sprzedaży z Allegro, sklepu i Amazona? 📊
>
> Zbudowałem pipeline, który czyści eksporty z trzech kanałów, liczy marżę po prowizjach, logistyce i reklamie, wykrywa problemy i wysyła raport przez Make.
>
> Najciekawsza lekcja: pierwsza wersja alertów porównywała tydzień z poprzednim tygodniem. Test na całym roku pokazał 16 fałszywych alarmów krytycznych, czyli właściciel szybko przestałby je czytać. Po zmianie na średnią z 4 tygodni i rachunek prawdopodobieństwa dla braków towaru został 1 fałszywy alarm, a prawdziwy problem (wyprzedana kreatyna na Allegro) nadal był wykrywany. Raport sam liczy, że brak towaru tłumaczy ok. 55% spadku w kanale.
>
> Druga lekcja: Allegro ma 36% przychodu, ale ponad połowę marży po wszystkich kosztach zmiennych.
>
> Stack: Python + pandas, dashboard w czystym HTML/SVG, Make, GitHub Actions.
>
> #ecommerce #automatyzacja #make #python #analizadanych

## Na rozmowie: jak opowiedzieć projekt w 2 minuty

1. **Problem**: właściciel sklepu z 3 kanałami traci kilka godzin tygodniowo na ręczny raport, a o problemach dowiaduje się za późno.
2. **Decyzja architektoniczna**: Python liczy (powtarzalnie, wersjonowane, z testami), Make komunikuje (biznes sam zmienia odbiorców i treści).
3. **Pokaż dashboard**: na górze alerty tygodnia W47 (brak kreatyny na Allegro i spadek kanału z wyliczonym udziałem braku towaru).
4. **Pokaż jedną liczbę, która zmienia decyzję**: Allegro ma mniejszy przychód niż sklep WWW, ale większą marżę po logistyce i reklamie (~33% vs ~17% przychodu).
5. **Pokaż, że sprawdzasz własną pracę**: test wsteczny alertów (16 → 1 fałszywy alarm) i test zgodności dashboardu z raportem.
6. **Co dalej u klienta**: prawdziwe API, stany magazynowe (alert przed brakiem towaru, a nie po nim), kohorty zakupów powtórnych.

Pytania, na które warto mieć odpowiedź:
- *Dlaczego MER Allegro wynosi ~19×?* To nie jest ROAS kampanii, tylko cały przychód kanału podzielony przez wydatki na Allegro Ads. Większość sprzedaży na Allegro jest organiczna. Do oceny kampanii służy ROAS z panelu reklamowego.
- *Czy marża uwzględnia logistykę?* Tak. Koszt wysyłki na zamówienie to jawne założenie w `config.py` (11–16 zł), do podmiany na faktury firmy. Liczy się też dla zamówień zwróconych.
- *Skąd wiesz, że klient z Allegro to ten sam co w sklepie?* W demo tak jest z założenia. W praktyce Amazon maskuje dane kupującego, więc klientów powracających liczyłbym osobno dla każdego kanału.
- *Czy to działa na prawdziwych danych?* Pipeline ma tryb `--skip-generate` dla eksportów w `data/raw/`, a scenariusz pobierania danych z API jest opisany w `automation/make-scenariusz.md`. Projekt był testowany na danych demo i to warto powiedzieć wprost.
- *Dlaczego nie Power BI / Looker Studio?* Zero licencji, działa offline, pełna kontrola. Ten sam `orders_clean.csv` można podpiąć do BI, gdy firma urośnie.
- *Jak wykrywasz brak towaru bez danych z magazynu?* Produkt sprzedawał się w kanale w każdym z 4 ostatnich tygodni, a teraz ma 0 sztuk. Przy jego średniej liczbie zamówień taki tydzień zdarza się przypadkiem rzadziej niż raz na 1000 tygodni (rozkład Poissona). Potem Make potwierdza alert stanem z zakładki `Magazyn`, którą prowadzi moja automatyzacja zamówień (projekt 2): w W47 kreatyna miała 0 szt. Następny krok to alert *przed* brakiem, liczony z dni zapasu.
