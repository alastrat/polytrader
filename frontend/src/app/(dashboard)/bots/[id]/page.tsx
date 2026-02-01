'use client';

import Link from 'next/link';
import { ArrowLeft, Settings, TrendingUp, TrendingDown } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { BotControls } from '@/components/bots';
import { EquityCurve } from '@/components/charts';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';
import {
  useBotPolling,
  useStartBot,
  useStopBot,
  usePauseBot,
} from '@/lib/hooks';

interface BotDetailPageProps {
  params: { id: string };
}

export default function BotDetailPage({ params }: BotDetailPageProps) {
  const { id } = params;
  const { data: bot, isLoading } = useBotPolling(id);
  const startBot = useStartBot();
  const stopBot = useStopBot();
  const pauseBot = usePauseBot();

  const handleStart = async () => {
    try {
      await startBot.mutateAsync(id);
      toast.success('Bot started successfully');
    } catch (error) {
      toast.error('Failed to start bot');
    }
  };

  const handleStop = async () => {
    try {
      await stopBot.mutateAsync(id);
      toast.success('Bot stopped successfully');
    } catch (error) {
      toast.error('Failed to stop bot');
    }
  };

  const handlePause = async () => {
    try {
      await pauseBot.mutateAsync(id);
      toast.success('Bot paused');
    } catch (error) {
      toast.error('Failed to pause bot');
    }
  };

  if (isLoading || !bot) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-12 w-full" />
        <div className="grid gap-4 md:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-80" />
      </div>
    );
  }

  const pnl = parseFloat(bot.pnl);
  const pnlPct = parseFloat(bot.pnl_pct);
  const isPositive = pnl >= 0;
  const capital = parseFloat(bot.current_capital);
  const initialCapital = parseFloat(bot.initial_capital);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link href="/bots">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-foreground">{bot.name}</h1>
            <p className="text-foreground-muted">
              Created {new Date(bot.created_at || '').toLocaleDateString()}
            </p>
          </div>
        </div>
        <Button variant="outline" asChild>
          <Link href={`/bots/${id}/settings`}>
            <Settings className="mr-2 h-4 w-4" />
            Settings
          </Link>
        </Button>
      </div>

      {/* Controls */}
      <Card>
        <CardContent className="py-4">
          <BotControls
            bot={bot}
            onStart={handleStart}
            onStop={handleStop}
            onPause={handlePause}
            isStarting={startBot.isPending}
            isStopping={stopBot.isPending}
            isPausing={pauseBot.isPending}
          />
        </CardContent>
      </Card>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Current Capital
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">
              {formatCurrency(capital)}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Initial Capital
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums text-foreground-muted">
              {formatCurrency(initialCapital)}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total P&L
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {isPositive ? (
                <TrendingUp className="h-5 w-5 text-success" />
              ) : (
                <TrendingDown className="h-5 w-5 text-danger" />
              )}
              <p
                className={cn(
                  'text-2xl font-bold tabular-nums',
                  isPositive ? 'text-success' : 'text-danger'
                )}
              >
                {formatCurrency(pnl)}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Return
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p
              className={cn(
                'text-2xl font-bold tabular-nums',
                isPositive ? 'text-success' : 'text-danger'
              )}
            >
              {formatPercent(pnlPct)}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="performance">
        <TabsList>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="strategies">Strategies</TabsTrigger>
          <TabsTrigger value="positions">Positions</TabsTrigger>
          <TabsTrigger value="orders">Orders</TabsTrigger>
        </TabsList>

        <TabsContent value="performance" className="mt-6">
          <EquityCurve title="Equity Curve" height={400} />
        </TabsContent>

        <TabsContent value="strategies" className="mt-6">
          <Card>
            <CardHeader>
              <CardTitle>Strategies</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-foreground-muted text-center py-8">
                No strategies configured.{' '}
                <Link href={`/bots/${id}/strategies/new`} className="text-accent hover:underline">
                  Add a strategy
                </Link>
              </p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="positions" className="mt-6">
          <Card>
            <CardHeader>
              <CardTitle>Open Positions</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-foreground-muted text-center py-8">
                No open positions
              </p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="orders" className="mt-6">
          <Card>
            <CardHeader>
              <CardTitle>Recent Orders</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-foreground-muted text-center py-8">
                No orders yet
              </p>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
