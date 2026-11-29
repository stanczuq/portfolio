"""
Etap 2 pipeline'u: definicje KPI i reguły alertów – jedno źródło prawdy dla raportu i dashboardu.

Wszystkie kwoty netto w PLN. Zwrócone zamówienia pomniejszają przychód netto i marżę.
"""
import math
from dataclasses import dataclass, field

import pandas as pd

from config import ALERTS, CHANNEL_ORDER, DATA_PROCESSED


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = pd.read_csv(DATA_PROCESSED / "orders_clean.csv", parse_dates=["order_ts", "date"])
    mk = pd.read_csv(DATA_PROCESSED / "marketing_clean.csv", parse_dates=["date"])
    return orders, mk


def kpi_block(o: pd.DataFrame, mk: pd.DataFrame) -> dict:
    """KPI dla dowolnego wycinka danych (okres / kanał). Dashboard liczy te same wzory w JS (patrz tests/)."""
    kept = o[o.is_returned == 0]
    orders_n = o.order_id.nunique()
    revenue = kept.revenue.sum()
    margin = kept.gross_margin.sum()                 # CM1: po koszcie towaru i prowizjach
    logistics = o.fulfillment_cost.sum()             # wysyłka ponoszona także dla zamówień zwróconych
    spend = mk.spend_pln.sum()
    customers = o.customer_id.nunique()
    new_c = o[o.is_new_customer == 1].customer_id.nunique()
    contribution = margin - logistics - spend        # CM3: po logistyce i reklamie
    return {
        "revenue": revenue,
        "orders": orders_n,
        "aov": revenue / max(kept.order_id.nunique(), 1),
        "gross_margin": margin,
        "gross_margin_pct": 100 * margin / revenue if revenue else 0.0,
        "logistics": logistics,
        "ad_spend": spend,
        "mer": revenue / spend if spend else None,
        "contribution": contribution,
        "contribution_pct": 100 * contribution / revenue if revenue else 0.0,
        "return_rate_pct": 100 * o[o.is_returned == 1].order_id.nunique() / max(orders_n, 1),
        "units": int(kept.quantity.sum()),
        "customers": customers,
        "new_customers": new_c,
        "returning_share_pct": 100 * (customers - new_c) / max(customers, 1),
        "cac": spend / new_c if new_c else None,
    }


def pct_change(cur: float | None, prev: float | None) -> float | None:
    if cur is None or prev in (None, 0):
        return None
    return 100 * (cur - prev) / abs(prev)


@dataclass
class WeekSummary:
    week: str
    prev_week: str
    start: pd.Timestamp
    end: pd.Timestamp
    total: dict
    total_prev: dict
    by_channel: dict = field(default_factory=dict)
    by_channel_prev: dict = field(default_factory=dict)
    alerts: list = field(default_factory=list)
    top_products: pd.DataFrame | None = None
    category: pd.DataFrame | None = None
    daily: pd.DataFrame | None = None
    trend: pd.DataFrame | None = None


def weeks_available(orders: pd.DataFrame) -> list[str]:
    return sorted(orders.iso_week.unique())


def week_summary(orders: pd.DataFrame, mk: pd.DataFrame, week: str | None = None) -> WeekSummary:
    weeks = weeks_available(orders)
    week = week or weeks[-1]
    i = weeks.index(week)
    prev = weeks[i - 1]

    o_w, o_p = orders[orders.iso_week == week], orders[orders.iso_week == prev]
    m_w, m_p = mk[mk.iso_week == week], mk[mk.iso_week == prev]
    s = WeekSummary(week=week, prev_week=prev, start=o_w.date.min(), end=o_w.date.max(),
                    total=kpi_block(o_w, m_w), total_prev=kpi_block(o_p, m_p))
    for ch in CHANNEL_ORDER:
        s.by_channel[ch] = kpi_block(o_w[o_w.channel == ch], m_w[m_w.channel == ch])
        s.by_channel_prev[ch] = kpi_block(o_p[o_p.channel == ch], m_p[m_p.channel == ch])

    kept_w = o_w[o_w.is_returned == 0]
    kept_p = o_p[o_p.is_returned == 0]
    tp = kept_w.groupby(["sku", "product_name"]).agg(units=("quantity", "sum"), revenue=("revenue", "sum")).reset_index()
    tp_prev = kept_p.groupby("sku").revenue.sum().rename("revenue_prev")
    s.top_products = tp.merge(tp_prev, on="sku", how="left").sort_values("revenue", ascending=False).head(8)

    cat = kept_w.groupby("category").agg(revenue=("revenue", "sum"), margin=("gross_margin", "sum")).reset_index()
    cat["margin_pct"] = 100 * cat.margin / cat.revenue
    s.category = cat.sort_values("revenue", ascending=False)

    s.daily = kept_w.groupby([kept_w.date.dt.date, "channel"]).revenue.sum().unstack(fill_value=0).reindex(columns=CHANNEL_ORDER, fill_value=0)

    # trend 12 tygodni
    last12 = weeks[max(0, i - 11): i + 1]
    tr = orders[orders.iso_week.isin(last12) & (orders.is_returned == 0)]
    s.trend = tr.groupby(["iso_week", "channel"]).revenue.sum().unstack(fill_value=0).reindex(columns=CHANNEL_ORDER, fill_value=0)

    s.alerts = build_alerts(orders, mk, s, weeks[max(0, i - ALERTS["baseline_weeks"]): i])
    return s


def build_alerts(orders: pd.DataFrame, mk: pd.DataFrame, s: WeekSummary, baseline_weeks: list[str]) -> list[dict]:
    """Reguły biznesowe -> lista alertów {level, title, detail}. level: critical / warning / good.

    Punktem odniesienia jest średnia z `baseline_weeks` (domyślnie 4 poprzednie tygodnie), a nie jeden tydzień.
    """
    a = []
    nb = max(len(baseline_weeks), 1)
    kept = orders[orders.is_returned == 0]
    base = kept[kept.iso_week.isin(baseline_weeks)]
    base_rev = base.groupby("channel").revenue.sum() / nb

    # 1. brak towaru: produkt sprzedawał się w kanale w każdym tygodniu baseline, a teraz 0 szt.,
    #    i przy jego średniej liczbie zamówień szansa na przypadkowe 0 (rozkład Poissona) jest < progu.
    per_week = base.groupby(["channel", "sku", "product_name", "iso_week"]).agg(
        lines=("order_id", "nunique"), units=("quantity", "sum"), revenue=("revenue", "sum"))
    stats = per_week.groupby(level=[0, 1, 2]).agg(weeks=("lines", "count"), lines=("lines", "sum"),
                                                  units=("units", "sum"), revenue=("revenue", "sum"))
    cur = orders[orders.iso_week == s.week].groupby(["channel", "sku"]).quantity.sum()
    stockouts, lost_rev = [], {}
    for (ch, sku, name), row in stats.iterrows():
        p_zero = math.exp(-row["lines"] / nb)
        if row["weeks"] == len(baseline_weeks) and p_zero < ALERTS["stockout_max_prob"] and cur.get((ch, sku), 0) == 0:
            lost = row["revenue"] / nb
            lost_rev[ch] = lost_rev.get(ch, 0.0) + lost
            stockouts.append({"level": "critical", "title": f"Możliwy brak towaru: {name} ({ch})", "sku": sku, "channel": ch,
                              "detail": f"Średnio {row['units'] / nb:.0f} szt./tydz. ({fmt_pln(lost)}) w ostatnich {nb} tygodniach, "
                                        f"w tym tygodniu 0 szt. Przy takiej sprzedaży tydzień bez zamówień zdarza się przypadkiem "
                                        f"rzadziej niż raz na 1000 tygodni. Sprawdź stan magazynowy i aktywność oferty."})

    # 2. przychód kanału vs średnia z baseline (dwa poziomy: obserwacja / działanie)
    growth = {}
    for ch in CHANNEL_ORDER:
        cur_rev, ref = s.by_channel[ch]["revenue"], base_rev.get(ch, 0.0)
        chg = pct_change(cur_rev, ref)
        growth[ch] = (chg, cur_rev - ref)
        drop = ref - cur_rev
        if chg is not None and chg <= ALERTS["channel_revenue_drop_pct"] and drop >= ALERTS["channel_revenue_drop_min_pln"]:
            level = "critical" if chg <= ALERTS["channel_revenue_drop_critical_pct"] else "warning"
            detail = f"{fmt_pln(cur_rev)} wobec średnio {fmt_pln(ref)} tygodniowo (różnica {fmt_pln(drop)})."
            if ch in lost_rev:
                share = min(100.0, 100 * lost_rev[ch] / drop)
                detail += (f" Brakujący towar odpowiadał średnio za {fmt_pln(lost_rev[ch])} tygodniowo, "
                           f"czyli ok. {share:.0f}% spadku – resztę trzeba wyjaśnić osobno.")
            a.append({"level": level, "title": f"Spadek przychodu: {ch} {chg:+.0f}% vs średnia {nb} tyg.", "detail": detail})
    a += stockouts

    # 3. MER kanału z ostatnich 4 tygodni (z bieżącym) – pojedynczy tydzień jest zbyt zmienny
    last4 = baseline_weeks[-3:] + [s.week]
    rev4 = kept[kept.iso_week.isin(last4)].groupby("channel").revenue.sum()
    sp4 = mk[mk.iso_week.isin(last4)].groupby("channel").spend_pln.sum()
    for ch in CHANNEL_ORDER:
        if sp4.get(ch, 0) > 0:
            mer4 = rev4.get(ch, 0) / sp4[ch]
            if mer4 < ALERTS["mer_min"]:
                a.append({"level": "warning", "title": f"Niski MER: {ch} {mer4:.1f}× (4 tyg.)",
                          "detail": f"Wydatki {fmt_pln(sp4[ch])} przy przychodzie {fmt_pln(rev4.get(ch, 0))} "
                                    f"w ostatnich 4 tygodniach. Próg: {ALERTS['mer_min']:.1f}×."})

    # 4. zwroty
    if s.total["return_rate_pct"] > ALERTS["return_rate_max_pct"]:
        a.append({"level": "warning", "title": f"Wysoki odsetek zwrotów: {s.total['return_rate_pct']:.1f}%",
                  "detail": f"Próg: {ALERTS['return_rate_max_pct']:.0f}% zamówień."})

    # 5. sygnał pozytywny: wyraźny wzrost kanału
    best = max(CHANNEL_ORDER, key=lambda c: growth[c][0] if growth[c][0] is not None else -999)
    chg, diff = growth[best]
    if chg is not None and chg >= ALERTS["channel_growth_pct"] and diff >= ALERTS["channel_growth_min_pln"]:
        a.append({"level": "good", "title": f"Wzrost kanału: {best} {chg:+.0f}% vs średnia {nb} tyg.",
                  "detail": f"Przychód {fmt_pln(s.by_channel[best]['revenue'])} (+{fmt_pln(diff)})."})

    order = {"critical": 0, "warning": 1, "good": 2}
    return sorted(a, key=lambda x: order[x["level"]])


def fmt_pln(v: float | None, decimals: int = 0) -> str:
    if v is None:
        return "–"
    s = f"{v:,.{decimals}f}".replace(",", " ").replace(".", ",")
    return f"{s} zł"


def fmt_pct(v: float | None, signed: bool = True) -> str:
    if v is None:
        return "–"
    return (f"{v:+.1f}%" if signed else f"{v:.1f}%").replace(".", ",")


if __name__ == "__main__":
    o, m = load()
    s = week_summary(o, m)
    print(s.week, s.start.date(), s.end.date())
    for k, v in s.total.items():
        print(f"  {k}: {v}  (poprz. {s.total_prev[k]})")
    for al in s.alerts:
        print(al)
