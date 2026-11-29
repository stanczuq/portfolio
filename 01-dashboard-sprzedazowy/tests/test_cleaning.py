"""Czy dane po czyszczeniu spełniają podstawowe reguły (uruchom po run_all.py)."""
import pandas as pd
import pytest

from config import CHANNELS, DATA_PROCESSED


@pytest.fixture(scope="module")
def orders():
    return pd.read_csv(DATA_PROCESSED / "orders_clean.csv")


def test_no_duplicates_or_test_orders(orders):
    assert not orders.duplicated(["order_id", "sku"]).any()
    assert not orders.order_id.str.contains("TEST").any()
    assert set(orders.status) <= {"completed", "returned"}


def test_channels_are_canonical(orders):
    assert set(orders.channel) <= set(CHANNELS.values())


def test_financial_identities(orders):
    expected = (orders.quantity * orders.unit_price * (1 - orders.discount_pct / 100)).round(2)
    assert (orders.revenue - expected).abs().max() < 0.011
    cm1 = orders.revenue - orders.cogs - orders.channel_fee
    assert (orders.gross_margin - cm1).abs().max() < 0.011
    assert (orders.fulfillment_cost > 0).all()


def test_one_order_one_channel_one_customer(orders):
    g = orders.groupby("order_id")
    assert (g.channel.nunique() == 1).all() and (g.customer_id.nunique() == 1).all()
