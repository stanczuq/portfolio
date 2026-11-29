# Forge Pro: aplikacja treningowa (PWA)

**Dziennik treningowy na telefon, który prowadzi przez plan z periodyzacją, zapisuje każdą serię i sam liczy progres. Działa offline, instaluje się jak aplikacja i synchronizuje między urządzeniami.**

JavaScript (bez frameworka) · PWA (Service Worker, manifest) · Firebase Auth + Firestore · Google Sheets API · SVG · node:test

🌐 **Aplikacja na żywo: https://forgeproapp.github.io/Aplikacja-treningowa-FORGE/**
💻 **Kod źródłowy: https://github.com/Forgeproapp/Aplikacja-treningowa-FORGE**

![Ekran treningu, edytor planu i wykres progresu 1RM](docs/screenshots/forge-hero.png)

> Projekt własny, poza serią VitaForge. Zbudowany z doświadczenia trenera przygotowania fizycznego:
> narzędzie, którego sam potrzebowałem do prowadzenia siebie i podopiecznych.
> Na zrzucie z wykresem historia treningów jest przykładowa.

---

## Problem

Plan treningowy zwykle żyje w Excelu albo w notatkach, a ciężary z siłowni w głowie lub na kartce.
Przez to trudno trzymać się periodyzacji (który tydzień, ile serii, jakie RIR), a progres widać dopiero po miesiącach, jeśli w ogóle.
Gotowe aplikacje albo nie obsługują planów z rozpiską na tygodnie, albo zamykają dane w swoim ekosystemie.

## Co robi

| Moduł | Funkcje |
|---|---|
| **Trening** | plan na bieżący tydzień, prowadzenie sesji seria po serii, timer przerwy z dźwiękiem, blokada wygaszania ekranu, automatyczne przejście do kolejnego tygodnia cyklu |
| **Edytor** | wiele planów, cykle 1–16 tygodni, RIR i przerwy per tydzień, bloki ćwiczeń zmieniające się w trakcie cyklu, superserie, przeciąganie ćwiczeń, biblioteka ćwiczeń i treningów |
| **Statystyki** | tygodniowa objętość na partię mięśniową względem progów MV / MEV / MAV / MRV, wykres szacowanego 1RM (wzór Epleya), najcięższej serii i tonażu, pomiary ciała i masa |
| **Historia** | wyszukiwarka po ćwiczeniu lub planie, tonaż każdej sesji |
| **Wiki** | baza wiedzy o pojęciach treningowych używanych w aplikacji |
| **Dane** | działa offline (localStorage + cache Service Workera), synchronizacja przez Firebase (konto gościa lub Google), udostępnianie planu linkiem, synchronizacja historii z Google Sheets |

## Decyzje techniczne

- **Offline first.** Każda zmiana zapisuje się najpierw lokalnie; chmura jest dodatkiem. Na siłowni bez zasięgu aplikacja działa normalnie.
- **Bezpieczna synchronizacja wielu urządzeń.** Licznik edycji (`editSeq`) i uzgadnianie stanu z serwerem przy starcie: starsza kopia z telefonu nie nadpisze nowszego planu z komputera.
- **Logika planu oddzielona od interfejsu.** Moduł `forge-plan.js` (bloki tygodniowe, superserie, partie mięśniowe, gotowy plan 12-tygodniowy) jest czystym JavaScriptem z testami jednostkowymi (`node --test js/forge-plan.test.mjs`, 9 testów).
- **Dopracowane pod iOS jako PWA.** Własne okna potwierdzeń zamiast `confirm()` (które w trybie standalone potrafi nie działać), zachowanie pozycji przewijania, stabilny pasek zakładek.
- **Zero kosztów utrzymania.** GitHub Pages + darmowy plan Firebase.

## Kierunek rozwoju

Wersja dla trenera i podopiecznych: osobne widoki trenera i klienta oraz automatyzacja onboardingu
(ankieta → wyliczenie zapotrzebowania i planu → folder i arkusz klienta → kod aktywacji wysyłany mailem po akceptacji trenera → cotygodniowy raport odchyleń).
To ten sam wzorzec co w pozostałych projektach portfolio: automat robi rutynę, człowiek zatwierdza decyzje.

## Uruchomienie lokalne

```bash
git clone https://github.com/Forgeproapp/Aplikacja-treningowa-FORGE
cd Aplikacja-treningowa-FORGE
python3 -m http.server 8000     # http://localhost:8000
node --test js/forge-plan.test.mjs
```

---

<sub>**English:** Forge Pro is an offline-first strength-training PWA written in vanilla JavaScript. It guides the user through a periodized plan (1–16 week cycles, per-week RIR and rest, exercise blocks, supersets), logs every set with a rest timer, and charts estimated 1RM, tonnage and weekly volume per muscle group against MV/MEV/MAV/MRV landmarks. Data stays local first and syncs across devices through Firebase with edit-sequence conflict handling; plans can be shared by link and history synced to Google Sheets. Plan logic is a separate, unit-tested module.</sub>
