'use client';

import Link from 'next/link';
import { Plus, BrainCircuit } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { StrategyCard } from '@/components/strategies';
import { useStrategies } from '@/lib/hooks';

export default function StrategiesPage() {
  const { data: strategies, isLoading } = useStrategies();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <Skeleton className="h-8 w-32" />
          <Skeleton className="h-10 w-36" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Skeleton key={i} className="h-48" />
          ))}
        </div>
      </div>
    );
  }

  const strategyList = strategies || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Strategies</h1>
          <p className="text-foreground-muted">
            Configure and manage trading strategies
          </p>
        </div>
        <Button asChild>
          <Link href="/strategies/new">
            <Plus className="mr-2 h-4 w-4" />
            New Strategy
          </Link>
        </Button>
      </div>

      {/* Strategy Types Overview */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {['momentum', 'mean_reversion', 'sentiment', 'arbitrage'].map((type) => {
          const count = strategyList.filter((s) => s.type === type).length;
          const active = strategyList.filter((s) => s.type === type && s.is_active).length;
          return (
            <Card key={type}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium capitalize">
                  {type.replace('_', ' ')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold">{count}</p>
                <p className="text-xs text-foreground-muted">{active} active</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Strategies Grid */}
      {strategyList.length === 0 ? (
        <div className="text-center py-16">
          <BrainCircuit className="h-16 w-16 mx-auto text-foreground-muted mb-4" />
          <h2 className="text-xl font-semibold mb-2">No strategies yet</h2>
          <p className="text-foreground-muted mb-6">
            Create your first strategy to start trading
          </p>
          <Button asChild>
            <Link href="/strategies/new">
              <Plus className="mr-2 h-4 w-4" />
              Create Strategy
            </Link>
          </Button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {strategyList.map((strategy) => (
            <StrategyCard key={strategy.id} strategy={strategy} />
          ))}
        </div>
      )}
    </div>
  );
}
