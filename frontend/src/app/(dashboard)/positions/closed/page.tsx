'use client';

import Link from 'next/link';
import { TrendingUp, TrendingDown, Filter, Layers } from 'lucide-react';
import { useState } from 'react';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { usePositions } from '@/lib/hooks';
import { formatCurrency, formatPercent, formatDate, cn } from '@/lib/utils';
import type { Position } from '@/types';

function getCloseReasonBadge(reason: string) {
  switch (reason) {
    case 'take_profit':
      return <Badge variant="success">Take Profit</Badge>;
    case 'stop_loss':
      return <Badge variant="destructive">Stop Loss</Badge>;
    case 'manual':
      return <Badge variant="secondary">Manual</Badge>;
    case 'market_resolved':
      return <Badge variant="outline">Resolved</Badge>;
    default:
      return <Badge variant="outline">{reason}</Badge>;
  }
}

// Helper function to calculate P&L from position
function calculatePnL(position: Position) {
  const entry = parseFloat(position.avg_entry_price || '0');
  const exit = parseFloat(position.current_price || position.avg_entry_price || '0');
  const qty = parseFloat(position.quantity || '0');
  const pnl = (exit - entry) * qty;
  const pnlPct = entry > 0 ? ((exit - entry) / entry) * 100 : 0;
  return { pnl, pnl_pct: pnlPct };
}

export default function ClosedPositionsPage() {
  const [filter, setFilter] = useState<string>('all');
  const { data: allPositions, isLoading } = usePositions({ status: 'closed' });

  const positions = (allPositions || []).map((p) => ({
    ...p,
    ...calculatePnL(p),
  }));

  const filteredPositions = filter === 'all'
    ? positions
    : positions.filter((p) => (filter === 'profit' ? p.pnl >= 0 : p.pnl < 0));

  const totalPnL = positions.reduce((sum, p) => sum + p.pnl, 0);
  const winCount = positions.filter((p) => p.pnl >= 0).length;

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }
  const winRate = positions.length > 0 ? (winCount / positions.length) * 100 : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">Positions</h1>
        <p className="text-foreground-muted">View your closed positions history</p>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total Closed
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{positions.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Realized P&L
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className={cn('text-2xl font-bold', totalPnL >= 0 ? 'text-success' : 'text-danger')}>
              {formatCurrency(totalPnL)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Win Rate
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-success">{winRate.toFixed(1)}%</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Avg P&L
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className={cn(
              'text-2xl font-bold',
              totalPnL / positions.length >= 0 ? 'text-success' : 'text-danger'
            )}>
              {formatCurrency(totalPnL / positions.length)}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="closed">
        <div className="flex items-center justify-between">
          <TabsList>
            <TabsTrigger value="open" asChild>
              <Link href="/positions">Open</Link>
            </TabsTrigger>
            <TabsTrigger value="closed">Closed</TabsTrigger>
            <TabsTrigger value="orders" asChild>
              <Link href="/positions/orders">Orders</Link>
            </TabsTrigger>
          </TabsList>

          <Select value={filter} onValueChange={setFilter}>
            <SelectTrigger className="w-36">
              <Filter className="h-4 w-4 mr-2" />
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="profit">Profitable</SelectItem>
              <SelectItem value="loss">Losses</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </Tabs>

      {/* Table */}
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Market</TableHead>
              <TableHead>Side</TableHead>
              <TableHead>Entry</TableHead>
              <TableHead>Exit</TableHead>
              <TableHead>P&L</TableHead>
              <TableHead>Reason</TableHead>
              <TableHead>Closed</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredPositions.map((position) => (
              <TableRow key={position.id}>
                <TableCell>
                  <div>
                    <p className="font-medium">{position.market_id}</p>
                    <p className="text-xs text-foreground-muted">{position.quantity} shares</p>
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant={position.side === 'buy' ? 'success' : 'destructive'}>
                    {position.side.toUpperCase()}
                  </Badge>
                </TableCell>
                <TableCell className="tabular-nums">${position.avg_entry_price}</TableCell>
                <TableCell className="tabular-nums">${position.current_price}</TableCell>
                <TableCell>
                  <div className="flex items-center gap-1">
                    {position.pnl >= 0 ? (
                      <TrendingUp className="h-4 w-4 text-success" />
                    ) : (
                      <TrendingDown className="h-4 w-4 text-danger" />
                    )}
                    <span className={cn(
                      'font-medium tabular-nums',
                      position.pnl >= 0 ? 'text-success' : 'text-danger'
                    )}>
                      {formatCurrency(position.pnl)} ({formatPercent(position.pnl_pct)})
                    </span>
                  </div>
                </TableCell>
                <TableCell>{getCloseReasonBadge(position.close_reason || '')}</TableCell>
                <TableCell className="text-foreground-muted">
                  {formatDate(position.closed_at || '', 'MMM d, HH:mm')}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
