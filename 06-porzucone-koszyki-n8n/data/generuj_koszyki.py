"""Generuje data/koszyki.csv z 12 fikcyjnymi koszykami VitaForge.

Czasy są liczone względem chwili uruchomienia (strefa Europe/Warsaw), więc po imporcie
do Google Sheets każdy koszyk od razu trafia w swój scenariusz testowy.
Uruchom tuż przed testem:  python data/generuj_koszyki.py
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

NOW = datetime.now(ZoneInfo("Europe/Warsaw")).replace(second=0, microsecond=0)
FMT = "%Y-%m-%d %H:%M"


def ago(hours):
    return (NOW - timedelta(hours=hours)).strftime(FMT) if hours is not None else ""


# id, imię, e-mail, [(nazwa, sku, cena, szt.)], zgoda, status, etap,
# godzin od utworzenia, godzin od ostatniego maila, kod, oczekiwana akcja (do testów)
KOSZYKI = [
    ("KOS-2001", "Anna", "anna@example.com", [("Białko Whey 900 g", "WHY-900", 119, 1), ("Shaker 700 ml", "SHK-700", 25, 1)], "tak", "porzucony", 0, 2, None, "", "mail_1"),
    ("KOS-2002", "Marek", "marek@example.com", [("Izolat białka 700 g", "ISO-700", 149, 1)], "tak", "porzucony", 0, 0.5, None, "", "pomin"),
    ("KOS-2003", "Katarzyna", "kasia@example.com", [("Białko Whey 2 kg", "WHY-2K", 219, 1), ("Omega-3 120 kaps.", "OMG-120", 59, 1)], "tak", "porzucony", 1, 27, 26, "", "mail_2:rabat_10"),
    ("KOS-2004", "Piotr", "piotr@example.com", [("Pas treningowy", "BELT", 89, 1), ("Rękawiczki treningowe", "GLOV", 59, 1)], "tak", "porzucony", 1, 31, 30, "", "mail_2:darmowa_dostawa"),
    ("KOS-2005", "Tomasz", "tomasz@example.com", [("Białko Whey 2 kg", "WHY-2K", 219, 2), ("Przedtreningówka 300 g", "PRE-300", 99, 1), ("Cytrulina 300 g", "CIT-300", 79, 1)], "tak", "porzucony", 1, 30, 29, "", "mail_2:rabat_10:vip"),
    ("KOS-2006", "Ewa", "ewa@example.com", [("Kreatyna monohydrat 500 g", "KRE-500", 79, 1)], "tak", "porzucony", 0, 3, None, "", "zamknij:brak_towaru"),
    ("KOS-2007", "Łukasz", "lukasz@example.com", [("Kreatyna monohydrat 500 g", "KRE-500", 79, 1), ("Witamina D3 + K2", "VIT-D3K2", 39, 1)], "tak", "porzucony", 0, 5, None, "", "mail_1:niedostepne"),
    ("KOS-2008", "Aleksandra", "ola@example.com", [("Ashwagandha KSM-66", "ASHW", 55, 1)], "nie", "porzucony", 0, 4, None, "", "pomin"),
    ("KOS-2009", "Michał", "michal@example.com", [("Kazeina 700 g", "KAZ-700", 129, 1)], "tak", "porzucony", 2, 110, 80, "DOSTAWA-2009", "zamknij:wygasly"),
    ("KOS-2010", "Zofia", "zofia@example.com", [("Multiwitamina Active", "MULTI", 49, 1)], "tak", "odzyskany", 1, 40, 38, "", "pomin"),
    ("KOS-2011", "Jan", "jan@example.com", [("Taśmy oporowe (zestaw)", "BAND", 69, 1)], "tak", "porzucony", 1, 12, 10, "", "pomin"),
    ("KOS-2012", "Natalia", "natalia@example.com", [("Białko roślinne 750 g", "VEG-750", 109, 1), ("Bidon 1 l", "BOT-1L", 35, 1)], "tak", "porzucony", 1, 7, 6, "", "pomin"),
]

KOLUMNY = ["id_koszyka", "utworzono", "imie", "email", "produkty", "sku", "wartosc_pln",
           "zgoda_marketingowa", "status", "etap", "ostatni_mail", "kod_rabatowy", "nr_zamowienia"]


def main():
    out = Path(__file__).with_name("koszyki.csv")
    oczekiwane = Path(__file__).parent.parent / "tests" / "oczekiwane.csv"
    with out.open("w", newline="", encoding="utf-8") as f, oczekiwane.open("w", newline="", encoding="utf-8") as g:
        w, e = csv.writer(f), csv.writer(g)
        w.writerow(KOLUMNY)
        e.writerow(["id_koszyka", "oczekiwana_akcja"])
        for (kid, imie, email, pozycje, zgoda, status, etap, h_utw, h_mail, kod, ocz) in KOSZYKI:
            produkty = "; ".join(f"{n} x{q}" if q > 1 else n for n, _, _, q in pozycje)
            sku = "; ".join(s for _, s, _, _ in pozycje)
            wartosc = sum(c * q for _, _, c, q in pozycje)
            w.writerow([kid, ago(h_utw), imie, email, produkty, sku, f"{wartosc:.2f}",
                        zgoda, status, etap, ago(h_mail), kod, ""])
            e.writerow([kid, ocz])
    print(f"Zapisano {out} ({len(KOSZYKI)} koszyków, czas odniesienia {NOW.strftime(FMT)})")


if __name__ == "__main__":
    main()
