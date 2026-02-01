'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  TrendingUp,
  TrendingDown,
  Filter,
  Download,
  Calendar,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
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
import { Skeleton } from '@/components/ui/skeleton';
import { useBots, useTrades } from '@/lib/hooks';
import { formatCurrency, formatPercent, formatDate, cn } from '@/lib/utils';

export default function TradesPage() {
  const [filter, setFilter] = useState<string>('all');
  const [dateRange, setDateRange] = useState<string>('30d');

  const { data: bots, isLoading: botsLoading } = useBots();
  const firstBotId = bots?.[0]?.id || '';
  const { data: tradesData, isLoading: tradesLoading } = useTrades(firstBotId, { limit: 100 });

  const isLoading = botsLoading || tradesLoading;
  const trades = tradesData || [];
  const filteredTrades = filter === 'all'
    ? trades
    : filter === 'profit'
      ? trades.filter((t) => parseFloat(t.pnl) >= 0)
      : trades.filter((t) => parseFloat(t.pnl) < 0);

  const totalPnL = trades.reduce((sum, t) => sum + parseFloat(t.pnl), 0);
  const winningTrades = trades.filter((t) => parseFloat(t.pnl) >= 0);
  const losingTrades = trades.filter((t) => parseFloat(t.pnl) < 0);
  const winRate = trades.length > 0 ? (winningTrades.length / trades.length) * 100 : 0;
  const avgWin = winningTrades.length > 0
    ? winningTrades.reduce((sum, t) => sum + parseFloat(t.pnl), 0) / winningTrades.length
    : 0;
  const avgLoss = losingTrades.length > 0
    ? losingTrades.reduce((sum, t) => sum + parseFloat(t.pnl), 0) / losingTrades.length
    : 0;

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[1, 2, 3, 4, 5].map((i) => (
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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Analytics</h1>
          <p className="text-foreground-muted">Detailed trade history and analysis</p>
        </div>
        <Button variant="outline">
          <Download className="mr-2 h-4 w-4" />
          Export CSV
        </Button>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total Trades
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{trades.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total P&L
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
              Avg Win
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-success">{formatCurrency(avgWin)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Avg Loss
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-danger">{formatCurrency(avgLoss)}</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs and Filters */}
      <Tabs defaultValue="trades">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <TabsList>
            <TabsTrigger value="performance" asChild>
              <Link href="/analytics">Performance</Link>
            </TabsTrigger>
            <TabsTrigger value="trades">Trades</TabsTrigger>
            <TabsTrigger value="withdrawals" asChild>
              <Link href="/analytics/withdrawals">Withdrawals</Link>
            </TabsTrigger>
          </TabsList>

          <div className="flex items-center gap-2">
            <Select value={dateRange} onValueChange={setDateRange}>
              <SelectTrigger className="w-32">
                <Calendar className="h-4 w-4 mr-2" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="7d">Last 7 days</SelectItem>
                <SelectItem value="30d">Last 30 days</SelectItem>
                <SelectItem value="90d">Last 90 days</SelectItem>
                <SelectItem value="all">All time</SelectItem>
              </SelectContent>
            </Select>

            <Select value={filter} onValueChange={setFilter}>
              <SelectTrigger className="w-32">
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
        </div>
      </Tabs>

      {/* Table */}
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Market</TableHead>
              <TableHead>Side</TableHead>
              <TableHead>Quantity</TableHead>
              <TableHead>Entry</TableHead>
              <TableHead>Exit</TableHead>
              <TableHead>P&L</TableHead>
              <TableHead>Return</TableHead>
              <TableHead>Duration</TableHead>
              <TableHead>Closed</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredTrades.map((trade) => {
              const pnl = parseFloat(trade.pnl);
              const pnlPct = parseFloat(trade.pnl_pct);
              const openDate = new Date(trade.opened_at);
              const closeDate = new Date(trade.closed_at || '');
              const durationDays = Math.ceil((closeDate.getTime() - openDate.getTime()) / (1000 * 60 * 60 * 24));

              return (
                <TableRow key={trade.id}>
                  <TableCell className="font-medium">{trade.market_id}</TableCell>
                  <TableCell>
                    <Badge variant={trade.side === 'buy' ? 'success' : 'destructive'}>
                      {trade.side.toUpperCase()}
                    </Badge>
                  </TableCell>
                  <TableCell className="tabular-nums">{trade.quantity}</TableCell>
                  <TableCell className="tabular-nums">${trade.entry_price}</TableCell>
                  <TableCell className="tabular-nums">${trade.exit_price}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1">
                      {pnl >= 0 ? (
                        <TrendingUp className="h-4 w-4 text-success" />
                      ) : (
                        <TrendingDown className="h-4 w-4 text-danger" />
                      )}
                      <span className={cn('font-medium tabular-nums', pnl >= 0 ? 'text-success' : 'text-danger')}>
                        {formatCurrency(pnl)}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell className={cn('tabular-nums', pnlPct >= 0 ? 'text-success' : 'text-danger')}>
                    {formatPercent(pnlPct)}
                  </TableCell>
                  <TableCell className="text-foreground-muted">
                    {durationDays}d
                  </TableCell>
                  <TableCell className="text-foreground-muted">
                    {formatDate(trade.closed_at || '', 'MMM d')}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
