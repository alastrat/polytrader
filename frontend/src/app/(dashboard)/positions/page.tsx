'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Layers, TrendingUp, TrendingDown, ExternalLink, X } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import { Skeleton } from '@/components/ui/skeleton';
import { usePositionsPolling, useClosePosition } from '@/lib/hooks';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';
import type { Position } from '@/types';

function PositionRow({
  position,
  onClose
}: {
  position: Position;
  onClose: (position: Position) => void;
}) {
  const [isClosing, setIsClosing] = useState(false);
  const pnl = parseFloat(position.unrealized_pnl || '0');
  const entryPrice = parseFloat(position.avg_entry_price);
  const currentPrice = parseFloat(position.current_price || '0');
  const pnlPct = entryPrice > 0 ? ((currentPrice - entryPrice) / entryPrice) * 100 : 0;
  const isPositive = pnl >= 0;

  const handleClose = async () => {
    setIsClosing(true);
    await onClose(position);
    setIsClosing(false);
  };

  return (
    <TableRow>
      <TableCell>
        <div>
          <p className="font-medium">Market #{position.market_id.slice(0, 8)}</p>
          <p className="text-xs text-foreground-muted">
            {position.side === 'buy' ? 'Long' : 'Short'}
          </p>
        </div>
      </TableCell>
      <TableCell>
        <Badge variant={position.side === 'buy' ? 'success' : 'destructive'}>
          {position.side.toUpperCase()}
        </Badge>
      </TableCell>
      <TableCell className="tabular-nums">{position.quantity}</TableCell>
      <TableCell className="tabular-nums">${entryPrice.toFixed(4)}</TableCell>
      <TableCell className="tabular-nums">${currentPrice.toFixed(4)}</TableCell>
      <TableCell>
        <span
          className={cn(
            'font-medium tabular-nums',
            isPositive ? 'text-success' : 'text-danger'
          )}
        >
          {formatCurrency(pnl)} ({formatPercent(pnlPct)})
        </span>
      </TableCell>
      <TableCell>
        <div className="flex items-center gap-1">
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="ghost" size="sm" className="text-danger hover:text-danger hover:bg-danger/10">
                <X className="h-4 w-4" />
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Close Position</AlertDialogTitle>
                <AlertDialogDescription>
                  Are you sure you want to close this position?
                </AlertDialogDescription>
              </AlertDialogHeader>
              <div className="py-4 space-y-3">
                <div className="p-4 rounded-lg bg-background-tertiary space-y-2">
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Market</span>
                    <span className="font-medium">#{position.market_id.slice(0, 8)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Side</span>
                    <Badge variant={position.side === 'buy' ? 'success' : 'destructive'}>
                      {position.side.toUpperCase()}
                    </Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Quantity</span>
                    <span className="font-medium tabular-nums">{position.quantity}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Entry Price</span>
                    <span className="font-medium tabular-nums">${entryPrice.toFixed(4)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Current Price</span>
                    <span className="font-medium tabular-nums">${currentPrice.toFixed(4)}</span>
                  </div>
                  <div className="flex justify-between pt-2 border-t border-border">
                    <span className="text-foreground-muted">Estimated P&L</span>
                    <span className={cn('font-bold tabular-nums', isPositive ? 'text-success' : 'text-danger')}>
                      {formatCurrency(pnl)} ({formatPercent(pnlPct)})
                    </span>
                  </div>
                </div>
              </div>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  onClick={handleClose}
                  disabled={isClosing}
                  className="bg-danger hover:bg-danger/90"
                >
                  {isClosing ? 'Closing...' : 'Close Position'}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
          <Button variant="ghost" size="sm" asChild>
            <Link href={`/positions/${position.id}`}>
              <ExternalLink className="h-4 w-4" />
            </Link>
          </Button>
        </div>
      </TableCell>
    </TableRow>
  );
}

export default function PositionsPage() {
  const { data: positions, isLoading } = usePositionsPolling({ status: 'open' });
  const closePosition = useClosePosition();

  const openPositions = positions?.filter((p) => p.status === 'open') || [];
  const totalPnL = openPositions.reduce(
    (sum, p) => sum + parseFloat(p.unrealized_pnl || '0'),
    0
  );

  const handleClosePosition = async (position: Position) => {
    try {
      await closePosition.mutateAsync(position.id);
      const pnl = parseFloat(position.unrealized_pnl || '0');
      const pnlText = pnl >= 0 ? `+${formatCurrency(pnl)}` : formatCurrency(pnl);
      toast.success(`Position closed (${pnlText})`);
    } catch (error) {
      toast.error('Failed to close position');
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">Positions</h1>
        <p className="text-foreground-muted">
          Monitor your open and closed positions
        </p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Open Positions
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{openPositions.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Unrealized P&L
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p
              className={cn(
                'text-2xl font-bold tabular-nums',
                totalPnL >= 0 ? 'text-success' : 'text-danger'
              )}
            >
              {formatCurrency(totalPnL)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total Value
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">
              {formatCurrency(
                openPositions.reduce(
                  (sum, p) =>
                    sum +
                    parseFloat(p.quantity) *
                      parseFloat(p.current_price || p.avg_entry_price),
                  0
                )
              )}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="open">
        <TabsList>
          <TabsTrigger value="open">Open ({openPositions.length})</TabsTrigger>
          <TabsTrigger value="closed" asChild>
            <Link href="/positions/closed">Closed</Link>
          </TabsTrigger>
          <TabsTrigger value="orders" asChild>
            <Link href="/positions/orders">Orders</Link>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="open" className="mt-6">
          {openPositions.length === 0 ? (
            <Card>
              <CardContent className="py-16 text-center">
                <Layers className="h-16 w-16 mx-auto text-foreground-muted mb-4" />
                <h2 className="text-xl font-semibold mb-2">No open positions</h2>
                <p className="text-foreground-muted">
                  Your bots will open positions when trading signals are detected
                </p>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Market</TableHead>
                    <TableHead>Side</TableHead>
                    <TableHead>Quantity</TableHead>
                    <TableHead>Entry</TableHead>
                    <TableHead>Current</TableHead>
                    <TableHead>P&L</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {openPositions.map((position) => (
                    <PositionRow
                      key={position.id}
                      position={position}
                      onClose={handleClosePosition}
                    />
                  ))}
                </TableBody>
              </Table>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
