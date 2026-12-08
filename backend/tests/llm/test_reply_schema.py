"""LlmReply parsing: lenient on values, strict on structure (LLM-05)."""

import copy

import pytest
from pydantic import ValidationError

from app.llm.schema import LlmReply


def test_bare_message_has_empty_action_lists():
    reply = LlmReply.model_validate({"message": "x"})
    assert reply.trades == [] and reply.watchlist_changes == []


def test_extra_keys_ignored_and_enums_lowercased():
    reply = LlmReply.model_validate(
        {
            "message": "x",
            "mood": "calm",
            "trades": [{"ticker": "AAPL", "side": "Buy", "quantity": 1, "price": 5}],
            "watchlist_changes": [{"ticker": "PYPL", "action": "ADD"}],
        }
    )
    assert reply.trades[0].side == "buy"
    assert reply.watchlist_changes[0].action == "add"


def test_null_lists_become_empty():
    reply = LlmReply.model_validate({"message": "x", "trades": None, "watchlist_changes": None})
    assert reply.trades == [] and reply.watchlist_changes == []


@pytest.mark.parametrize("quantity, expected", [(0, 0.0), (-3, -3.0), ("2", 2.0)])
def test_loose_quantities_parse(quantity, expected):
    """Value rules belong to execute_trade, so one bad quantity never rejects the reply."""
    trade = {"ticker": "AAPL", "side": "buy", "quantity": quantity}
    reply = LlmReply.model_validate({"message": "x", "trades": [trade]})
    assert reply.trades[0].quantity == expected


MALFORMED = {
    "string": '"just text"',
    "array": "[]",
    "empty-object": "{}",
    "message-number": '{"message": 5}',
    "trades-object": '{"message": "x", "trades": {}}',
    "trade-without-side": '{"message": "x", "trades": [{"ticker": "A", "quantity": 1}]}',
    "side-hold": '{"message": "x", "trades": [{"ticker": "A", "side": "hold", "quantity": 1}]}',
    "quantity-abc": '{"message": "x", "trades": [{"ticker": "A", "side": "buy", "quantity": "abc"}]}',
}


@pytest.mark.parametrize("raw", MALFORMED.values(), ids=MALFORMED.keys())
def test_malformed_shapes_are_rejected(raw):
    with pytest.raises(ValidationError):
        LlmReply.model_validate_json(raw)


def test_non_ascii_message_round_trips():
    text = "caf\u00e9 \U0001f680"
    assert LlmReply.model_validate({"message": text}).message == text


def test_validating_twice_is_idempotent():
    payload = {"message": "x", "trades": [{"ticker": "A", "side": "Buy", "quantity": 1}]}
    before = copy.deepcopy(payload)
    assert LlmReply.model_validate(payload) == LlmReply.model_validate(payload)
    assert payload == before


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_quantity_is_rejected(value):
    text = '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":' + value + "}]}"
    with pytest.raises(ValidationError):
        LlmReply.model_validate_json(text)
