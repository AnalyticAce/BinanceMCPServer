"""Convert trades (Binance /sapi/v1/convert endpoints)."""

from typing import Annotated, Optional

from pydantic import BaseModel, Field

from binance_mcp_server.core.client import get_client
from binance_mcp_server.core.errors import InvalidInputError
from binance_mcp_server.core.registry import Risk, tool
from binance_mcp_server.core.types import DecimalStr, UnixMs

MAX_WINDOW_MS = 30 * 24 * 60 * 60 * 1000  # Binance limit for convert/tradeFlow


class ConvertTrade(BaseModel):
    quoteId: str = Field(description="Id of the quote the trade was made from.")
    orderId: int = Field(description="Binance convert order id.")
    orderStatus: str = Field(description="Order status, e.g. 'SUCCESS'; others include 'PROCESS', 'ACCEPT_SUCCESS' and 'FAIL'.")
    fromAsset: str = Field(description="Asset sold, e.g. 'USDT'.")
    fromAmount: DecimalStr = Field(description="Amount of fromAsset sold.")
    toAsset: str = Field(description="Asset bought, e.g. 'BNB'.")
    toAmount: DecimalStr = Field(description="Amount of toAsset received.")
    ratio: DecimalStr = Field(description="Price as toAsset per one fromAsset.")
    inverseRatio: DecimalStr = Field(description="Price as fromAsset per one toAsset.")
    createTime: UnixMs = Field(description="When the trade was made, Unix ms.")


# Binance names the trades field "list", which would shadow the builtin inside the model body.
ConvertTrades = list[ConvertTrade]


class ConvertTradeHistory(BaseModel):
    list: ConvertTrades = Field(default_factory=ConvertTrades, description="Convert trades in the requested window, at most `limit` of them.")
    startTime: UnixMs = Field(description="Start of the queried window, Unix ms.")
    endTime: UnixMs = Field(description="End of the queried window, Unix ms.")
    limit: int = Field(description="Maximum number of trades Binance applied to this request.")
    moreData: bool = Field(description="True if more trades exist in the window than were returned; narrow the window to see them.")


@tool("wallet", Risk.READ, "Convert Trade History")
def get_convert_trade_history(
    start_time: Annotated[int, Field(description="Start of the window, Unix timestamp in milliseconds.", ge=0)],
    end_time: Annotated[int, Field(description="End of the window, Unix timestamp in milliseconds.", ge=0)],
    limit: Annotated[Optional[int], Field(description="Maximum number of trades to return; Binance defaults to 100.", ge=1, le=100)] = None,
) -> ConvertTradeHistory:
    """Get the account's Convert trades within a time range.

    end_time must not be before start_time, and Binance allows at most 30 days between them.
    """
    if end_time < start_time:
        raise InvalidInputError("end_time must be greater than or equal to start_time")
    if end_time - start_time > MAX_WINDOW_MS:
        raise InvalidInputError("start_time and end_time can be at most 30 days apart")
    params = {"startTime": start_time, "endTime": end_time}
    if limit is not None:
        params["limit"] = limit
    return ConvertTradeHistory.model_validate(get_client().get_convert_trade_history(**params))
