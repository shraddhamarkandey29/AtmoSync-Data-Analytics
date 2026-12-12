"""Tests for attributed price-spread and route-cost calculations."""

from datetime import datetime, timedelta, timezone

import pytest

from pipeline.arbitrage import (
    ArbitrageInputError,
    evaluate_arbitrage_opportunities,
    synthetic_demo_market_inputs,
)


NOW = datetime(2026, 12, 12, 10, tzinfo=timezone.utc)


def quote(market, price, *, observed_at=NOW, product="DEMO-PRODUCT"):
    return {
        "product": product,
        "market": market,
        "currency": "DEMO-CREDITS",
        "unit": "DEMO-UNIT",
        "price_per_unit": price,
        "observed_at": observed_at.isoformat(),
        "source": "synthetic test fixture",
        "is_synthetic": True,
    }


def route(origin, destination, cost, *, currency="DEMO-CREDITS"):
    return {
        "origin": origin,
        "destination": destination,
        "currency": currency,
        "transport_cost_per_unit": cost,
        "source": "synthetic route fixture",
        "is_synthetic": True,
    }


def test_opportunity_includes_transport_cost_and_return():
    opportunities = evaluate_arbitrage_opportunities(
        [quote("A", 2.5), quote("B", 2.85)],
        [route("A", "B", 0.2)],
        now=NOW,
    )

    assert len(opportunities) == 1
    result = opportunities[0]
    assert result["gross_spread_per_unit"] == pytest.approx(0.35)
    assert result["estimated_net_margin_per_unit"] == pytest.approx(0.15)
    assert result["estimated_return_pct"] == pytest.approx(6.0)
    assert result["rank"] == 1
    assert result["data_classification"] == "SYNTHETIC DEMONSTRATION"


def test_opportunities_are_ranked_by_net_margin():
    quotes, routes = synthetic_demo_market_inputs(NOW)
    opportunities = evaluate_arbitrage_opportunities(
        quotes,
        routes,
        now=NOW,
    )

    assert [row["product"] for row in opportunities] == [
        "DEMO-PRODUCT-B",
        "DEMO-PRODUCT-A",
    ]
    assert [row["rank"] for row in opportunities] == [1, 2]


def test_configured_thresholds_and_stale_quotes_filter_opportunities():
    quotes = [
        quote("A", 2.5),
        quote("B", 2.85),
        quote("C", 4.0, observed_at=NOW - timedelta(hours=25)),
    ]
    routes = [route("A", "B", 0.2), route("A", "C", 0.1)]

    assert evaluate_arbitrage_opportunities(
        quotes,
        routes,
        minimum_net_margin=0.16,
        now=NOW,
    ) == []
    assert evaluate_arbitrage_opportunities(
        quotes,
        routes,
        maximum_quote_age_hours=24,
        now=NOW,
    )[0]["destination"] == "B"


def test_ambiguous_route_inputs_are_rejected():
    quotes = [quote("A", 1.0), quote("B", 2.0)]
    routes = [route("A", "B", 0.0), route("A", "B", 0.1)]
    with pytest.raises(ArbitrageInputError):
        evaluate_arbitrage_opportunities(quotes, routes, now=NOW)


def test_missing_quote_source_is_rejected():
    buy = quote("A", 1.0)
    sell = quote("B", 2.0)
    del buy["source"]

    with pytest.raises(ArbitrageInputError, match="source"):
        evaluate_arbitrage_opportunities(
            [buy, sell], [route("A", "B", 0.25)], now=NOW
        )


@pytest.mark.parametrize(
    "field,value",
    [("currency", "OTHER-CREDITS"), ("unit", "OTHER-UNIT")],
)
def test_incompatible_quote_units_or_currencies_do_not_create_opportunities(
    field, value
):
    buy = quote("A", 1.0)
    sell = quote("B", 2.0)
    sell[field] = value

    assert evaluate_arbitrage_opportunities(
        [buy, sell], [route("A", "B", 0.25)], now=NOW
    ) == []


def test_non_synthetic_inputs_are_never_claimed_to_be_verified():
    buy = quote("A", 1.0)
    sell = quote("B", 2.0)
    buy["is_synthetic"] = False
    sell["is_synthetic"] = False
    delivery = route("A", "B", 0.25)
    delivery["is_synthetic"] = False

    result = evaluate_arbitrage_opportunities(
        [buy, sell], [delivery], now=NOW
    )[0]

    assert result["data_classification"] == (
        "EXTERNAL INPUT — SOURCE NOT VERIFIED"
    )


def test_future_or_invalid_threshold_values_are_rejected():
    with pytest.raises(ArbitrageInputError, match="future"):
        evaluate_arbitrage_opportunities(
            [quote("A", 1.0, observed_at=NOW + timedelta(minutes=1))],
            [],
            now=NOW,
        )
    with pytest.raises(ArbitrageInputError, match="positive"):
        evaluate_arbitrage_opportunities(
            [], [], maximum_quote_age_hours=0, now=NOW
        )
    with pytest.raises(ArbitrageInputError, match="finite"):
        evaluate_arbitrage_opportunities(
            [], [], minimum_net_margin=10**1000, now=NOW
        )
