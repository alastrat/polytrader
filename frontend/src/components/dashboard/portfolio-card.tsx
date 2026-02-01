'use client';

import { TrendingUp, TrendingDown, Wallet, DollarSign } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';

interface PortfolioCardProps {
  totalValue?: number;
  totalPnL?: number;
  pnlPercent?: number;
  change24h?: number;
  isLoading?: boolean;
}

export function PortfolioCard({
  totalValue = 0,
  totalPnL = 0,
  pnlPercent = 0,
  change24h = 0,
  isLoading = false,
}: PortfolioCardProps) {
  const isPositive = totalPnL >= 0;
  const is24hPositive = change24h >= 0;

  if (isLoading) {
    return (
      <Card className="bg-gradient-to-br from-background-secondary to-background-tertiary">
        <CardHeader>
          <Skeleton className="h-5 w-32" />
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-10 w-48" />
          <div className="flex gap-6">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-6 w-24" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="bg-gradient-to-br from-background-secondary to-background-tertiary border-border/50">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-lg font-medium text-foreground-muted">
          Portfolio Value
        </CardTitle>
        <div className="p-2 rounded-lg bg-accent-muted">
          <Wallet className="h-5 w-5 text-accent" />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div>
          <p className="text-3xl font-bold text-foreground tabular-nums">
            {formatCurrency(totalValue)}
          </p>
        </div>

        <div className="flex flex-wrap gap-4">
          {/* Total P&L */}
          <div className="flex items-center gap-2">
            <div
              className={cn(
                'p-1.5 rounded',
                isPositive ? 'bg-success-muted' : 'bg-danger-muted'
              )}
            >
              {isPositive ? (
                <TrendingUp className="h-4 w-4 text-success" />
              ) : (
                <TrendingDown className="h-4 w-4 text-danger" />
              )}
            </div>
            <div>
              <p className="text-xs text-foreground-muted">Total P&L</p>
              <p
                className={cn(
                  'text-sm font-semibold tabular-nums',
                  isPositive ? 'text-success' : 'text-danger'
                )}
              >
                {formatCurrency(totalPnL)} ({formatPercent(pnlPercent)})
              </p>
            </div>
          </div>

          {/* 24h Change */}
          <div className="flex items-center gap-2">
            <div
              className={cn(
                'p-1.5 rounded',
                is24hPositive ? 'bg-success-muted' : 'bg-danger-muted'
              )}
            >
              <DollarSign
                className={cn(
                  'h-4 w-4',
                  is24hPositive ? 'text-success' : 'text-danger'
                )}
              />
            </div>
            <div>
              <p className="text-xs text-foreground-muted">24h Change</p>
              <p
                className={cn(
                  'text-sm font-semibold tabular-nums',
                  is24hPositive ? 'text-success' : 'text-danger'
                )}
              >
                {formatPercent(change24h)}
              </p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
