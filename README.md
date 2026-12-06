# Portfolio · Patryk Stańczuk

**Automatyzacja procesów i AI w e-commerce.** Pięć projektów dla jednego, fikcyjnego sklepu z suplementami **VitaForge**, zbudowanych w Make, n8n i Pythonie.

🌐 **Strona portfolio z wersjami demo: https://stanczuq.github.io/portfolio/**

| # | Projekt | Na jakie pytanie odpowiada | Narzędzia | Demo |
|---|---|---|---|---|
| 01 | [Cotygodniowy raport sprzedaży z dashboardem](01-dashboard-sprzedazowy) | Co się dzieje w sprzedaży w trzech kanałach i co z tym zrobić? | Python, Make, GitHub Actions | [dashboard](https://stanczuq.github.io/portfolio/01-dashboard-sprzedazowy/dashboard/) |
| 02 | [Automatyczna obsługa zamówień w Make](02-automatyzacja-zamowien-make) | Jak obsłużyć zamówienie od złożenia do wysyłki paczki bez ręcznej pracy? | Make, Shopify, InPost, Fakturownia, Google Sheets, Gmail, Slack | [opis](02-automatyzacja-zamowien-make) |
| 03 | [Asystent AI do obsługi klienta](03-asystent-ai-obslugi-klienta) | Jak odpowiadać klientom od razu, ale bez ryzyka? | Python, Make, Claude API (opcjonalnie) | [czat](https://stanczuq.github.io/portfolio/03-asystent-ai-obslugi-klienta/web/) |
| 05 | [Obsługa zwrotów i reklamacji z AI w n8n](05-zwroty-reklamacje-n8n) | Jak odpowiedzieć na każde zgłoszenie zwrotu w kilka sekund, zgodnie z regulaminem? | n8n, Gemini API, Google Sheets, Gmail, Slack | [opis](05-zwroty-reklamacje-n8n) |
| 06 | [Odzyskiwanie porzuconych koszyków z AI w n8n](06-porzucone-koszyki-n8n) | Jak odzyskać porzucone koszyki bez rozdawania rabatów wszystkim i bez ryzykownych obietnic AI? | n8n, Gemini API, Google Sheets, Gmail, Slack | [opis](06-porzucone-koszyki-n8n) |

Projekty są ze sobą powiązane i korzystają z tych samych danych. Przykład: wyprzedana kreatyna `KRE-500` w projekcie 1 wywołuje ostrzeżenie o braku towaru na Allegro, w projekcie 2 kieruje zamówienie na ścieżkę „brak towaru” (a Make potwierdza ostrzeżenie z raportu stanem magazynu), w projekcie 3 asystent mówi klientowi, kiedy produkt wróci, a w projekcie 6 koszyk z samą kreatyną nie dostaje maila.

**Projekt dodatkowy:**

| # | Projekt | Na jakie pytanie odpowiada | Narzędzia | Demo |
|---|---|---|---|---|
| 04 | [Forge Pro: aplikacja treningowa na telefon](04-forge-pro-aplikacja-treningowa) | Jak prowadzić plan treningowy i widzieć postępy bez Excela? | JavaScript, Firebase, Google Sheets API | [aplikacja](https://forgeproapp.github.io/Aplikacja-treningowa-FORGE/) |

## Uruchomienie lokalne

**Windows:** kliknij dwa razy `START.bat` i wybierz numer z menu. Przy pierwszym uruchomieniu skrypt sam przygotuje środowisko Pythona i zainstaluje potrzebne biblioteki.

**macOS / Linux:**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
(cd 01-dashboard-sprzedazowy && python run_all.py --skip-generate)          # projekt 1
(cd 02-automatyzacja-zamowien-make && python simulator/send_orders.py)      # projekt 2 (podgląd, bez wysyłki)
(cd 03-asystent-ai-obslugi-klienta && uvicorn api.server:app --port 8000)   # projekt 3: http://localhost:8000
```

Wymagany Python 3.10+. Szczegóły w opisie każdego projektu. Projekty 05 i 06 działają w n8n; instrukcja importu jest w ich opisach.

---

**Patryk Stańczuk** · [stanczuq@gmail.com](mailto:stanczuq@gmail.com) · [LinkedIn](https://www.linkedin.com/in/patryk-stanczuk) · Make Foundation L1–L3 · studia: sztuczna inteligencja w biznesie

<sub>English: five portfolio projects for a fictional e-commerce store: a weekly sales report with a dashboard, end-to-end order automation in Make, an AI customer-service assistant with guardrails and evaluation, an n8n returns-and-complaints workflow with Gemini, and an n8n abandoned-cart recovery campaign with AI-written emails checked before sending. Each project's README ends with an English summary.</sub>
