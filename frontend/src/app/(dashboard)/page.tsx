'use client';

import { useBotsPolling, usePositionsPolling } from '@/lib/hooks';
import {
  PortfolioCard,
  StatsGrid,
  ActiveBotsList,
  RecentActivity,
} from '@/components/dashboard';
import { EquityCurve } from '@/components/charts';

export default function DashboardPage() {
  const { data: bots, isLoading: botsLoading } = useBotsPolling();
  const { data: positions, isLoading: positionsLoading } = usePositionsPolling({ status: 'open' });

  const isLoading = botsLoading || positionsLoading;

  // Calculate aggregate stats from bots
  const totalBots = bots?.length || 0;
  const activeBots = bots?.filter((b) => b.is_active).length || 0;
  const totalCapital = bots?.reduce(
    (sum, b) => sum + parseFloat(b.current_capital || '0'),
    0
  ) || 0;
  const totalPnL = bots?.reduce(
    (sum, b) => sum + parseFloat(b.pnl || '0'),
    0
  ) || 0;
  const totalInitialCapital = bots?.reduce(
    (sum, b) => sum + parseFloat(b.initial_capital || '0'),
    0
  ) || 0;
  const pnlPercent = totalInitialCapital > 0
    ? (totalPnL / totalInitialCapital) * 100
    : 0;

  // Calculate position stats
  const openPositions = positions?.length || 0;
  const winningPositions = positions?.filter((p) => parseFloat(p.unrealized_pnl || '0') > 0).length || 0;
  const winRate = openPositions > 0 ? (winningPositions / openPositions) * 100 : 0;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
        <p className="text-foreground-muted">
          Overview of your trading performance
        </p>
      </div>

      {/* Portfolio Overview */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-1">
          <PortfolioCard
            totalValue={totalCapital}
            totalPnL={totalPnL}
            pnlPercent={pnlPercent}
            change24h={1.25}
            isLoading={isLoading}
          />
        </div>
        <div className="lg:col-span-2">
          <EquityCurve isLoading={isLoading} height={200} />
        </div>
      </div>

      {/* Stats Grid */}
      <StatsGrid
        totalBots={totalBots}
        activeBots={activeBots}
        winRate={winRate}
        openPositions={openPositions}
        totalTrades={0}
        avgReturn={pnlPercent}
        isLoading={isLoading}
      />

      {/* Active Bots & Activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ActiveBotsList bots={bots} isLoading={isLoading} />
        <RecentActivity isLoading={isLoading} />
      </div>
    </div>
  );
}
