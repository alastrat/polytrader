'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  ArrowLeft,
  TrendingUp,
  BarChart2,
  MessageSquare,
  GitBranch,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Switch } from '@/components/ui/switch';
import { Skeleton } from '@/components/ui/skeleton';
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
import { StrategyForm } from '@/components/strategies';
import { EquityCurve } from '@/components/charts';
import { formatPercent, cn } from '@/lib/utils';
import { useStrategy, useUpdateStrategy, useDeleteStrategy, useToggleStrategy } from '@/lib/hooks';
import type { StrategyType, StrategyCreateInput } from '@/types';

const strategyIcons: Record<StrategyType, typeof TrendingUp> = {
  momentum: TrendingUp,
  mean_reversion: BarChart2,
  sentiment: MessageSquare,
  arbitrage: GitBranch,
};

interface StrategyDetailPageProps {
  params: { id: string };
}

export default function StrategyDetailPage({ params }: StrategyDetailPageProps) {
  const { id } = params;
  const router = useRouter();
  const [activeTab, setActiveTab] = useState('overview');

  const { data: strategy, isLoading } = useStrategy(id);
  const updateStrategy = useUpdateStrategy();
  const deleteStrategy = useDeleteStrategy();
  const toggleStrategy = useToggleStrategy();

  const handleToggle = async (checked: boolean) => {
    try {
      await toggleStrategy.mutateAsync({ id, isActive: checked });
      toast.success(checked ? 'Strategy activated' : 'Strategy deactivated');
    } catch (error) {
      toast.error('Failed to toggle strategy');
    }
  };

  const handleSave = async (data: StrategyCreateInput) => {
    try {
      await updateStrategy.mutateAsync({ id, data });
      toast.success('Strategy updated successfully');
      setActiveTab('overview');
    } catch (error) {
      toast.error('Failed to update strategy');
    }
  };

  const handleDelete = async () => {
    try {
      await deleteStrategy.mutateAsync(id);
      toast.success('Strategy deleted');
      router.push('/strategies');
    } catch (error) {
      toast.error('Failed to delete strategy');
    }
  };

  if (isLoading || !strategy) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  const Icon = strategyIcons[strategy.type as StrategyType] || TrendingUp;
  const score = parseFloat(strategy.performance_score || '0');
  const isPositive = score >= 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link href="/strategies">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-lg bg-accent-muted">
              <Icon className="h-6 w-6 text-accent" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-foreground">{strategy.name}</h1>
              <div className="flex items-center gap-2 mt-1">
                <Badge variant="outline" className="capitalize">
                  {strategy.type.replace('_', ' ')}
                </Badge>
                <Badge variant={strategy.is_active ? 'success' : 'secondary'}>
                  {strategy.is_active ? 'Active' : 'Inactive'}
                </Badge>
              </div>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="text-sm text-foreground-muted">Active</span>
            <Switch checked={strategy.is_active} onCheckedChange={handleToggle} />
          </div>

          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="outline" size="icon">
                <Trash2 className="h-4 w-4 text-danger" />
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Delete Strategy</AlertDialogTitle>
                <AlertDialogDescription>
                  Are you sure you want to delete this strategy? This action cannot be undone.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction onClick={handleDelete} className="bg-danger hover:bg-danger/90">
                  Delete
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Performance Score
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p
              className={cn(
                'text-2xl font-bold tabular-nums',
                isPositive ? 'text-success' : 'text-danger'
              )}
            >
              {isPositive ? '+' : ''}{score.toFixed(2)}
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
            <p className="text-2xl font-bold text-foreground-muted tabular-nums">
              -
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total Trades
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">-</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Allocation
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">{strategy.allocation_pct}%</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="settings">Settings</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="mt-6 space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Parameters */}
            <Card>
              <CardHeader>
                <CardTitle>Parameters</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {Object.entries(strategy.parameters).map(([key, value]) => (
                  <div key={key} className="flex justify-between py-2 border-b border-border last:border-0">
                    <span className="text-foreground-muted capitalize">
                      {key.replace(/_/g, ' ')}
                    </span>
                    <span className="font-medium font-mono">
                      {typeof value === 'number' ? value.toFixed(2) : String(value)}
                    </span>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Quick Stats */}
            <Card>
              <CardHeader>
                <CardTitle>Statistics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-foreground-muted">Total P&L</span>
                  <span className="font-medium text-foreground-muted">-</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-foreground-muted">Sharpe Ratio</span>
                  <span className="font-medium">-</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-foreground-muted">Max Drawdown</span>
                  <span className="font-medium">-</span>
                </div>
                <div className="flex justify-between py-2">
                  <span className="text-foreground-muted">Avg Return</span>
                  <span className="font-medium">-</span>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Chart */}
          <EquityCurve title="Strategy Performance" height={300} />
        </TabsContent>

        <TabsContent value="performance" className="mt-6">
          <EquityCurve title="Equity Curve" height={400} />
        </TabsContent>

        <TabsContent value="settings" className="mt-6">
          <StrategyForm
            onSubmit={handleSave}
            defaultValues={strategy}
            mode="edit"
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
