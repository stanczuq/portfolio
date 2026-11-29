"""Test wsteczny reguł alertów na całej historii danych demo.

Dane demo mają jeden zaplanowany incydent: brak kreatyny 500 g na Allegro w 2026-W47.
Reguły muszą go wykryć, a w pozostałych tygodniach nie zasypywać właściciela alertami krytycznymi.
(Poprzednia wersja – porównanie z jednym tygodniem – dawała 16 fałszywych alertów krytycznych na 47 tygodni.)
"""
import pytest

from kpis import load, week_summary, weeks_available


@pytest.fixture(scope="module")
def history():
    o, m = load()
    weeks = weeks_available(o)[5:]  # pierwsze tygodnie nie mają pełnego punktu odniesienia
    return {w: week_summary(o, m, w).alerts for w in weeks}


def test_planted_stockout_is_detected(history):
    titles = [a["title"] for a in history["2026-W47"] if a["level"] == "critical"]
    assert any("Kreatyna monohydrat 500 g (Allegro)" in t for t in titles)


def test_no_false_stockouts(history):
    false = [(w, a["title"]) for w, al in history.items() for a in al
             if a["title"].startswith("Możliwy brak towaru") and w != "2026-W47"]
    assert false == []


def test_critical_alerts_are_rare(history):
    critical = [(w, a["title"]) for w, al in history.items() for a in al if a["level"] == "critical"]
    # najwyżej ~1 alert krytyczny na kwartał, poza zaplanowanym incydentem
    assert len([c for c in critical if c[0] != "2026-W47"]) <= 4, critical


def test_drop_alert_explains_stockout_share(history):
    drop = [a for a in history["2026-W47"] if a["title"].startswith("Spadek przychodu: Allegro")]
    assert drop and "Brakujący towar" in drop[0]["detail"]


def test_stockout_alert_carries_sku_for_make(history):
    so = [a for a in history["2026-W47"] if a["title"].startswith("Możliwy brak towaru")]
    assert so[0]["sku"] == "KRE-500" and so[0]["channel"] == "Allegro"
