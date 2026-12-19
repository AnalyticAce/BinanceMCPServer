# API Reference

This page covers each typed tool's parameters, result fields and an example. Tool names are `<toolset>_<action>`; only the toolsets in `BINANCE_TOOLSETS` (default `spot,futures,wallet`) are loaded, and write tools only appear when enabled (`spot_create_order` needs `BINANCE_ALLOW_TRADING=true`). See [Configuration](configuration.md).

Endpoints without a typed tool are reached through the generic tools described at the end of this page.

The tables are generated from the tool schemas the server publishes (`tools/list`). Each example result is real server output for Binance's documented sample responses, with long lists shortened.

| Category | Tools |
|---|---|
| [Market data](#market-data-tools) | `spot_get_ticker_price`, `spot_get_ticker`, `spot_get_order_book`, `spot_get_available_assets` |
| [Account](#account-tools) | `spot_get_balance`, `spot_get_fee_info`, `spot_get_account_snapshot` |
| [Trading](#trading-tools) | `spot_create_order`, `spot_get_orders` |
| [Futures](#futures-tools) | `futures_get_position_info`, `futures_get_pnl`, `futures_get_liquidation_history` |
| [Wallet](#wallet-tools) | `wallet_get_deposit_address`, `wallet_get_deposit_history`, `wallet_get_withdraw_history`, `wallet_get_convert_trade_history` |

## How results work

Every tool returns **structured output**: a typed JSON object described by the tool's `outputSchema`. Clients get it in `structuredContent`, and the model gets the same data as text in `content`. There is no `success` / `data` wrapper.

- **Amounts are decimal strings**, such as `"65000.10000000"`, exactly as Binance sends them. Converting through floating point would lose precision. The tables list these as *decimal string*.
- **Timestamps** are integers in Unix milliseconds unless a field says otherwise.
- **Enum fields** list their allowed values in the tables.
- **Nested objects** have their own table under the tool's *Result* section.

## Arguments

- Arguments are checked against the tool's `inputSchema` **before** anything is sent to Binance. This covers types, enums, patterns, ranges and required fields.
- **Unknown arguments are rejected.** Every schema sets `additionalProperties: false`.
- Enum values are uppercase (`BUY`, `MARKET`).
- Symbols have no separator (`BTCUSDT`, `1INCHUSDT`).
- Prices and quantities are sent to Binance in plain notation, so `0.00001` is never sent as `1e-05`.

## Errors

A failed call returns a normal result with `isError: true` and a message in `content`. The model can read that message and retry with different arguments. Every message starts with `Error executing tool <name>`; what follows tells you the cause:

| After `Error executing tool <name>` | Cause | What to do |
|---|---|---|
| `: 1 validation error for <name>Arguments …` | Schema check failed: wrong type, out of range, not an allowed value, missing, or unknown (`Extra inputs are not permitted`). The message names the argument | Fix the argument |
| `: Invalid input: …` | A server-side check failed, e.g. `price is required for LIMIT orders`, or `end_time` is before `start_time` | Fix the argument |
| `: Binance rejected the request (code -2010): …` | Binance returned an API error, e.g. insufficient balance or a `LOT_SIZE` filter failure. Binance's code and message are included | Adjust the order or arguments |
| `: Binance request failed: …` | Network or HTTP failure reaching Binance | Retry later |
| `: Rate limit exceeded. Retry in a few seconds.` | The server's own rate limit was hit | Wait, then retry |
| *(nothing)* | Unexpected failure. Details are hidden from the client and logged on the server | Check the server logs |

Error messages pass through redaction, which replaces long key-like strings and `api key=…` / `secret=…` style values with `[REDACTED]`.

## Rate limiting

The server allows **1200 tool calls per 60 seconds**, shared by all tools in the process. Binance applies its own weight-based limits on top of this. When the server's limit is hit, the call fails with the rate-limit error above and nothing is sent to Binance.

## Testnet

With `BINANCE_TESTNET=true`, spot and futures calls go to Binance's testnet. Binance has no testnet for wallet endpoints, so `wallet_get_deposit_address`, `wallet_get_deposit_history`, `wallet_get_withdraw_history`, `wallet_get_convert_trade_history`, `spot_get_account_snapshot` and `spot_get_fee_info` always call the live API.

## Market data tools

Public market data. No account access needed. Implemented in `binance_mcp_server/toolsets/spot/market.py`.

### spot_get_ticker_price

Get the latest traded price for a trading pair.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string | yes | Trading pair as BASEQUOTE with no separator, e.g. 'BTCUSDT', 'ETHBTC'. (pattern `^[A-Za-z0-9]{3,20}$`) |

**Example call**

```json
{
  "name": "spot_get_ticker_price",
  "arguments": {
    "symbol": "BTCUSDT"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `price` | decimal string | Last traded price in the quote asset. |

**Example result**

```json
{
  "symbol": "BTCUSDT",
  "price": "65000.10000000"
}
```

---

### spot_get_ticker

Get 24-hour rolling price statistics (change, high/low, volume) for a trading pair.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string | yes | Trading pair as BASEQUOTE with no separator, e.g. 'BTCUSDT', 'ETHBTC'. (pattern `^[A-Za-z0-9]{3,20}$`) |

**Example call**

```json
{
  "name": "spot_get_ticker",
  "arguments": {
    "symbol": "BTCUSDT"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `price_change` | decimal string | Absolute price change over the window. |
| `price_change_percent` | decimal string | Price change over the window, in percent. |
| `weighted_avg_price` | decimal string | Volume-weighted average price. |
| `prev_close_price` | decimal string | Close price of the previous window. |
| `last_price` | decimal string | Last traded price. |
| `bid_price` | decimal string | Best bid price. |
| `ask_price` | decimal string | Best ask price. |
| `open_price` | decimal string | Price at the start of the window. |
| `high_price` | decimal string | Highest price in the window. |
| `low_price` | decimal string | Lowest price in the window. |
| `volume` | decimal string | Traded volume in the base asset. |
| `quote_volume` | decimal string | Traded volume in the quote asset. |
| `open_time` | integer | Window start, Unix ms. (≥ 0) |
| `close_time` | integer | Window end, Unix ms. (≥ 0) |
| `count` | integer | Number of trades in the window. (≥ 0) |

**Example result**

```json
{
  "symbol": "BTCUSDT",
  "price_change": "-94.99999800",
  "price_change_percent": "-95.960",
  "weighted_avg_price": "0.29628482",
  "prev_close_price": "0.10002000",
  "last_price": "4.00000200",
  "bid_price": "4.00000000",
  "ask_price": "4.00000200",
  "open_price": "99.00000000",
  "high_price": "100.00000000",
  "low_price": "0.10000000",
  "volume": "8913.30000000",
  "quote_volume": "15.30000000",
  "open_time": 1499783499040,
  "close_time": 1499869899040,
  "count": 76
}
```

---

### spot_get_order_book

Get the current order book (bids and asks), best price, and spread for a trading pair.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string | yes | Trading pair as BASEQUOTE with no separator, e.g. 'BTCUSDT', 'ETHBTC'. (pattern `^[A-Za-z0-9]{3,20}$`) |
| `limit` | integer \| null | no | Price levels per side. Binance default is 100. (≥ 1; ≤ 5000) |

**Example call**

```json
{
  "name": "spot_get_order_book",
  "arguments": {
    "symbol": "BTCUSDT",
    "limit": 5
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `lastUpdateId` | integer | Binance order book update id. |
| `bids` | list[`PriceLevel`] | Bids, best (highest) first. |
| `asks` | list[`PriceLevel`] | Asks, best (lowest) first. |
| `bidCount` | integer | Number of bid levels returned. (≥ 0) |
| `askCount` | integer | Number of ask levels returned. (≥ 0) |
| `spread` | decimal string \| null | Best ask minus best bid; null if a side is empty. |
| `spreadPercent` | number \| null | Spread as a percent of the best bid (a ratio, not an amount); null if a side is empty. |
| `bestBid` | `PriceLevel` \| null (optional) | Highest bid; null if there are no bids. |
| `bestAsk` | `PriceLevel` \| null (optional) | Lowest ask; null if there are no asks. |

`PriceLevel`

| Field | Type | Description |
|---|---|---|
| `price` | decimal string | Price in the quote asset. |
| `quantity` | decimal string | Quantity in the base asset available at this price. |

**Example result**

```json
{
  "symbol": "BTCUSDT",
  "lastUpdateId": 1027024,
  "bids": [
    {
      "price": "4.00000000",
      "quantity": "431.00000000"
    }
  ],
  "asks": [
    {
      "price": "4.00000200",
      "quantity": "12.00000000"
    }
  ],
  "bidCount": 1,
  "askCount": 1,
  "spread": "0.00000200",
  "spreadPercent": 5e-05,
  "bestBid": {
    "price": "4.00000000",
    "quantity": "431.00000000"
  },
  "bestAsk": {
    "price": "4.00000200",
    "quantity": "12.00000000"
  }
}
```

---

### spot_get_available_assets

Get exchange trading rules and metadata for every listed trading pair. The response is large.

Read-only.

**Parameters:** none.

**Example call**

```json
{
  "name": "spot_get_available_assets",
  "arguments": {}
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `assets` | dict[string, `SymbolInfo`] | Symbol info keyed by trading pair. |
| `count` | integer | Number of trading pairs. (≥ 0) |

`SymbolFilter`

| Field | Type | Description |
|---|---|---|
| `filterType` | string | PRICE_FILTER, PERCENT_PRICE, PERCENT_PRICE_BY_SIDE, LOT_SIZE, MARKET_LOT_SIZE, MIN_NOTIONAL, NOTIONAL, ICEBERG_PARTS, MAX_NUM_ORDERS, MAX_NUM_ALGO_ORDERS, MAX_NUM_ICEBERG_ORDERS, MAX_POSITION or TRAILING_DELTA. |
| `minPrice` | decimal string \| null (optional) | PRICE_FILTER: lowest allowed price. |
| `maxPrice` | decimal string \| null (optional) | PRICE_FILTER: highest allowed price. |
| `tickSize` | decimal string \| null (optional) | PRICE_FILTER: price must be a multiple of this. |
| `minQty` | decimal string \| null (optional) | LOT_SIZE / MARKET_LOT_SIZE: smallest quantity. |
| `maxQty` | decimal string \| null (optional) | LOT_SIZE / MARKET_LOT_SIZE: largest quantity. |
| `stepSize` | decimal string \| null (optional) | LOT_SIZE / MARKET_LOT_SIZE: quantity must be a multiple of this. |
| `minNotional` | decimal string \| null (optional) | MIN_NOTIONAL / NOTIONAL: smallest price x quantity. |
| `maxNotional` | decimal string \| null (optional) | NOTIONAL: largest price x quantity. |
| `applyToMarket` | boolean \| null (optional) | MIN_NOTIONAL: whether it applies to MARKET orders. |
| `applyMinToMarket` | boolean \| null (optional) | NOTIONAL: whether minNotional applies to MARKET orders. |
| `applyMaxToMarket` | boolean \| null (optional) | NOTIONAL: whether maxNotional applies to MARKET orders. |
| `avgPriceMins` | integer \| null (optional) | Minutes of average price used by percent and notional filters; 0 = last price. |
| `multiplierUp` | decimal string \| null (optional) | PERCENT_PRICE: max price as a multiple of the average price. |
| `multiplierDown` | decimal string \| null (optional) | PERCENT_PRICE: min price as a multiple of the average price. |
| `bidMultiplierUp` | decimal string \| null (optional) | PERCENT_PRICE_BY_SIDE: max BUY price multiple. |
| `bidMultiplierDown` | decimal string \| null (optional) | PERCENT_PRICE_BY_SIDE: min BUY price multiple. |
| `askMultiplierUp` | decimal string \| null (optional) | PERCENT_PRICE_BY_SIDE: max SELL price multiple. |
| `askMultiplierDown` | decimal string \| null (optional) | PERCENT_PRICE_BY_SIDE: min SELL price multiple. |
| `limit` | integer \| null (optional) | ICEBERG_PARTS: max parts of an iceberg order. |
| `maxNumOrders` | integer \| null (optional) | MAX_NUM_ORDERS: max open orders on the pair. |
| `maxNumAlgoOrders` | integer \| null (optional) | MAX_NUM_ALGO_ORDERS: max open stop / take-profit orders. |
| `maxNumIcebergOrders` | integer \| null (optional) | MAX_NUM_ICEBERG_ORDERS: max open iceberg orders. |
| `maxPosition` | decimal string \| null (optional) | MAX_POSITION: max base asset position. |
| `minTrailingAboveDelta` | integer \| null (optional) | TRAILING_DELTA: min delta above, in BIPS. |
| `maxTrailingAboveDelta` | integer \| null (optional) | TRAILING_DELTA: max delta above, in BIPS. |
| `minTrailingBelowDelta` | integer \| null (optional) | TRAILING_DELTA: min delta below, in BIPS. |
| `maxTrailingBelowDelta` | integer \| null (optional) | TRAILING_DELTA: max delta below, in BIPS. |

`SymbolInfo`

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `status` | enum | Trading status; orders are accepted only in TRADING. (one of `PRE_TRADING`, `TRADING`, `POST_TRADING`, `END_OF_DAY`, `HALT`, `AUCTION_MATCH`, `BREAK`) |
| `baseAsset` | string | Asset being bought or sold, e.g. 'BTC'. |
| `baseAssetPrecision` | integer | Decimal places supported for the base asset. |
| `quoteAsset` | string | Asset prices are quoted in, e.g. 'USDT'. |
| `quoteAssetPrecision` | integer | Decimal places supported for the quote asset. |
| `orderTypes` | list[enum] | Order types allowed on this pair. |
| `icebergAllowed` | boolean | Whether iceberg orders are allowed. |
| `ocoAllowed` | boolean | Whether OCO order lists are allowed. |
| `quoteOrderQtyMarketAllowed` | boolean | Whether MARKET orders may be sized in the quote asset. |
| `allowTrailingStop` | boolean | Whether trailing stop orders are allowed. |
| `isSpotTradingAllowed` | boolean | Whether spot trading is enabled. |
| `isMarginTradingAllowed` | boolean | Whether margin trading is enabled. |
| `filters` | list[`SymbolFilter`] | Trading rules that every order must pass. |
| `permissionSets` | list[list[string]] (optional) | Account permissions that may trade this pair, e.g. [['SPOT']]. |

**Example result**

```json
{
  "assets": {
    "ETHBTC": {
      "symbol": "ETHBTC",
      "status": "TRADING",
      "baseAsset": "ETH",
      "baseAssetPrecision": 8,
      "quoteAsset": "BTC",
      "quoteAssetPrecision": 8,
      "orderTypes": [
        "LIMIT",
        "LIMIT_MAKER"
      ],
      "icebergAllowed": true,
      "ocoAllowed": true,
      "quoteOrderQtyMarketAllowed": true,
      "allowTrailingStop": false,
      "isSpotTradingAllowed": true,
      "isMarginTradingAllowed": true,
      "filters": [
        {
          "filterType": "PRICE_FILTER",
          "minPrice": "0.00001000",
          "maxPrice": "922327.00000000",
          "tickSize": "0.00001000"
        },
        {
          "filterType": "LOT_SIZE",
          "minQty": "0.00010000",
          "maxQty": "100000.00000000",
          "stepSize": "0.00010000"
        }
      ],
      "permissionSets": [
        [
          "SPOT",
          "MARGIN"
        ]
      ]
    }
  },
  "count": 1
}
```

---

## Account tools

Spot account balances, fees and snapshots. Implemented in `binance_mcp_server/toolsets/spot/account.py`.

### spot_get_balance

Get free and locked spot balances for every asset with a non-zero balance.

Read-only.

**Parameters:** none.

**Example call**

```json
{
  "name": "spot_get_balance",
  "arguments": {}
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `balances` | dict[string, `AssetBalance`] | Balances keyed by asset, e.g. 'BTC'. |

`AssetBalance`

| Field | Type | Description |
|---|---|---|
| `free` | decimal string | Amount available to trade or withdraw. |
| `locked` | decimal string | Amount held by open orders. |

**Example result**

```json
{
  "balances": {
    "BTC": {
      "free": "4723846.89208129",
      "locked": "0.00000000"
    }
  }
}
```

---

### spot_get_fee_info

Get spot maker/taker commission rates for the account.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string \| null | no | Trading pair, e.g. 'BTCUSDT'. Omit to get fees for all pairs (large response). (pattern `^[A-Za-z0-9]{3,20}$`) |

**Example call**

```json
{
  "name": "spot_get_fee_info",
  "arguments": {
    "symbol": "ADABNB"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `fees` | list[`TradeFee`] | Fees per trading pair, sorted by symbol. |
| `count` | integer | Number of trading pairs returned. (≥ 0) |
| `requested_symbol` | string \| null (optional) | The symbol filter, if one was given. |

`TradeFee`

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `makerCommission` | decimal string | Maker fee as a fraction, e.g. '0.001' = 0.1%. |
| `takerCommission` | decimal string | Taker fee as a fraction, e.g. '0.001' = 0.1%. |
| `makerCommissionPercent` | string | Maker fee formatted as a percent, e.g. '0.1000%'. (pattern `^\d+\.\d{4}%$`) |
| `takerCommissionPercent` | string | Taker fee formatted as a percent, e.g. '0.1000%'. (pattern `^\d+\.\d{4}%$`) |

**Example result**

```json
{
  "fees": [
    {
      "symbol": "ADABNB",
      "makerCommission": "0.001",
      "takerCommission": "0.001",
      "makerCommissionPercent": "0.1000%",
      "takerCommissionPercent": "0.1000%"
    }
  ],
  "count": 1,
  "requested_symbol": "ADABNB"
}
```

---

### spot_get_account_snapshot

Get daily account snapshots (balances over recent days) for one account type.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `account_type` | enum | no | Account to snapshot. (one of `SPOT`, `MARGIN`, `FUTURES`; default `SPOT`) |

**Example call**

```json
{
  "name": "spot_get_account_snapshot",
  "arguments": {
    "account_type": "SPOT"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `code` | integer | Binance status code; 200 means success. |
| `msg` | string | Binance status message; empty on success. |
| `snapshotVos` | list[`Snapshot`] | One snapshot per day, oldest first. |

`SnapshotData`

| Field | Type | Description |
|---|---|---|
| `totalAssetOfBtc` | decimal string \| null (optional) | Spot and margin: total assets valued in BTC. |
| `balances` | list[`SnapshotBalance`] \| null (optional) | Spot: balance per asset. |
| `marginLevel` | decimal string \| null (optional) | Margin: total assets / total liabilities. |
| `totalLiabilityOfBtc` | decimal string \| null (optional) | Margin: total liabilities valued in BTC. |
| `totalNetAssetOfBtc` | decimal string \| null (optional) | Margin: net assets valued in BTC. |
| `userAssets` | list[`MarginSnapshotAsset`] \| null (optional) | Margin: balance and debt per asset. |
| `assets` | list[`FuturesSnapshotAsset`] \| null (optional) | Futures: balance per margin asset. |
| `position` | list[`FuturesSnapshotPosition`] \| null (optional) | Futures: open positions. |

`SnapshotBalance`

| Field | Type | Description |
|---|---|---|
| `asset` | string | Asset ticker, e.g. 'BTC'. |
| `free` | decimal string | Amount available. |
| `locked` | decimal string | Amount held by open orders. |

`MarginSnapshotAsset`

| Field | Type | Description |
|---|---|---|
| `asset` | string | Asset ticker, e.g. 'BTC'. |
| `free` | decimal string | Amount available. |
| `locked` | decimal string | Amount held by open orders. |
| `borrowed` | decimal string | Amount borrowed. |
| `interest` | decimal string | Interest owed. |
| `netAsset` | decimal string | free + locked - borrowed - interest. |

`FuturesSnapshotAsset`

| Field | Type | Description |
|---|---|---|
| `asset` | string | Margin asset, e.g. 'USDT'. |
| `walletBalance` | decimal string | Wallet balance, excluding unrealized profit. |
| `marginBalance` | decimal string | Wallet balance plus unrealized profit. |

`FuturesSnapshotPosition`

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Futures contract, e.g. 'BTCUSDT'. |
| `positionAmt` | decimal string | Position size; negative for short. |
| `entryPrice` | decimal string | Average entry price. |
| `markPrice` | decimal string | Mark price at snapshot time. |
| `unRealizedProfit` | decimal string | Unrealized profit at snapshot time. |

`Snapshot`

| Field | Type | Description |
|---|---|---|
| `type` | enum | Account type of this snapshot. (one of `spot`, `margin`, `futures`) |
| `updateTime` | integer | Snapshot time, Unix ms. (≥ 0) |
| `data` | `SnapshotData` | Balances and totals at snapshot time. |

**Example result**

```json
{
  "code": 200,
  "msg": "",
  "snapshotVos": [
    {
      "type": "spot",
      "updateTime": 1576281599000,
      "data": {
        "totalAssetOfBtc": "0.09942700",
        "balances": [
          {
            "asset": "BTC",
            "free": "0.09905021",
            "locked": "0.00000000"
          }
        ]
      }
    }
  ]
}
```

---

## Trading tools

Spot order placement and order history. Implemented in `binance_mcp_server/toolsets/spot/trading.py`.

### spot_create_order

Place a spot order on Binance. This spends real funds unless the server runs on testnet.

**Places real orders.** Marked destructive and not idempotent; clients should confirm with the user first.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string | yes | Trading pair as BASEQUOTE with no separator, e.g. 'BTCUSDT', 'ETHBTC'. (pattern `^[A-Za-z0-9]{3,20}$`) |
| `side` | enum | yes | BUY acquires the base asset, SELL disposes of it. (one of `BUY`, `SELL`) |
| `order_type` | enum | yes | MARKET fills now at market price. LIMIT rests at `price`; LIMIT_MAKER is a LIMIT that is rejected if it would fill immediately. STOP_LOSS / TAKE_PROFIT place a MARKET order when `stop_price` is reached; the *_LIMIT variants place a LIMIT order at `price` instead. (one of `MARKET`, `LIMIT`, `LIMIT_MAKER`, `STOP_LOSS`, `STOP_LOSS_LIMIT`, `TAKE_PROFIT`, `TAKE_PROFIT_LIMIT`) |
| `quantity` | number | yes | Amount of the base asset. Must respect the pair's LOT_SIZE filter (see spot_get_available_assets). (> 0) |
| `price` | number \| null | no | Limit price in the quote asset. Required for LIMIT, LIMIT_MAKER, STOP_LOSS_LIMIT and TAKE_PROFIT_LIMIT; ignored for other types. (> 0) |
| `stop_price` | number \| null | no | Trigger price in the quote asset. Required for STOP_LOSS, STOP_LOSS_LIMIT, TAKE_PROFIT and TAKE_PROFIT_LIMIT; ignored for other types. (> 0) |
| `time_in_force` | enum \| null | no | How long a limit order stays open: GTC until canceled, IOC fill what is possible then cancel the rest, FOK fill completely or cancel. Applies to LIMIT, STOP_LOSS_LIMIT and TAKE_PROFIT_LIMIT; defaults to GTC. (one of `GTC`, `IOC`, `FOK`) |

**Example call**

```json
{
  "name": "spot_create_order",
  "arguments": {
    "symbol": "BTCUSDT",
    "side": "SELL",
    "order_type": "MARKET",
    "quantity": 10
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `orderId` | integer | Binance order id, unique per symbol. |
| `orderListId` | integer (optional) | Order list (OCO) id; -1 if not part of a list. (default `-1`) |
| `clientOrderId` | string | Client-side order id (generated by Binance if not supplied). |
| `status` | enum | Order status. (one of `NEW`, `PENDING_NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELED`, `PENDING_CANCEL`, `REJECTED`, `EXPIRED`, `EXPIRED_IN_MATCH`) |
| `type` | enum | Order type. (one of `MARKET`, `LIMIT`, `LIMIT_MAKER`, `STOP_LOSS`, `STOP_LOSS_LIMIT`, `TAKE_PROFIT`, `TAKE_PROFIT_LIMIT`) |
| `side` | enum | BUY or SELL. (one of `BUY`, `SELL`) |
| `timeInForce` | enum \| null (optional) | GTC until canceled, IOC immediate or cancel, FOK fill or kill. (one of `GTC`, `IOC`, `FOK`) |
| `price` | decimal string | Limit price in the quote asset; '0.00000000' for market-type orders. |
| `stopPrice` | decimal string \| null (optional) | Trigger price for stop-loss / take-profit orders; '0.00000000' otherwise. |
| `origQty` | decimal string | Requested quantity in the base asset. |
| `executedQty` | decimal string | Filled quantity in the base asset. |
| `cummulativeQuoteQty` | decimal string | Quote asset spent or received so far. |
| `transactTime` | integer \| null (optional) | Placement time, Unix ms (new orders only). (≥ 0) |
| `time` | integer \| null (optional) | Creation time, Unix ms (order history only). (≥ 0) |
| `updateTime` | integer \| null (optional) | Last update, Unix ms (order history only). (≥ 0) |
| `workingTime` | integer \| null (optional) | When the order entered the order book, Unix ms. (≥ 0) |
| `isWorking` | boolean \| null (optional) | Whether the order is on the order book (history only). |
| `fills` | list[`Fill`] (optional) | Trades that filled a new order; empty for history entries. |

`Fill`

| Field | Type | Description |
|---|---|---|
| `price` | decimal string | Price of this trade. |
| `qty` | decimal string | Base asset quantity of this trade. |
| `commission` | decimal string | Fee charged for this trade. |
| `commissionAsset` | string | Asset the fee was charged in. |
| `tradeId` | integer | Binance trade id. |

**Example result**

```json
{
  "symbol": "BTCUSDT",
  "orderId": 28,
  "orderListId": -1,
  "clientOrderId": "6gCrw2kRUAF9CvJDGP16IP",
  "status": "FILLED",
  "type": "MARKET",
  "side": "SELL",
  "timeInForce": "GTC",
  "price": "0.00000000",
  "origQty": "10.00000000",
  "executedQty": "10.00000000",
  "cummulativeQuoteQty": "10.00000000",
  "transactTime": 1507725176595,
  "workingTime": 1507725176595,
  "fills": [
    {
      "price": "4000.00000000",
      "qty": "1.00000000",
      "commission": "4.00000000",
      "commissionAsset": "USDT",
      "tradeId": 56
    }
  ]
}
```

---

### spot_get_orders

Get the account's orders (open, filled and canceled) for a trading pair, optionally within a time range.

end_time must not be before start_time, and Binance allows at most 24 hours between them.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `symbol` | string | yes | Trading pair as BASEQUOTE with no separator, e.g. 'BTCUSDT', 'ETHBTC'. (pattern `^[A-Za-z0-9]{3,20}$`) |
| `start_time` | integer \| null | no | Unix timestamp in milliseconds. (≥ 0) |
| `end_time` | integer \| null | no | Unix timestamp in milliseconds. (≥ 0) |

**Example call**

```json
{
  "name": "spot_get_orders",
  "arguments": {
    "symbol": "LTCBTC",
    "start_time": 1499740000000,
    "end_time": 1499827319559
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `orders` | list[`Order`] | Open, filled and canceled orders, oldest first. |

`Fill`

| Field | Type | Description |
|---|---|---|
| `price` | decimal string | Price of this trade. |
| `qty` | decimal string | Base asset quantity of this trade. |
| `commission` | decimal string | Fee charged for this trade. |
| `commissionAsset` | string | Asset the fee was charged in. |
| `tradeId` | integer | Binance trade id. |

`Order`

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Trading pair, e.g. 'BTCUSDT'. |
| `orderId` | integer | Binance order id, unique per symbol. |
| `orderListId` | integer (optional) | Order list (OCO) id; -1 if not part of a list. (default `-1`) |
| `clientOrderId` | string | Client-side order id (generated by Binance if not supplied). |
| `status` | enum | Order status. (one of `NEW`, `PENDING_NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELED`, `PENDING_CANCEL`, `REJECTED`, `EXPIRED`, `EXPIRED_IN_MATCH`) |
| `type` | enum | Order type. (one of `MARKET`, `LIMIT`, `LIMIT_MAKER`, `STOP_LOSS`, `STOP_LOSS_LIMIT`, `TAKE_PROFIT`, `TAKE_PROFIT_LIMIT`) |
| `side` | enum | BUY or SELL. (one of `BUY`, `SELL`) |
| `timeInForce` | enum \| null (optional) | GTC until canceled, IOC immediate or cancel, FOK fill or kill. (one of `GTC`, `IOC`, `FOK`) |
| `price` | decimal string | Limit price in the quote asset; '0.00000000' for market-type orders. |
| `stopPrice` | decimal string \| null (optional) | Trigger price for stop-loss / take-profit orders; '0.00000000' otherwise. |
| `origQty` | decimal string | Requested quantity in the base asset. |
| `executedQty` | decimal string | Filled quantity in the base asset. |
| `cummulativeQuoteQty` | decimal string | Quote asset spent or received so far. |
| `transactTime` | integer \| null (optional) | Placement time, Unix ms (new orders only). (≥ 0) |
| `time` | integer \| null (optional) | Creation time, Unix ms (order history only). (≥ 0) |
| `updateTime` | integer \| null (optional) | Last update, Unix ms (order history only). (≥ 0) |
| `workingTime` | integer \| null (optional) | When the order entered the order book, Unix ms. (≥ 0) |
| `isWorking` | boolean \| null (optional) | Whether the order is on the order book (history only). |
| `fills` | list[`Fill`] (optional) | Trades that filled a new order; empty for history entries. |

**Example result**

```json
null
```

---

## Futures tools

USD-M futures positions, PnL and liquidations. Implemented in `binance_mcp_server/toolsets/futures/account.py`.

### futures_get_position_info

Get current USD-M futures positions.

Read-only.

**Parameters:** none.

**Example call**

```json
{
  "name": "futures_get_position_info",
  "arguments": {}
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `positions` | list[`FuturesPosition`] | One entry per symbol and position side with a non-zero position. |

`FuturesPosition`

| Field | Type | Description |
|---|---|---|
| `symbol` | string | Futures contract, e.g. 'BTCUSDT'. |
| `positionSide` | enum | BOTH in one-way mode; LONG or SHORT in hedge mode. (one of `BOTH`, `LONG`, `SHORT`) |
| `positionAmt` | decimal string | Position size in contracts; negative for short. |
| `entryPrice` | decimal string | Average entry price. |
| `breakEvenPrice` | decimal string | Price at which the position breaks even after fees. |
| `markPrice` | decimal string | Current mark price used for PnL and liquidation. |
| `unRealizedProfit` | decimal string | Unrealized profit in the margin asset. |
| `liquidationPrice` | decimal string | Estimated liquidation price; '0' if none. |
| `notional` | decimal string | Position value at mark price; negative for short. |
| `marginAsset` | string | Asset the position is margined in, e.g. 'USDT'. |
| `isolatedMargin` | decimal string | Margin assigned to an isolated position; '0' for cross. |
| `isolatedWallet` | decimal string | Isolated wallet balance; '0' for cross. |
| `initialMargin` | decimal string | Initial margin required for the position and its open orders. |
| `maintMargin` | decimal string | Maintenance margin required; liquidation happens below this. |
| `positionInitialMargin` | decimal string | Initial margin required for the position at mark price. |
| `openOrderInitialMargin` | decimal string | Initial margin required for open orders. |
| `adl` | integer | Auto-deleveraging queue rank, 0 (safest) to 5. (≥ 0; ≤ 5) |
| `bidNotional` | decimal string | Notional of open BUY orders. |
| `askNotional` | decimal string | Notional of open SELL orders. |
| `updateTime` | integer | Last update, Unix ms. (≥ 0) |

**Example result**

```json
{
  "positions": [
    {
      "symbol": "ADAUSDT",
      "positionSide": "BOTH",
      "positionAmt": "30",
      "entryPrice": "0.385",
      "breakEvenPrice": "0.385077",
      "markPrice": "0.41047590",
      "unRealizedProfit": "0.76427700",
      "liquidationPrice": "0",
      "notional": "12.31427700",
      "marginAsset": "USDT",
      "isolatedMargin": "0",
      "isolatedWallet": "0",
      "initialMargin": "0.61571385",
      "maintMargin": "0.08004280",
      "positionInitialMargin": "0.61571385",
      "openOrderInitialMargin": "0",
      "adl": 2,
      "bidNotional": "0",
      "askNotional": "0",
      "updateTime": 1720736417660
    }
  ]
}
```

---

### futures_get_pnl

Get futures wallet balance, unrealized profit, and margin balance per asset.

Read-only.

**Parameters:** none.

**Example call**

```json
{
  "name": "futures_get_pnl",
  "arguments": {}
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `assets` | dict[string, `FuturesAssetPnl`] | PnL keyed by margin asset, e.g. 'USDT'. |

`FuturesAssetPnl`

| Field | Type | Description |
|---|---|---|
| `walletBalance` | decimal string | Wallet balance, excluding unrealized profit. |
| `unrealizedProfit` | decimal string | Unrealized profit across open positions. |
| `marginBalance` | decimal string | Wallet balance plus unrealized profit. |
| `availableBalance` | decimal string | Balance available for new positions or withdrawal. |

**Example result**

```json
{
  "assets": {
    "USDT": {
      "walletBalance": "23.72469206",
      "unrealizedProfit": "0.00000000",
      "marginBalance": "23.72469206",
      "availableBalance": "23.72469206"
    }
  }
}
```

---

### futures_get_liquidation_history

Get the account's futures liquidation (forced) orders.

Read-only.

**Parameters:** none.

**Example call**

```json
{
  "name": "futures_get_liquidation_history",
  "arguments": {}
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `orders` | list[`LiquidationOrder`] | Forced orders, newest first. Binance returns the last 7 days by default. |

`LiquidationOrder`

| Field | Type | Description |
|---|---|---|
| `orderId` | integer | Binance order id. |
| `symbol` | string | Futures contract, e.g. 'BTCUSDT'. |
| `status` | enum | Order status, usually FILLED. (one of `NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELED`, `REJECTED`, `EXPIRED`, `EXPIRED_IN_MATCH`) |
| `clientOrderId` | string | 'autoclose-…' for liquidations, 'adl_autoclose' for auto-deleveraging. |
| `side` | enum | BUY closes a short, SELL closes a long. (one of `BUY`, `SELL`) |
| `positionSide` | enum | Position side that was closed. (one of `BOTH`, `LONG`, `SHORT`) |
| `type` | enum | Futures order type; forced orders are usually LIMIT. (one of `LIMIT`, `MARKET`, `STOP`, `STOP_MARKET`, `TAKE_PROFIT`, `TAKE_PROFIT_MARKET`, `TRAILING_STOP_MARKET`) |
| `timeInForce` | enum | Futures time in force; forced orders are usually IOC. (one of `GTC`, `IOC`, `FOK`, `GTX`, `GTD`) |
| `price` | decimal string | Order price. |
| `avgPrice` | decimal string | Average fill price. |
| `origQty` | decimal string | Quantity to liquidate. |
| `executedQty` | decimal string | Quantity liquidated. |
| `cumQuote` | decimal string | Quote asset value of the fills. |
| `reduceOnly` | boolean | Always true for forced orders. |
| `time` | integer | Liquidation time, Unix ms. (≥ 0) |
| `updateTime` | integer \| null (optional) | Last update, Unix ms. (≥ 0) |

**Example result**

```json
{
  "orders": [
    {
      "orderId": 6071832819,
      "symbol": "BTCUSDT",
      "status": "FILLED",
      "clientOrderId": "autoclose-1596107620040000020",
      "side": "SELL",
      "positionSide": "BOTH",
      "type": "LIMIT",
      "timeInForce": "IOC",
      "price": "10871.09",
      "avgPrice": "10913.21000",
      "origQty": "0.001",
      "executedQty": "0.001",
      "cumQuote": "10.91321",
      "reduceOnly": false,
      "time": 1596107620044,
      "updateTime": 1596107620087
    }
  ]
}
```

---

## Wallet tools

Deposit addresses and deposit/withdrawal history (`binance_mcp_server/toolsets/wallet/capital.py`), and Convert trade history (`binance_mcp_server/toolsets/wallet/convert.py`).

### wallet_get_deposit_address

Get the account's deposit address for a coin.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `coin` | string | yes | Asset ticker, e.g. 'BTC', 'USDT'. (pattern `^[A-Za-z0-9]{2,20}$`) |

**Example call**

```json
{
  "name": "wallet_get_deposit_address",
  "arguments": {
    "coin": "BNB"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `coin` | string | Asset ticker, e.g. 'BTC'. |
| `address` | string | Address to send deposits to, on the coin's default network. |
| `tag` | string | Memo/tag required by some networks (e.g. XRP, BNB); empty if none. |
| `url` | string | Block explorer link for the address; may be empty. |

**Example result**

```json
{
  "coin": "BNB",
  "address": "0xb1fCa7AdB2Ff7Bd5f8b8b8b8b8b8b8b8b8b8b8b8",
  "tag": "",
  "url": "https://bscscan.com/address/0xb1fCa7AdB2Ff7Bd5f8b8b8b8b8b8b8b8b8b8b8b8"
}
```

---

### wallet_get_deposit_history

Get the account's deposit history for a coin.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `coin` | string | yes | Asset ticker, e.g. 'BTC', 'USDT'. (pattern `^[A-Za-z0-9]{2,20}$`) |

**Example call**

```json
{
  "name": "wallet_get_deposit_history",
  "arguments": {
    "coin": "BNB"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `deposits` | list[`Deposit`] | Deposits, newest first. Binance returns the last 90 days by default. |

`Deposit`

| Field | Type | Description |
|---|---|---|
| `id` | string | Binance deposit id. |
| `coin` | string | Asset ticker, e.g. 'BTC'. |
| `amount` | decimal string | Deposited amount. |
| `network` | string | Network the deposit arrived on, e.g. 'BTC', 'ETH', 'BSC'. |
| `status` | enum | 0 pending, 1 success, 2 rejected, 6 credited but cannot withdraw yet, 7 wrong deposit, 8 waiting for user confirmation. (one of `0`, `1`, `2`, `6`, `7`, `8`) |
| `address` | string | Address the deposit was sent to. |
| `addressTag` | string (optional) | Memo/tag used, if the network needs one. (default ``) |
| `txId` | string | On-chain transaction id; internal transfers use an 'Internal transfer' id. |
| `insertTime` | integer | When Binance saw the deposit, Unix ms. (≥ 0) |
| `completeTime` | integer \| null (optional) | When the deposit was credited, Unix ms. (≥ 0) |
| `transferType` | enum (optional) | 0 external (on-chain), 1 internal transfer between Binance accounts. (one of `0`, `1`; default `0`) |
| `confirmTimes` | string (optional) | Confirmations received / required, e.g. '12/12'. (default ``) |

**Example result**

```json
{
  "deposits": [
    {
      "id": "769800519366885376",
      "coin": "BNB",
      "amount": "0.001",
      "network": "BNB",
      "status": 1,
      "address": "bnb136ns6lfw4zs5hg4n85vdthaad7hq5m4gtkgf23",
      "addressTag": "101764890",
      "txId": "98A3EA560C6B3336D348B6C83F0F95ECE4F1F5919E94BD006E5BF3BF264FACFC",
      "insertTime": 1661493146000,
      "completeTime": 1661493146000,
      "transferType": 0,
      "confirmTimes": "1/1"
    }
  ]
}
```

---

### wallet_get_withdraw_history

Get the account's withdrawal history for a coin.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `coin` | string | yes | Asset ticker, e.g. 'BTC', 'USDT'. (pattern `^[A-Za-z0-9]{2,20}$`) |

**Example call**

```json
{
  "name": "wallet_get_withdraw_history",
  "arguments": {
    "coin": "USDT"
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `withdrawals` | list[`Withdrawal`] | Withdrawals, newest first. Binance returns the last 90 days by default. |

`Withdrawal`

| Field | Type | Description |
|---|---|---|
| `id` | string | Binance withdrawal id. |
| `coin` | string | Asset ticker, e.g. 'BTC'. |
| `amount` | decimal string | Withdrawn amount, excluding the fee. |
| `transactionFee` | decimal string | Network fee charged, in the same coin. |
| `network` | string | Network used, e.g. 'BTC', 'ETH', 'BSC'. |
| `status` | enum | 0 email sent, 1 cancelled, 2 awaiting approval, 3 rejected, 4 processing, 5 failure, 6 completed. (one of `0`, `1`, `2`, `3`, `4`, `5`, `6`) |
| `address` | string | Destination address. |
| `txId` | string (optional) | On-chain transaction id; empty until broadcast. (default ``) |
| `applyTime` | string | Request time as 'YYYY-MM-DD HH:MM:SS' in UTC. (pattern `^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$`) |
| `completeTime` | string \| null (optional) | Completion time as 'YYYY-MM-DD HH:MM:SS' in UTC. (pattern `^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$`) |
| `transferType` | enum (optional) | 0 external (on-chain), 1 internal transfer between Binance accounts. (one of `0`, `1`; default `0`) |
| `withdrawOrderId` | string \| null (optional) | Client id given when the withdrawal was requested, if any. |
| `info` | string (optional) | Reason for a failure or rejection, if any. (default ``) |

**Example result**

```json
{
  "withdrawals": [
    {
      "id": "b6ae22b3aa844210a7041aee7589627c",
      "coin": "USDT",
      "amount": "8.91000000",
      "transactionFee": "0.004",
      "network": "ETH",
      "status": 6,
      "address": "0x94df8b352de7f46f64b01d3666bf6e936e44ce60",
      "txId": "0xb5ef8c13b968a406cc62a93a8bd80f9e9a906ef1b3fcf20a2e48573c17659268",
      "applyTime": "2019-10-12 11:12:02",
      "completeTime": "2023-03-23 16:52:41",
      "transferType": 0,
      "withdrawOrderId": "WITHDRAWtest123",
      "info": "The address is not valid. Please confirm with the recipient"
    }
  ]
}
```

---

### wallet_get_convert_trade_history

Get the account's Convert trades within a time range.

end_time must not be before start_time, and Binance allows at most 30 days between them.

Read-only.

**Parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `start_time` | integer | yes | Start of the window, Unix timestamp in milliseconds. (≥ 0) |
| `end_time` | integer | yes | End of the window, Unix timestamp in milliseconds. (≥ 0) |
| `limit` | integer \| null | no | Maximum number of trades to return; Binance defaults to 100. (1–100) |

**Example call**

```json
{
  "name": "wallet_get_convert_trade_history",
  "arguments": {
    "start_time": 1623824139000,
    "end_time": 1626416139000
  }
}
```

**Result**

| Field | Type | Description |
|---|---|---|
| `list` | list[`ConvertTrade`] (optional) | Convert trades in the requested window, at most `limit` of them. |
| `startTime` | integer | Start of the queried window, Unix ms. (≥ 0) |
| `endTime` | integer | End of the queried window, Unix ms. (≥ 0) |
| `limit` | integer | Maximum number of trades Binance applied to this request. |
| `moreData` | boolean | True if more trades exist in the window than were returned; narrow the window to see them. |

`ConvertTrade`

| Field | Type | Description |
|---|---|---|
| `quoteId` | string | Id of the quote the trade was made from. |
| `orderId` | integer | Binance convert order id. |
| `orderStatus` | string | Order status, e.g. 'SUCCESS'; others include 'PROCESS', 'ACCEPT_SUCCESS' and 'FAIL'. |
| `fromAsset` | string | Asset sold, e.g. 'USDT'. |
| `fromAmount` | decimal string | Amount of fromAsset sold. |
| `toAsset` | string | Asset bought, e.g. 'BNB'. |
| `toAmount` | decimal string | Amount of toAsset received. |
| `ratio` | decimal string | Price as toAsset per one fromAsset. |
| `inverseRatio` | decimal string | Price as fromAsset per one toAsset. |
| `createTime` | integer | When the trade was made, Unix ms. (≥ 0) |

**Example result**

```json
{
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
      "createTime": 1624248872184
    }
  ],
  "startTime": 1623824139000,
  "endTime": 1626416139000,
  "limit": 100,
  "moreData": false
}
```

---

## Generic endpoint tools

Every relevant Binance endpoint that has no typed tool yet is reachable through two tools per enabled toolset, plus one shared helper. The endpoint lists are generated from [Tool coverage](tool-coverage.md).

| Tool | Arguments | Result |
|------|-----------|--------|
| `<toolset>_query` | `method`: python-binance method name (an enum listed in the tool description); `params` (optional object): Binance's request parameters, camelCase, e.g. `{"symbol": "BTCUSDT", "interval": "1h"}` | `{"method": ..., "result": <Binance's JSON response, unmodified>}` |
| `<toolset>_execute` | Same as `_query`; only endpoints whose risk is enabled (`BINANCE_ALLOW_TRADING` for orders and settings, `BINANCE_ALLOW_FUNDS` for fund movements) | Same as `_query` |
| `describe_endpoint` | `method`: any method listed by a `_query` or `_execute` tool | `method`, `http` (verb and path), `risk`, `documentation` (python-binance docstring with parameters and a link to Binance's docs) |

`_query` tools are annotated read-only; `_execute` tools are annotated destructive. Timestamps and signatures are added automatically.
