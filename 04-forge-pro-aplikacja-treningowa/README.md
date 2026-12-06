# Forge Pro: aplikacja treningowa na telefon

**Dziennik treningowy, który prowadzi przez plan tydzień po tygodniu, zapisuje każdą serię i sam pokazuje postępy na wykresach. Działa bez internetu, instaluje się na telefonie jak zwykła aplikacja i synchronizuje dane między urządzeniami.**

JavaScript · Firebase · Google Sheets API

🌐 **Aplikacja na żywo: https://forgeproapp.github.io/Aplikacja-treningowa-FORGE/**
💻 **Kod źródłowy: https://github.com/Forgeproapp/Aplikacja-treningowa-FORGE**

![Ekran treningu, edytor planu i wykres postępów](docs/screenshots/forge-hero.png)

> Projekt własny, poza serią VitaForge. Zbudowałem go na podstawie doświadczenia trenera personalnego:
> to narzędzie, którego sam potrzebowałem do prowadzenia siebie i podopiecznych.
> Historia treningów na zrzucie z wykresem jest przykładowa.

---

## Problem

Plan treningowy zwykle żyje w Excelu albo w notatkach, a ciężary z siłowni w głowie lub na kartce.
Przez to trudno trzymać się planu rozpisanego na tygodnie (który to tydzień, ile serii, jak ciężko), a postępy widać dopiero po miesiącach, o ile w ogóle.
Gotowe aplikacje albo nie obsługują planów rozpisanych na tygodnie, albo zamykają dane w swoim systemie.

## Co robi

| Część aplikacji | Co można w niej zrobić |
|---|---|
| **Trening** | widzieć plan na bieżący tydzień, przejść trening seria po serii, korzystać z minutnika przerw z dźwiękiem; ekran nie gaśnie w trakcie treningu, a po skończonym tygodniu aplikacja sama przechodzi do kolejnego |
| **Edytor planów** | tworzyć wiele planów na 1–16 tygodni, ustalać intensywność i przerwy na każdy tydzień, łączyć ćwiczenia w superserie, przeciągać ćwiczenia, korzystać z biblioteki ćwiczeń |
| **Statystyki** | śledzić liczbę serii na każdą partię mięśni względem zalecanych zakresów, szacowany ciężar maksymalny, łączny ciężar podniesiony na treningu, pomiary ciała i masę |
| **Historia** | wyszukiwać treningi po ćwiczeniu lub planie |
| **Wiki** | czytać krótkie wyjaśnienia pojęć treningowych używanych w aplikacji |
| **Dane** | korzystać z aplikacji bez internetu, synchronizować dane między urządzeniami (konto gościa lub Google), udostępniać plan linkiem, przesyłać historię do Arkuszy Google |

## Co wyróżnia to rozwiązanie

- **Działa bez internetu.** Każda zmiana zapisuje się najpierw w telefonie, a chmura jest dodatkiem. Na siłowni bez zasięgu aplikacja działa normalnie.
- **Bezpieczna synchronizacja.** Starsza wersja planu z telefonu nie nadpisze nowszej, zmienionej na komputerze.
- **Logika planów sprawdzona testami.** Część odpowiedzialna za plany działa niezależnie od wyglądu aplikacji i ma własne testy automatyczne.
- **Dopracowana na iPhone'a.** Instaluje się z przeglądarki, bez App Store, i działa płynnie w trybie pełnoekranowym.
- **Zero kosztów utrzymania.** Darmowy hosting na GitHub Pages i darmowy plan Firebase.

## Kierunek rozwoju

Wersja dla trenera i podopiecznych: osobne widoki trenera i klienta oraz automatyczne przyjmowanie nowych klientów
(ankieta → wyliczenie planu → folder i arkusz klienta → kod dostępu wysyłany mailem po akceptacji trenera → cotygodniowy raport z postępów).
To ten sam sposób myślenia co w pozostałych projektach portfolio: automat robi rutynę, a człowiek zatwierdza decyzje.

---

<details>
<summary><b>Dla osób technicznych</b></summary>

- JavaScript bez frameworka, PWA (Service Worker, manifest), Firebase Auth + Firestore, wykresy w SVG.
- Offline first: localStorage + cache Service Workera; synchronizacja z licznikiem edycji (`editSeq`) i uzgadnianiem stanu przy starcie.
- Moduł `forge-plan.js` (bloki tygodniowe, superserie, partie mięśniowe, gotowy plan 12-tygodniowy) z testami `node:test` (9 testów).
- Statystyki: objętość tygodniowa względem progów MV / MEV / MAV / MRV, szacowany 1RM wzorem Epleya, tonaż.
- Własne okna potwierdzeń zamiast `confirm()`, które w trybie standalone na iOS potrafi nie działać.

```bash
git clone https://github.com/Forgeproapp/Aplikacja-treningowa-FORGE
cd Aplikacja-treningowa-FORGE
python3 -m http.server 8000     # http://localhost:8000
node --test js/forge-plan.test.mjs
```

</details>

---

<sub>**English:** Forge Pro is an offline-first strength-training PWA written in vanilla JavaScript. It guides the user through a periodized plan (1–16 week cycles, per-week RIR and rest, exercise blocks, supersets), logs every set with a rest timer, and charts estimated 1RM, tonnage and weekly volume per muscle group against MV/MEV/MAV/MRV landmarks. Data is stored locally first and synced across devices through Firebase, with edit-sequence conflict handling; plans can be shared by link and history synced to Google Sheets. The plan logic is a separate, unit-tested module.</sub>
