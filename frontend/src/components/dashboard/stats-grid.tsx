'use client';

import {
  Bot,
  Zap,
  Target,
  Layers,
  TrendingUp,
  BarChart3,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { formatNumber, formatPercent, cn } from '@/lib/utils';

interface StatItemProps {
  title: string;
  value: string | number;
  icon: React.ComponentType<{ className?: string }>;
  change?: number;
  suffix?: string;
  isLoading?: boolean;
}

function StatItem({
  title,
  value,
  icon: Icon,
  change,
  suffix,
  isLoading,
}: StatItemProps) {
  if (isLoading) {
    return (
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <Skeleton className="h-10 w-10 rounded-lg" />
            <Skeleton className="h-4 w-16" />
          </div>
          <div className="mt-3">
            <Skeleton className="h-7 w-20" />
            <Skeleton className="h-4 w-24 mt-1" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="hover:border-border-light transition-colors">
      <CardContent className="pt-6">
        <div className="flex items-center justify-between">
          <div className="p-2 rounded-lg bg-background-tertiary">
            <Icon className="h-5 w-5 text-accent" />
          </div>
          {change !== undefined && (
            <span
              className={cn(
                'text-xs font-medium',
                change >= 0 ? 'text-success' : 'text-danger'
              )}
            >
              {formatPercent(change)}
            </span>
          )}
        </div>
        <div className="mt-3">
          <p className="text-2xl font-bold text-foreground tabular-nums">
            {value}
            {suffix && <span className="text-sm font-normal text-foreground-muted ml-1">{suffix}</span>}
          </p>
          <p className="text-sm text-foreground-muted">{title}</p>
        </div>
      </CardContent>
    </Card>
  );
}

interface StatsGridProps {
  totalBots?: number;
  activeBots?: number;
  winRate?: number;
  openPositions?: number;
  totalTrades?: number;
  avgReturn?: number;
  isLoading?: boolean;
}

export function StatsGrid({
  totalBots = 0,
  activeBots = 0,
  winRate = 0,
  openPositions = 0,
  totalTrades = 0,
  avgReturn = 0,
  isLoading = false,
}: StatsGridProps) {
  const stats: StatItemProps[] = [
    {
      title: 'Total Bots',
      value: totalBots,
      icon: Bot,
      isLoading,
    },
    {
      title: 'Active Bots',
      value: activeBots,
      icon: Zap,
      isLoading,
    },
    {
      title: 'Win Rate',
      value: `${winRate.toFixed(1)}%`,
      icon: Target,
      change: 2.5,
      isLoading,
    },
    {
      title: 'Open Positions',
      value: openPositions,
      icon: Layers,
      isLoading,
    },
    {
      title: 'Total Trades',
      value: formatNumber(totalTrades),
      icon: BarChart3,
      isLoading,
    },
    {
      title: 'Avg Return',
      value: `${avgReturn.toFixed(2)}%`,
      icon: TrendingUp,
      change: avgReturn,
      isLoading,
    },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {stats.map((stat) => (
        <StatItem key={stat.title} {...stat} />
      ))}
    </div>
  );
}
