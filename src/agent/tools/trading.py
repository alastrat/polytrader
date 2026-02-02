"""
Trading tools for agent market interaction.

These tools allow the agent to:
- Browse and search markets
- Get market prices and orderbook data
- View positions and orders
- Place and cancel orders

Trading tools require a bot_id context to know which bot's
positions and orders to interact with.
"""

import logging
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.tools.base import BaseTool, ToolResult
from src.db.models import Market, MarketOutcome, Position, Order
from src.integrations.polymarket import PolymarketClient

logger = logging.getLogger(__name__)


class GetMarketsTool(BaseTool):
    """
    List available prediction markets.

    Use this to discover what markets are available for trading.
    Returns a summary of each market with question, category, and prices.
    """

    name = "get_markets"
    description = (
        "List available prediction markets. Use this to discover trading opportunities. "
        "Can filter by category. Returns market questions, prices, volume, and liquidity."
    )
    category = "trading"

    def __init__(self, db_session_factory):
        super().__init__()
        self._db_factory = db_session_factory

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Filter by category (e.g., 'politics', 'sports', 'crypto')"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of markets to return",
                    "default": 10
                }
            },
        }

    async def execute(
        self, category: Optional[str] = None, limit: int = 10
    ) -> ToolResult:
        try:
            async with self._db_factory() as db:
                query = select(Market)

                if category:
                    query = query.where(Market.category == category)

                query = query.order_by(Market.volume_24h.desc()).limit(limit)

                result = await db.execute(query)
                markets = result.scalars().all()

                if not markets:
                    return ToolResult(
                        success=True,
                        data="No markets found. Try syncing markets first."
                    )

                # Format for agent consumption
                formatted = []
                for m in markets:
                    outcomes_str = ", ".join([
                        f"{o.name}: ${float(o.current_price or 0.5):.2f}"
                        for o in m.outcomes
                    ])
                    formatted.append(
                        f"**{m.question}**\n"
                        f"  ID: {m.id[:30]}...\n"
                        f"  Category: {m.category or 'N/A'}\n"
                        f"  Outcomes: {outcomes_str}\n"
                        f"  Volume 24h: ${float(m.volume_24h or 0):,.0f}\n"
                        f"  Liquidity: ${float(m.liquidity or 0):,.0f}"
                    )

                return ToolResult(
                    success=True,
                    data=f"Found {len(markets)} markets:\n\n" + "\n\n".join(formatted)
                )

        except Exception as e:
            logger.error(f"Failed to get markets: {e}")
            return ToolResult(success=False, error=str(e))


class GetMarketDetailTool(BaseTool):
    """
    Get detailed information about a specific market.

    Use this when you need full details including description,
    end date, and all outcome token IDs needed for trading.
    """

    name = "get_market_detail"
    description = (
        "Get detailed information about a specific market including full description, "
        "end date, and outcome token IDs needed for placing orders."
    )
    category = "trading"

    def __init__(self, db_session_factory):
        super().__init__()
        self._db_factory = db_session_factory

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "market_id": {
                    "type": "string",
                    "description": "The market's condition_id (from get_markets output)"
                }
            },
            "required": ["market_id"]
        }

    async def execute(self, market_id: str) -> ToolResult:
        try:
            async with self._db_factory() as db:
                result = await db.execute(
                    select(Market).where(Market.id == market_id)
                )
                market = result.scalar_one_or_none()

                if not market:
                    return ToolResult(
                        success=True,
                        data=f"Market '{market_id}' not found"
                    )

                outcomes_detail = "\n".join([
                    f"  - {o.name}: token_id={o.id}, price=${float(o.current_price or 0.5):.4f}"
                    for o in market.outcomes
                ])

                return ToolResult(
                    success=True,
                    data=(
                        f"**{market.question}**\n\n"
                        f"**Description:** {market.description or 'N/A'}\n\n"
                        f"**Market ID:** {market.id}\n"
                        f"**Category:** {market.category or 'N/A'}\n"
                        f"**Tags:** {', '.join(market.tags or []) or 'N/A'}\n"
                        f"**End Date:** {market.end_date.isoformat() if market.end_date else 'N/A'}\n"
                        f"**Volume 24h:** ${float(market.volume_24h or 0):,.2f}\n"
                        f"**Liquidity:** ${float(market.liquidity or 0):,.2f}\n\n"
                        f"**Outcomes (for trading):**\n{outcomes_detail}"
                    )
                )

        except Exception as e:
            logger.error(f"Failed to get market detail: {e}")
            return ToolResult(success=False, error=str(e))


class GetMarketPriceTool(BaseTool):
    """
    Get live price and orderbook data for a market.

    Use this to check current bid/ask prices before trading.
    """

    name = "get_market_price"
    description = (
        "Get live bid/ask prices and spread for a market's outcomes. "
        "Use this before placing orders to understand current market conditions."
    )
    category = "trading"

    def __init__(self, db_session_factory, polymarket_client: Optional[PolymarketClient] = None):
        super().__init__()
        self._db_factory = db_session_factory
        self._client = polymarket_client

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "market_id": {
                    "type": "string",
                    "description": "The market's condition_id"
                }
            },
            "required": ["market_id"]
        }

    async def execute(self, market_id: str) -> ToolResult:
        try:
            async with self._db_factory() as db:
                result = await db.execute(
                    select(Market).where(Market.id == market_id)
                )
                market = result.scalar_one_or_none()

                if not market:
                    return ToolResult(
                        success=True,
                        data=f"Market '{market_id}' not found"
                    )

                # Try to get live prices if client available
                if self._client:
                    prices = []
                    for outcome in market.outcomes:
                        try:
                            spread = await self._client.get_spread(outcome.id)
                            prices.append(
                                f"  {outcome.name}:\n"
                                f"    Bid: ${float(spread['bid']):.4f}\n"
                                f"    Ask: ${float(spread['ask']):.4f}\n"
                                f"    Mid: ${float(spread['mid']):.4f}\n"
                                f"    Spread: {float(spread['spread'])*100:.2f}%"
                            )
                        except Exception:
                            prices.append(
                                f"  {outcome.name}: ${float(outcome.current_price or 0.5):.4f} (cached)"
                            )

                    return ToolResult(
                        success=True,
                        data=f"**{market.question}**\n\nLive Prices:\n" + "\n".join(prices)
                    )
                else:
                    # Return cached prices
                    prices = "\n".join([
                        f"  {o.name}: ${float(o.current_price or 0.5):.4f}"
                        for o in market.outcomes
                    ])
                    return ToolResult(
                        success=True,
                        data=f"**{market.question}**\n\nCached Prices:\n{prices}\n\n(Live prices unavailable)"
                    )

        except Exception as e:
            logger.error(f"Failed to get market price: {e}")
            return ToolResult(success=False, error=str(e))


class GetPositionsTool(BaseTool):
    """
    Get current open positions for the bot.

    Shows all positions with entry price, current value, and P&L.
    """

    name = "get_positions"
    description = (
        "Get current open positions for this bot. Shows market, entry price, "
        "current price, quantity, and unrealized P&L for each position."
    )
    category = "trading"

    def __init__(self, db_session_factory, bot_id: UUID):
        super().__init__()
        self._db_factory = db_session_factory
        self._bot_id = bot_id

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "include_closed": {
                    "type": "boolean",
                    "description": "Include recently closed positions",
                    "default": False
                }
            },
        }

    async def execute(self, include_closed: bool = False) -> ToolResult:
        try:
            async with self._db_factory() as db:
                query = select(Position).where(Position.bot_id == self._bot_id)

                if not include_closed:
                    query = query.where(Position.status == "open")

                query = query.order_by(Position.created_at.desc())

                result = await db.execute(query)
                positions = result.scalars().all()

                if not positions:
                    return ToolResult(
                        success=True,
                        data="No open positions."
                    )

                total_value = Decimal("0")
                total_pnl = Decimal("0")
                formatted = []

                for p in positions:
                    pnl = p.unrealized_pnl or Decimal("0")
                    value = p.value
                    total_value += value
                    total_pnl += pnl

                    pnl_str = f"+${float(pnl):.2f}" if pnl >= 0 else f"-${abs(float(pnl)):.2f}"
                    pnl_pct = p.pnl_pct

                    formatted.append(
                        f"**Position: {p.side.upper()} {p.outcome_id[:20]}...**\n"
                        f"  Market: {p.market_id[:30]}...\n"
                        f"  Quantity: {float(p.quantity):.2f} shares\n"
                        f"  Entry: ${float(p.avg_entry_price):.4f}\n"
                        f"  Current: ${float(p.current_price or p.avg_entry_price):.4f}\n"
                        f"  Value: ${float(value):.2f}\n"
                        f"  P&L: {pnl_str} ({float(pnl_pct):+.2f}%)\n"
                        f"  Status: {p.status}"
                    )

                pnl_total_str = f"+${float(total_pnl):.2f}" if total_pnl >= 0 else f"-${abs(float(total_pnl)):.2f}"

                summary = (
                    f"**Portfolio Summary**\n"
                    f"Total Positions: {len(positions)}\n"
                    f"Total Value: ${float(total_value):,.2f}\n"
                    f"Total Unrealized P&L: {pnl_total_str}\n\n"
                )

                return ToolResult(
                    success=True,
                    data=summary + "\n\n".join(formatted)
                )

        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return ToolResult(success=False, error=str(e))


class GetOrdersTool(BaseTool):
    """
    Get recent orders for the bot.

    Shows order history including pending, filled, and cancelled orders.
    """

    name = "get_orders"
    description = (
        "Get recent orders for this bot including pending, filled, and cancelled orders. "
        "Use this to check order status and execution details."
    )
    category = "trading"

    def __init__(self, db_session_factory, bot_id: UUID):
        super().__init__()
        self._db_factory = db_session_factory
        self._bot_id = bot_id

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "description": "Filter by status: pending, open, filled, cancelled, failed",
                    "enum": ["pending", "open", "filled", "partial", "cancelled", "failed"]
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum orders to return",
                    "default": 20
                }
            },
        }

    async def execute(
        self, status: Optional[str] = None, limit: int = 20
    ) -> ToolResult:
        try:
            async with self._db_factory() as db:
                query = select(Order).where(Order.bot_id == self._bot_id)

                if status:
                    query = query.where(Order.status == status)

                query = query.order_by(Order.created_at.desc()).limit(limit)

                result = await db.execute(query)
                orders = result.scalars().all()

                if not orders:
                    return ToolResult(
                        success=True,
                        data="No orders found."
                    )

                formatted = []
                for o in orders:
                    fill_info = ""
                    if o.filled_quantity > 0:
                        fill_info = f" (filled: {float(o.filled_quantity):.2f} @ ${float(o.avg_fill_price or 0):.4f})"

                    formatted.append(
                        f"**{o.side.upper()} {o.type.upper()}** - {o.status}\n"
                        f"  Outcome: {o.outcome_id[:20]}...\n"
                        f"  Qty: {float(o.quantity):.2f} @ ${float(o.price or 0):.4f}{fill_info}\n"
                        f"  Created: {o.created_at.strftime('%Y-%m-%d %H:%M')}"
                    )

                return ToolResult(
                    success=True,
                    data=f"Recent Orders ({len(orders)}):\n\n" + "\n\n".join(formatted)
                )

        except Exception as e:
            logger.error(f"Failed to get orders: {e}")
            return ToolResult(success=False, error=str(e))


class PlaceOrderTool(BaseTool):
    """
    Place a trading order.

    Supports both market and limit orders. Be careful - this executes real trades!
    """

    name = "place_order"
    description = (
        "Place a trading order on Polymarket. Supports 'market' (immediate execution) "
        "and 'limit' (at specified price) orders. Use get_market_detail to get the "
        "token_id needed for placing orders. WARNING: This executes real trades!"
    )
    category = "trading"

    def __init__(
        self,
        db_session_factory,
        bot_id: UUID,
        polymarket_client: Optional[PolymarketClient] = None
    ):
        super().__init__()
        self._db_factory = db_session_factory
        self._bot_id = bot_id
        self._client = polymarket_client

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "token_id": {
                    "type": "string",
                    "description": "The outcome token_id to trade (from get_market_detail)"
                },
                "side": {
                    "type": "string",
                    "description": "Order side: 'buy' or 'sell'",
                    "enum": ["buy", "sell"]
                },
                "order_type": {
                    "type": "string",
                    "description": "Order type: 'market' or 'limit'",
                    "enum": ["market", "limit"],
                    "default": "limit"
                },
                "quantity": {
                    "type": "number",
                    "description": "Number of shares to buy/sell"
                },
                "price": {
                    "type": "number",
                    "description": "Limit price (0-1). Required for limit orders."
                }
            },
            "required": ["token_id", "side", "quantity"]
        }

    async def execute(
        self,
        token_id: str,
        side: str,
        quantity: float,
        order_type: str = "limit",
        price: Optional[float] = None,
    ) -> ToolResult:
        # Validation
        if order_type == "limit" and price is None:
            return ToolResult(
                success=False,
                error="Price is required for limit orders"
            )

        if price is not None and (price < 0 or price > 1):
            return ToolResult(
                success=False,
                error="Price must be between 0 and 1"
            )

        if quantity <= 0:
            return ToolResult(
                success=False,
                error="Quantity must be positive"
            )

        try:
            async with self._db_factory() as db:
                # Find the outcome and market
                result = await db.execute(
                    select(MarketOutcome).where(MarketOutcome.id == token_id)
                )
                outcome = result.scalar_one_or_none()

                if not outcome:
                    return ToolResult(
                        success=False,
                        error=f"Token '{token_id}' not found"
                    )

                # Create order record
                order = Order(
                    bot_id=self._bot_id,
                    market_id=outcome.market_id,
                    outcome_id=token_id,
                    type=order_type,
                    side=side.lower(),
                    quantity=Decimal(str(quantity)),
                    price=Decimal(str(price)) if price else None,
                    status="pending"
                )
                db.add(order)
                await db.flush()

                # Execute trade if client available
                if self._client:
                    try:
                        if order_type == "market":
                            result = await self._client.place_market_order(
                                token_id=token_id,
                                side=side.upper(),
                                size=quantity
                            )
                        else:
                            result = await self._client.place_limit_order(
                                token_id=token_id,
                                side=side.upper(),
                                size=quantity,
                                price=price
                            )

                        order.polymarket_order_id = result.get("orderID") or result.get("order_id")
                        order.status = "open"

                        return ToolResult(
                            success=True,
                            data=(
                                f"Order placed successfully!\n"
                                f"  Type: {order_type.upper()} {side.upper()}\n"
                                f"  Token: {token_id[:20]}...\n"
                                f"  Quantity: {quantity:.2f} shares\n"
                                f"  Price: ${price:.4f}\n"
                                f"  Order ID: {order.polymarket_order_id}"
                            )
                        )

                    except Exception as e:
                        order.status = "failed"
                        order.error_message = str(e)
                        return ToolResult(
                            success=False,
                            error=f"Order execution failed: {e}"
                        )
                else:
                    # No client - order stays pending (mock mode)
                    return ToolResult(
                        success=True,
                        data=(
                            f"Order recorded (mock mode - no execution):\n"
                            f"  Type: {order_type.upper()} {side.upper()}\n"
                            f"  Token: {token_id[:20]}...\n"
                            f"  Quantity: {quantity:.2f} shares\n"
                            f"  Price: ${price:.4f if price else 'market'}\n"
                            f"  Internal ID: {order.id}"
                        )
                    )

        except Exception as e:
            logger.error(f"Failed to place order: {e}")
            return ToolResult(success=False, error=str(e))


class CancelOrderTool(BaseTool):
    """
    Cancel an open order.

    Only works for orders that haven't been fully filled.
    """

    name = "cancel_order"
    description = (
        "Cancel an open or pending order. Use get_orders to find order IDs."
    )
    category = "trading"

    def __init__(
        self,
        db_session_factory,
        bot_id: UUID,
        polymarket_client: Optional[PolymarketClient] = None
    ):
        super().__init__()
        self._db_factory = db_session_factory
        self._bot_id = bot_id
        self._client = polymarket_client

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID to cancel (Polymarket order ID)"
                }
            },
            "required": ["order_id"]
        }

    async def execute(self, order_id: str) -> ToolResult:
        try:
            async with self._db_factory() as db:
                # Find order by Polymarket ID or internal ID
                result = await db.execute(
                    select(Order).where(
                        (Order.polymarket_order_id == order_id) |
                        (Order.id == order_id)
                    ).where(Order.bot_id == self._bot_id)
                )
                order = result.scalar_one_or_none()

                if not order:
                    return ToolResult(
                        success=False,
                        error=f"Order '{order_id}' not found"
                    )

                if order.status not in ("pending", "open", "partial"):
                    return ToolResult(
                        success=False,
                        error=f"Cannot cancel order with status '{order.status}'"
                    )

                # Cancel on Polymarket if we have the client and order ID
                if self._client and order.polymarket_order_id:
                    try:
                        await self._client.cancel_order(order.polymarket_order_id)
                    except Exception as e:
                        logger.warning(f"Failed to cancel on Polymarket: {e}")

                order.status = "cancelled"

                return ToolResult(
                    success=True,
                    data=f"Order {order_id} cancelled successfully"
                )

        except Exception as e:
            logger.error(f"Failed to cancel order: {e}")
            return ToolResult(success=False, error=str(e))


class GetBalanceTool(BaseTool):
    """
    Get wallet USDC balance.

    Shows available, locked, and total balance.
    """

    name = "get_balance"
    description = (
        "Get the current USDC balance for the trading wallet. "
        "Shows available (for new orders), locked (in open orders), and total balance."
    )
    category = "trading"

    def __init__(self, polymarket_client: Optional[PolymarketClient] = None):
        super().__init__()
        self._client = polymarket_client

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
        }

    async def execute(self) -> ToolResult:
        if not self._client:
            return ToolResult(
                success=True,
                data="Balance unavailable (no Polymarket client configured)"
            )

        try:
            balance = await self._client.get_balance()

            return ToolResult(
                success=True,
                data=(
                    f"**Wallet Balance**\n"
                    f"  Available: ${float(balance['available']):,.2f}\n"
                    f"  Locked: ${float(balance['locked']):,.2f}\n"
                    f"  Total: ${float(balance['total']):,.2f}"
                )
            )

        except Exception as e:
            logger.error(f"Failed to get balance: {e}")
            return ToolResult(success=False, error=str(e))


def create_trading_tools(
    db_session_factory,
    bot_id: UUID,
    polymarket_client: Optional[PolymarketClient] = None
) -> list[BaseTool]:
    """Create all trading tools with the given dependencies."""
    return [
        GetMarketsTool(db_session_factory),
        GetMarketDetailTool(db_session_factory),
        GetMarketPriceTool(db_session_factory, polymarket_client),
        GetPositionsTool(db_session_factory, bot_id),
        GetOrdersTool(db_session_factory, bot_id),
        PlaceOrderTool(db_session_factory, bot_id, polymarket_client),
        CancelOrderTool(db_session_factory, bot_id, polymarket_client),
        GetBalanceTool(polymarket_client),
    ]
