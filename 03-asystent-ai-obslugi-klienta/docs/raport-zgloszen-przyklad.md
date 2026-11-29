# Raport zgłoszeń · asystent AI obsługi klienta VitaForge

Okres: 2026-11-29 – 2026-11-29 · zgłoszeń: **45** · kanały: test 45
Wygenerowano: 2026-11-29 14:57 · **dane przykładowe (wiadomości testowe)**

## Najważniejsze liczby

| Wskaźnik | Wartość |
|---|---|
| Sprawy załatwione bez człowieka (AUTO) | **26 z 45 (58%)** |
| Szkice do akceptacji (DRAFT) | 16 (36%) |
| Przejęte od razu przez konsultanta (ESKALACJA) | 3 (7%) |
| Szacowany oszczędzony czas zespołu | **3.6 h z 4.5 h (79%)** |
| Klienci zdenerwowani lub niezadowoleni | 3 (7%) |
| Flagi bezpieczeństwa | 2 |
| Czas odpowiedzi (mediana / maks.) | 0 ms / 6 ms |

## Wnioski

- Najczęstszy powód przekazania do człowieka: „reklamacja wymaga decyzji konsultanta” (5×).
- Klienci 3× pytali o niedostępny produkt Kreatyna monohydrat 500 g: sygnał dla zakupów, żeby przyspieszyć dostawę.
- Pytania o opóźnione przesyłki: 2. Warto sprawdzić terminowość przewoźnika.

## O co pytają klienci

| Intencja | Zgłoszeń | Udział | Z tego AUTO |
|---|---|---|---|
| status_zamowienia | 8 | 18% | 75% |
| dostawa | 5 | 11% | 100% |
| zwrot | 5 | 11% | 80% |
| reklamacja | 5 | 11% | 0% |
| platnosc | 5 | 11% | 80% |
| produkt | 4 | 9% | 100% |
| zdrowie | 4 | 9% | 0% |
| inne | 4 | 9% | 0% |
| dostepnosc | 3 | 7% | 100% |
| zmiana_zamowienia | 2 | 4% | 0% |

## Dlaczego sprawy trafiły do człowieka

| Powód | Zgłoszeń |
|---|---|
| reklamacja wymaga decyzji konsultanta | 5 |
| pytanie zdrowotne: odpowiedź sprawdza człowiek | 4 |
| nierozpoznana intencja | 3 |
| przesyłka opóźniona | 2 |
| zmiana lub anulowanie zamówienia wymaga działania konsultanta przed wysyłką | 2 |
| możliwa próba manipulacji asystentem | 2 |
| zamówienie wstrzymane do weryfikacji: kontakt konsultanta | 1 |
| groźba działań prawnych lub zgłoszenia do instytucji | 1 |

## Popyt na niedostępne produkty (dla działu zakupów)

| Produkt | SKU | Pytań klientów |
|---|---|---|
| Kreatyna monohydrat 500 g | KRE-500 | 3 |
| Ashwagandha KSM-66 | ASHW | 1 |

## Nastrój klientów

pozytywny: 1 · neutralny: 41 · negatywny: 2 · zly: 1

## Flagi bezpieczeństwa

| Flaga | Liczba |
|---|---|
| możliwa próba manipulacji asystentem (prompt injection) | 2 |

## Eskalacje do przejrzenia (dane osobowe zamaskowane)

| Czas | Intencja | Powód | Wiadomość |
|---|---|---|---|
| 14:57 | zmiana_zamowienia | zmiana lub anulowanie zamówienia wymaga działania konsultanta przed wysyłką | Chcę anulować zamówienie #23957, pomyliłem rozmiar pasa |
| 14:57 | inne | groźba działań prawnych lub zgłoszenia do instytucji | To jest SKANDAL!!! Trzeci raz piszę i NIKT nie odpowiada, zgłaszam sprawę do UOKiK |
| 14:57 | zmiana_zamowienia | zmiana lub anulowanie zamówienia wymaga działania konsultanta przed wysyłką | Da się zmienić paczkomat w zamówieniu 23956? Wyjeżdżam |

## Założenia szacunku czasu

- ręczna obsługa jednej wiadomości: 6 min (przeczytanie, sprawdzenie zamówienia/magazynu, odpowiedź),
- akceptacja gotowego szkicu (DRAFT): 2 min; szkic przy nierozpoznanej intencji liczony jak eskalacja,
- eskalacja: oszczędzone 1 min (sprawa przychodzi sklasyfikowana, z kontekstem i powodem).
Założenia warto zastąpić zmierzonym czasem obsługi u klienta (parametry `--min-manual`, `--min-review`, `--min-triage`).
