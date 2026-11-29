"""Wspólna konfiguracja projektu: ścieżki, kanały sprzedaży, prowizje, progi alertów."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DASHBOARD_DIR = ROOT / "dashboard"
REPORTS_DIR = ROOT / "reports"

STORE_NAME = "VitaForge"  # fikcyjny sklep demonstracyjny
CURRENCY = "PLN"

# Kanały sprzedaży: prefiks numeru zamówienia -> nazwa kanału
CHANNELS = {
    "WWW": "Sklep WWW",
    "ALG": "Allegro",
    "AMZ": "Amazon.pl",
}
CHANNEL_ORDER = ["Sklep WWW", "Allegro", "Amazon.pl"]

# Koszt sprzedaży w kanale (prowizja marketplace / bramka płatności), % przychodu netto
CHANNEL_FEE = {
    "Sklep WWW": 0.015,
    "Allegro": 0.11,
    "Amazon.pl": 0.15,
}

# Koszt obsługi zamówienia (pakowanie + wysyłka do klienta), zł netto na zamówienie – ZAŁOŻENIA do podmiany na dane firmy.
# Sklep WWW: kurier/paczkomat przy darmowej dostawie; Allegro: wysyłka częściowo dofinansowana w Allegro Smart;
# Amazon.pl: opłata za realizację FBA. Koszt ponoszony także przy zamówieniach później zwróconych.
FULFILLMENT_COST = {
    "Sklep WWW": 13.0,
    "Allegro": 11.0,
    "Amazon.pl": 16.0,
}

# Platforma reklamowa -> kanał, do którego przypisujemy koszt (do ROAS)
AD_PLATFORM_CHANNEL = {
    "Meta Ads": "Sklep WWW",
    "Google Ads": "Sklep WWW",
    "Allegro Ads": "Allegro",
    "Amazon Ads": "Amazon.pl",
}

# Reguły alertów w raporcie tygodniowym.
# Bieżący tydzień porównujemy ze ŚREDNIĄ z kilku poprzednich tygodni, a nie z jednym tygodniem:
# przy ~100 zamówieniach tygodniowo w kanale naturalna zmienność t/t to ±15–20%, więc porównanie
# z pojedynczym tygodniem dawało fałszywe alarmy (sprawdzone testem wstecznym, tests/test_alerts.py).
ALERTS = {
    "baseline_weeks": 4,                  # liczba poprzednich tygodni w punkcie odniesienia
    "channel_revenue_drop_pct": -20.0,    # spadek przychodu kanału vs średnia z baseline → "do obserwacji" ...
    "channel_revenue_drop_critical_pct": -30.0,  # ... a od tego progu → "wymaga działania"
    "channel_revenue_drop_min_pln": 2000, # ... i jednocześnie co najmniej o tyle zł
    "channel_growth_pct": 20.0,           # wzrost kanału vs średnia z baseline (sygnał pozytywny) ...
    "channel_growth_min_pln": 2000,       # ... i co najmniej o tyle zł
    "return_rate_max_pct": 5.0,           # udział zwróconych zamówień w tygodniu
    "mer_min": 3.0,                       # minimalny MER kanału liczony z ostatnich 4 tygodni (wygładzony)
    "stockout_max_prob": 0.001,           # brak towaru: szansa, że 0 sprzedaży to przypadek, < 0,1%
}
