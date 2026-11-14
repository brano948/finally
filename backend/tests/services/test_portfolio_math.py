"""Tests for pure trade and P&L math (no database)."""

import pytest

from app.services.errors import ApiError
from app.services.portfolio import plan_trade, position_pnl


def test_first_buy_sets_avg_cost():
    plan = plan_trade("buy", 10, price=100.0, cash=10_000.0, held_qty=0, avg_cost=0)
    assert plan.cash == pytest.approx(9_000.0)
    assert plan.quantity == 10
    assert plan.avg_cost == pytest.approx(100.0)


def test_buy_weighted_average_cost():
    plan = plan_trade("buy", 10, price=200.0, cash=5_000.0, held_qty=10, avg_cost=100.0)
    assert plan.quantity == 20
    assert plan.avg_cost == pytest.approx(150.0)


def test_buy_insufficient_cash():
    with pytest.raises(ApiError) as exc:
        plan_trade("buy", 10, price=100.0, cash=999.0, held_qty=0, avg_cost=0)
    assert exc.value.code == "insufficient_cash"
    assert exc.value.status == 400


def test_partial_sell_keeps_avg_cost():
    plan = plan_trade("sell", 4, price=150.0, cash=1_000.0, held_qty=10, avg_cost=100.0)
    assert plan.cash == pytest.approx(1_600.0)
    assert plan.quantity == 6
    assert plan.avg_cost == pytest.approx(100.0)


def test_full_sell_clears_position():
    plan = plan_trade("sell", 10, price=90.0, cash=0.0, held_qty=10, avg_cost=100.0)
    assert plan.quantity == 0
    assert plan.avg_cost == 0
    assert plan.cash == pytest.approx(900.0)


def test_sell_more_than_owned():
    with pytest.raises(ApiError) as exc:
        plan_trade("sell", 11, price=90.0, cash=0.0, held_qty=10, avg_cost=100.0)
    assert exc.value.code == "insufficient_shares"


def test_sell_with_no_position_is_insufficient_shares():
    with pytest.raises(ApiError) as exc:
        plan_trade("sell", 1, price=90.0, cash=0.0, held_qty=0, avg_cost=0)
    assert exc.value.code == "insufficient_shares"


def test_fractional_quantities():
    plan = plan_trade("buy", 0.5, price=100.0, cash=100.0, held_qty=0, avg_cost=0)
    assert plan.cash == pytest.approx(50.0)
    assert plan.quantity == 0.5


def test_position_pnl_gain():
    unrealized, pct = position_pnl(quantity=10, avg_cost=100.0, price=120.0)
    assert unrealized == pytest.approx(200.0)
    assert pct == pytest.approx(20.0)


def test_position_pnl_loss():
    unrealized, pct = position_pnl(quantity=4, avg_cost=50.0, price=40.0)
    assert unrealized == pytest.approx(-40.0)
    assert pct == pytest.approx(-20.0)
