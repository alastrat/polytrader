"""Polymarket CLOB API client."""

import asyncio
import logging
from decimal import Decimal
from typing import Any, Optional

# Try to import py_clob_client, but gracefully handle if not available
try:
    from py_clob_client.client import ClobClient
    from py_clob_client.clob_types import ApiCreds, OrderArgs
    from py_clob_client.order_builder.constants import BUY, SELL
    CLOB_CLIENT_AVAILABLE = True
except ImportError:
    CLOB_CLIENT_AVAILABLE = False
    ClobClient = None
    ApiCreds = None
    OrderArgs = None
    BUY = "BUY"
    SELL = "SELL"

from src.config import settings

logger = logging.getLogger(__name__)


class PolymarketClient:
    """
    Async wrapper for Polymarket CLOB API.

    Handles authentication, order placement, and market data queries.
    """

    def __init__(self, private_key: Optional[str] = None):
        """
        Initialize the Polymarket client.

        Args:
            private_key: Wallet private key for signing transactions.
                        If not provided, uses settings.wallet_private_key.
        """
        self.host = settings.polymarket_api_host
        self.chain_id = settings.polygon_chain_id
        self._private_key = private_key or settings.wallet_private_key
        self._client: Optional[ClobClient] = None
        self._api_creds: Optional[ApiCreds] = None
        self._initialized = False
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize client and derive API credentials."""
        if self._initialized:
            return

        async with self._lock:
            if self._initialized:
                return

            if not CLOB_CLIENT_AVAILABLE:
                logger.warning("py-clob-client not available, running in mock mode")
                self._initialized = True
                return

            if not self._private_key:
                raise ValueError("Wallet private key is required")

            # Run sync initialization in executor
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._sync_init)
            self._initialized = True
            logger.info("Polymarket client initialized")

    def _sync_init(self) -> None:
        """Synchronous initialization."""
        if not CLOB_CLIENT_AVAILABLE or ClobClient is None:
            return
        self._client = ClobClient(
            self.host,
            key=self._private_key,
            chain_id=self.chain_id,
        )
        self._api_creds = self._client.derive_api_key()
        self._client.set_api_creds(self._api_creds)

    async def _ensure_initialized(self) -> None:
        """Ensure client is initialized before operations."""
        if not self._initialized:
            await self.initialize()

    # =========================================================================
    # MARKET DATA
    # =========================================================================

    async def get_markets(
        self,
        next_cursor: Optional[str] = None,
        active_only: bool = True,
    ) -> dict[str, Any]:
        """
        Fetch available markets.

        Args:
            next_cursor: Pagination cursor
            active_only: Only return active markets

        Returns:
            Dict with markets list and next cursor
        """
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: self._client.get_markets(next_cursor=next_cursor)
        )

        if active_only and result.get("data"):
            result["data"] = [
                m for m in result.get("data", []) if m.get("active", False)
            ]

        return result

    async def get_market(self, condition_id: str) -> Optional[dict[str, Any]]:
        """Get a specific market by condition ID."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: self._client.get_market(condition_id)
        )

    async def get_orderbook(self, token_id: str) -> dict[str, Any]:
        """
        Get current orderbook for an outcome token.

        Args:
            token_id: The outcome token ID

        Returns:
            Orderbook with bids and asks
        """
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: self._client.get_order_book(token_id)
        )

    async def get_price(self, token_id: str) -> dict[str, Any]:
        """Get current mid price for a token."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: self._client.get_price(token_id)
        )

    async def get_spread(self, token_id: str) -> dict[str, Decimal]:
        """Get bid-ask spread for a token."""
        orderbook = await self.get_orderbook(token_id)

        best_bid = Decimal("0")
        best_ask = Decimal("1")

        if orderbook.get("bids"):
            best_bid = Decimal(str(orderbook["bids"][0]["price"]))
        if orderbook.get("asks"):
            best_ask = Decimal(str(orderbook["asks"][0]["price"]))

        mid = (best_bid + best_ask) / 2 if best_bid > 0 else best_ask

        return {
            "bid": best_bid,
            "ask": best_ask,
            "spread": best_ask - best_bid,
            "mid": mid,
        }

    # =========================================================================
    # ORDER MANAGEMENT
    # =========================================================================

    async def place_limit_order(
        self,
        token_id: str,
        side: str,
        size: float,
        price: float,
        order_type: str = "GTC",
    ) -> dict[str, Any]:
        """
        Place a limit order.

        Args:
            token_id: Outcome token ID
            side: "BUY" or "SELL"
            size: Order size in shares
            price: Limit price (0-1)
            order_type: GTC (Good Till Cancelled), GTD, FOK (Fill or Kill)

        Returns:
            Order confirmation with order_id
        """
        await self._ensure_initialized()

        side_const = BUY if side.upper() == "BUY" else SELL

        order_args = OrderArgs(
            token_id=token_id,
            price=price,
            size=size,
            side=side_const,
        )

        loop = asyncio.get_event_loop()

        # Create and sign order
        signed_order = await loop.run_in_executor(
            None, lambda: self._client.create_order(order_args)
        )

        # Submit order
        result = await loop.run_in_executor(
            None, lambda: self._client.post_order(signed_order, order_type)
        )

        logger.info(
            f"Placed {side} order: {size} @ {price} for token {token_id[:16]}..."
        )

        return result

    async def place_market_order(
        self,
        token_id: str,
        side: str,
        size: float,
    ) -> dict[str, Any]:
        """
        Place a market order (IOC at best price).

        Args:
            token_id: Outcome token ID
            side: "BUY" or "SELL"
            size: Order size in shares

        Returns:
            Order confirmation
        """
        # Get current best price
        spread = await self.get_spread(token_id)

        # Use aggressive price for immediate fill
        if side.upper() == "BUY":
            price = float(spread["ask"])
        else:
            price = float(spread["bid"])

        # Use FOK (Fill or Kill) for market-like behavior
        return await self.place_limit_order(
            token_id=token_id,
            side=side,
            size=size,
            price=price,
            order_type="FOK",
        )

    async def cancel_order(self, order_id: str) -> dict[str, Any]:
        """Cancel an open order."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: self._client.cancel(order_id)
        )

        logger.info(f"Cancelled order: {order_id}")
        return result

    async def cancel_all_orders(self) -> dict[str, Any]:
        """Cancel all open orders."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: self._client.cancel_all())

        logger.info("Cancelled all orders")
        return result

    # =========================================================================
    # ORDER QUERIES
    # =========================================================================

    async def get_open_orders(self) -> list[dict[str, Any]]:
        """Get all open orders."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: self._client.get_orders())

        return result.get("data", []) if isinstance(result, dict) else []

    async def get_order(self, order_id: str) -> Optional[dict[str, Any]]:
        """Get order by ID."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: self._client.get_order(order_id)
        )

    # =========================================================================
    # POSITION & BALANCE
    # =========================================================================

    async def get_positions(self) -> list[dict[str, Any]]:
        """Get all current positions."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: self._client.get_positions()
        )

        return result if isinstance(result, list) else []

    async def get_balance(self) -> dict[str, Decimal]:
        """Get USDC balance."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: self._client.get_balance())

        return {
            "available": Decimal(str(result.get("available", 0))),
            "locked": Decimal(str(result.get("locked", 0))),
            "total": Decimal(str(result.get("total", 0))),
        }

    # =========================================================================
    # TRADE HISTORY
    # =========================================================================

    async def get_trades(
        self,
        market_id: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get trade history."""
        await self._ensure_initialized()

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: self._client.get_trades(market=market_id, limit=limit)
        )

        return result.get("data", []) if isinstance(result, dict) else []

    # =========================================================================
    # UTILITY METHODS
    # =========================================================================

    async def health_check(self) -> bool:
        """Check if the API is accessible."""
        try:
            await self._ensure_initialized()
            await self.get_balance()
            return True
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    def get_wallet_address(self) -> Optional[str]:
        """Get the wallet address."""
        if self._client:
            return self._client.get_address()
        return settings.wallet_address
