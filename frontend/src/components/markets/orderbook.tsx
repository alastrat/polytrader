'use client';

import { useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

interface OrderbookLevel {
  price: number;
  size: number;
  total: number;
}

interface OrderbookProps {
  bids?: { price: string; size: string }[];
  asks?: { price: string; size: string }[];
  isLoading?: boolean;
}

// Generate mock orderbook data
function generateMockOrderbook() {
  const bids: OrderbookLevel[] = [];
  const asks: OrderbookLevel[] = [];

  let bidTotal = 0;
  let askTotal = 0;

  // Generate bids (buy orders) - prices descending from 0.50
  for (let i = 0; i < 10; i++) {
    const price = 0.50 - i * 0.01;
    const size = Math.floor(Math.random() * 5000) + 500;
    bidTotal += size;
    bids.push({ price, size, total: bidTotal });
  }

  // Generate asks (sell orders) - prices ascending from 0.51
  for (let i = 0; i < 10; i++) {
    const price = 0.51 + i * 0.01;
    const size = Math.floor(Math.random() * 5000) + 500;
    askTotal += size;
    asks.push({ price, size, total: askTotal });
  }

  return { bids, asks, maxTotal: Math.max(bidTotal, askTotal) };
}

function OrderbookRow({
  level,
  maxTotal,
  side,
}: {
  level: OrderbookLevel;
  maxTotal: number;
  side: 'bid' | 'ask';
}) {
  const depthPercent = (level.total / maxTotal) * 100;

  return (
    <div className="relative flex items-center h-7 text-sm font-mono">
      {/* Depth bar */}
      <div
        className={cn(
          'absolute inset-y-0 opacity-20',
          side === 'bid' ? 'right-0 bg-success' : 'left-0 bg-danger'
        )}
        style={{ width: `${depthPercent}%` }}
      />

      {/* Content */}
      <div className="relative flex items-center w-full px-2">
        <span
          className={cn(
            'w-1/3 text-left',
            side === 'bid' ? 'text-success' : 'text-danger'
          )}
        >
          {level.price.toFixed(2)}
        </span>
        <span className="w-1/3 text-center text-foreground">
          {level.size.toLocaleString()}
        </span>
        <span className="w-1/3 text-right text-foreground-muted">
          {level.total.toLocaleString()}
        </span>
      </div>
    </div>
  );
}

export function Orderbook({ bids, asks, isLoading }: OrderbookProps) {
  const { bids: mockBids, asks: mockAsks, maxTotal } = useMemo(
    () => generateMockOrderbook(),
    []
  );

  const displayBids = bids?.length
    ? bids.map((b, i) => ({
        price: parseFloat(b.price),
        size: parseFloat(b.size),
        total: bids.slice(0, i + 1).reduce((sum, x) => sum + parseFloat(x.size), 0),
      }))
    : mockBids;

  const displayAsks = asks?.length
    ? asks.map((a, i) => ({
        price: parseFloat(a.price),
        size: parseFloat(a.size),
        total: asks.slice(0, i + 1).reduce((sum, x) => sum + parseFloat(x.size), 0),
      }))
    : mockAsks;

  const displayMaxTotal = Math.max(
    displayBids[displayBids.length - 1]?.total || 0,
    displayAsks[displayAsks.length - 1]?.total || 0
  );

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Order Book</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {/* Header */}
        <div className="flex items-center text-xs text-foreground-muted font-medium px-2 pb-2 border-b border-border">
          <span className="w-1/3 text-left">Price</span>
          <span className="w-1/3 text-center">Size</span>
          <span className="w-1/3 text-right">Total</span>
        </div>

        {/* Asks (sell orders) - reversed so lowest ask is at bottom */}
        <div className="space-y-0.5">
          {[...displayAsks].reverse().map((level, i) => (
            <OrderbookRow
              key={`ask-${i}`}
              level={level}
              maxTotal={displayMaxTotal}
              side="ask"
            />
          ))}
        </div>

        {/* Spread indicator */}
        <div className="flex items-center justify-center py-2 border-y border-border">
          <span className="text-sm font-medium text-foreground">
            Spread: {((displayAsks[0]?.price || 0) - (displayBids[0]?.price || 0)).toFixed(2)}
          </span>
          <span className="text-xs text-foreground-muted ml-2">
            ({(((displayAsks[0]?.price || 0) - (displayBids[0]?.price || 0)) / (displayBids[0]?.price || 1) * 100).toFixed(2)}%)
          </span>
        </div>

        {/* Bids (buy orders) */}
        <div className="space-y-0.5">
          {displayBids.map((level, i) => (
            <OrderbookRow
              key={`bid-${i}`}
              level={level}
              maxTotal={displayMaxTotal}
              side="bid"
            />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
