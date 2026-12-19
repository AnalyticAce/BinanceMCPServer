"""Tests for wallet_get_convert_trade_history (GET /sapi/v1/convert/tradeFlow)."""

import asyncio
from unittest.mock import Mock

import pytest
from binance.exceptions import BinanceAPIException
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from binance_mcp_server.core import client as core_client
from binance_mcp_server.server import mcp
from binance_mcp_server.toolsets.wallet.convert import get_convert_trade_history

START, END = 1623824139000, 1626416139000  # 30 days apart, as in Binance's sample

# Sample response from Binance's "Get Convert Trade History" documentation.
TRADE_FLOW = {
    "list": [
        {
            "quoteId": "f3b91c525b2644c7bc1e1cd31b6e1aa6",
            "orderId": 940708407462087195,
            "orderStatus": "SUCCESS",
            "fromAsset": "USDT",
            "fromAmount": "20",
            "toAsset": "BNB",
            "toAmount": "0.06154036",
            "ratio": "0.00307702",
            "inverseRatio": "324.99",
            "createTime": 1624248872184,
        }
    ],
    "startTime": START,
    "endTime": END,
    "limit": 100,
    "moreData": False,
}
TOOL = "wallet_get_convert_trade_history"


@pytest.fixture
def binance(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(core_client, "_client", mock)
    return mock


def call(args):
    async def go():
        async with Client(mcp) as client:
            return await client.call_tool(TOOL, args)
    return asyncio.run(go())


def error_text(result):
    assert result.is_error is True
    assert result.structured_content is None
    return result.content[0].text


def api_error(code, msg):
    text = f'{{"code": {code}, "msg": "{msg}"}}'
    return BinanceAPIException(Mock(text=text), 400, text)


def test_returns_trade_history(binance):
    binance.get_convert_trade_history.return_value = TRADE_FLOW
    history = get_convert_trade_history(START, END)
    assert history.moreData is False
    assert history.limit == 100
    trade = history.list[0]
    assert trade.orderId == 940708407462087195
    assert trade.fromAsset == "USDT" and trade.toAsset == "BNB"
    assert trade.toAmount == "0.06154036"
    assert trade.createTime == 1624248872184
    binance.get_convert_trade_history.assert_called_once_with(startTime=START, endTime=END)


def test_structured_output_over_mcp(binance):
    binance.get_convert_trade_history.return_value = TRADE_FLOW
    result = call({"start_time": START, "end_time": END})
    assert result.is_error is False
    assert result.structured_content["list"][0]["quoteId"] == "f3b91c525b2644c7bc1e1cd31b6e1aa6"


def test_maps_parameters_to_binance_names(binance):
    binance.get_convert_trade_history.return_value = TRADE_FLOW
    call({"start_time": START, "end_time": END, "limit": 20})
    binance.get_convert_trade_history.assert_called_once_with(startTime=START, endTime=END, limit=20)


@pytest.mark.parametrize("args", [
    {"start_time": START},                                   # end_time is required
    {"end_time": END},                                       # start_time is required
    {"start_time": -1, "end_time": END},
    {"start_time": "yesterday", "end_time": END},
    {"start_time": START, "end_time": END, "limit": 0},
    {"start_time": START, "end_time": END, "limit": 101},
    {"start_time": START, "end_time": END, "symbol": "BNBUSDT"},
])
def test_schema_rejects_bad_arguments(binance, args):
    assert call(args).is_error is True
    binance.get_convert_trade_history.assert_not_called()


def test_limit_bounds_are_published_in_schema():
    async def go():
        async with Client(mcp) as client:
            return {t.name: t for t in (await client.list_tools()).tools}[TOOL]
    schema = asyncio.run(go()).input_schema
    assert set(schema["required"]) == {"start_time", "end_time"}
    limit = next(s for s in schema["properties"]["limit"]["anyOf"] if s.get("type") == "integer")
    assert (limit["minimum"], limit["maximum"]) == (1, 100)


def test_rejects_end_before_start(binance):
    text = error_text(call({"start_time": END, "end_time": START}))
    assert "Invalid input: end_time must be greater than or equal to start_time" in text
    binance.get_convert_trade_history.assert_not_called()


def test_rejects_window_over_30_days(binance):
    text = error_text(call({"start_time": START, "end_time": END + 1}))
    assert "Invalid input: start_time and end_time can be at most 30 days apart" in text
    binance.get_convert_trade_history.assert_not_called()


def test_rejects_end_before_start_on_direct_call(binance):
    with pytest.raises(ToolError, match="Invalid input"):
        get_convert_trade_history(END, START)
    binance.get_convert_trade_history.assert_not_called()


def test_binance_rejection_reaches_model(binance):
    binance.get_convert_trade_history.side_effect = api_error(-1102, "Mandatory parameter 'startTime' was not sent.")
    text = error_text(call({"start_time": START, "end_time": END}))
    assert "code -1102" in text and "startTime" in text


@pytest.mark.parametrize("bad", [
    {k: v for k, v in TRADE_FLOW.items() if k != "moreData"},                    # missing field
    {**TRADE_FLOW, "list": [{**TRADE_FLOW["list"][0], "toAmount": 0.06154036}]},  # number where Binance sends a string
    {**TRADE_FLOW, "list": [{**TRADE_FLOW["list"][0], "createTime": "yesterday"}]},
])
def test_malformed_response_is_masked(binance, bad):
    binance.get_convert_trade_history.return_value = bad
    assert error_text(call({"start_time": START, "end_time": END})) == f"Error executing tool {TOOL}"


@pytest.mark.parametrize("empty", [
    {**TRADE_FLOW, "list": []},
    {k: v for k, v in TRADE_FLOW.items() if k != "list"},
])
def test_empty_history_is_not_an_error(binance, empty):
    binance.get_convert_trade_history.return_value = empty
    result = call({"start_time": START, "end_time": END})
    assert result.is_error is False
    assert result.structured_content["list"] == []
