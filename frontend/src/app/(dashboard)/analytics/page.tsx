'use client';

import Link from 'next/link';
import {
  TrendingUp,
  TrendingDown,
  Target,
  Activity,
  DollarSign,
} from 'lucide-react';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import { EquityCurve } from '@/components/charts';
import { useBots, usePerformance } from '@/lib/hooks';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';

function StatCard({
  title,
  value,
  icon: Icon,
  trend,
  trendValue,
}: {
  title: string;
  value: string;
  icon: typeof TrendingUp;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-foreground-muted">
          {title}
        </CardTitle>
        <Icon className="h-4 w-4 text-foreground-muted" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {trendValue && (
          <p
            className={cn(
              'text-xs mt-1',
              trend === 'up' && 'text-success',
              trend === 'down' && 'text-danger',
              trend === 'neutral' && 'text-foreground-muted'
            )}
          >
            {trendValue}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export default function AnalyticsPage() {
  const { data: bots, isLoading: botsLoading } = useBots();
  const firstBotId = bots?.[0]?.id || '';
  const { data: performance, isLoading: perfLoading } = usePerformance(firstBotId);

  const isLoading = botsLoading || perfLoading;

  // Default stats when no data
  const allTimeStats = performance?.all_time_stats;
  const stats = {
    totalPnL: performance?.total_pnl ? parseFloat(performance.total_pnl) : 0,
    totalReturn: performance?.total_return_pct ? parseFloat(performance.total_return_pct) : 0,
    winRate: allTimeStats?.win_rate || 0,
    sharpeRatio: allTimeStats?.sharpe_ratio || 0,
    maxDrawdown: allTimeStats?.max_drawdown ? parseFloat(allTimeStats.max_drawdown) : 0,
    avgWin: allTimeStats?.avg_win ? parseFloat(allTimeStats.avg_win) : 0,
    avgLoss: allTimeStats?.avg_loss ? parseFloat(allTimeStats.avg_loss) : 0,
    totalTrades: allTimeStats?.total_trades || 0,
    profitFactor: allTimeStats?.profit_factor || 0,
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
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
        <h1 className="text-2xl font-bold text-foreground">Analytics</h1>
        <p className="text-foreground-muted">
          Track your trading performance and metrics
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total P&L"
          value={formatCurrency(stats.totalPnL)}
          icon={DollarSign}
          trend={stats.totalPnL >= 0 ? 'up' : 'down'}
          trendValue={formatPercent(stats.totalReturn)}
        />
        <StatCard
          title="Win Rate"
          value={`${stats.winRate}%`}
          icon={Target}
          trend="up"
          trendValue="+2.3% from last week"
        />
        <StatCard
          title="Sharpe Ratio"
          value={stats.sharpeRatio.toFixed(2)}
          icon={Activity}
          trend="neutral"
        />
        <StatCard
          title="Max Drawdown"
          value={formatPercent(stats.maxDrawdown)}
          icon={TrendingDown}
          trend="down"
        />
      </div>

      {/* Tabs */}
      <Tabs defaultValue="performance">
        <TabsList>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="trades" asChild>
            <Link href="/analytics/trades">Trades</Link>
          </TabsTrigger>
          <TabsTrigger value="withdrawals" asChild>
            <Link href="/analytics/withdrawals">Withdrawals</Link>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="performance" className="mt-6 space-y-6">
          {/* Equity Curve */}
          <EquityCurve title="Portfolio Value" height={350} />

          {/* Detailed Stats */}
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Trading Statistics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Total Trades</span>
                  <span className="font-medium">{stats.totalTrades}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Win Rate</span>
                  <span className="font-medium text-success">{stats.winRate}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Average Win</span>
                  <span className="font-medium text-success">
                    {formatCurrency(stats.avgWin)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Average Loss</span>
                  <span className="font-medium text-danger">
                    {formatCurrency(stats.avgLoss)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Profit Factor</span>
                  <span className="font-medium">{stats.profitFactor.toFixed(2)}</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Risk Metrics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Sharpe Ratio</span>
                  <span className="font-medium">{stats.sharpeRatio.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Max Drawdown</span>
                  <span className="font-medium text-danger">
                    {formatPercent(stats.maxDrawdown)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Total Return</span>
                  <span
                    className={cn(
                      'font-medium',
                      stats.totalReturn >= 0 ? 'text-success' : 'text-danger'
                    )}
                  >
                    {formatPercent(stats.totalReturn)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Risk/Reward</span>
                  <span className="font-medium">
                    {(Math.abs(stats.avgWin) / Math.abs(stats.avgLoss)).toFixed(2)}
                  </span>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
