'use client';

import Link from 'next/link';
import { Bot, Play, Pause, Square, ChevronRight } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Progress } from '@/components/ui/progress';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';
import type { Bot as BotType } from '@/types';

interface BotMiniCardProps {
  bot: BotType;
}

function BotMiniCard({ bot }: BotMiniCardProps) {
  const pnl = parseFloat(bot.pnl);
  const pnlPct = parseFloat(bot.pnl_pct);
  const isPositive = pnl >= 0;
  const capital = parseFloat(bot.current_capital);
  const initialCapital = parseFloat(bot.initial_capital);
  const progress = initialCapital > 0 ? (capital / initialCapital) * 100 : 100;

  return (
    <Link href={`/bots/${bot.id}`}>
      <div className="group p-4 rounded-lg border border-border bg-background-tertiary/30 hover:bg-background-tertiary hover:border-border-light transition-all cursor-pointer">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-background-secondary">
              <Bot className="h-4 w-4 text-accent" />
            </div>
            <div>
              <p className="font-medium text-foreground">{bot.name}</p>
              <div className="flex items-center gap-2 mt-0.5">
                <span
                  className={cn(
                    'status-dot',
                    bot.is_active ? 'status-running' : 'status-stopped'
                  )}
                />
                <span className="text-xs text-foreground-muted">
                  {bot.is_active ? 'Running' : 'Stopped'}
                </span>
              </div>
            </div>
          </div>
          <Badge variant={bot.mode === 'live' ? 'success' : 'secondary'}>
            {bot.mode}
          </Badge>
        </div>

        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-foreground-muted">Capital</span>
            <span className="font-medium tabular-nums">{formatCurrency(capital)}</span>
          </div>

          <Progress value={Math.min(progress, 150)} className="h-1.5" />

          <div className="flex justify-between text-sm">
            <span className="text-foreground-muted">P&L</span>
            <span
              className={cn(
                'font-medium tabular-nums',
                isPositive ? 'text-success' : 'text-danger'
              )}
            >
              {formatCurrency(pnl)} ({formatPercent(pnlPct)})
            </span>
          </div>
        </div>

        <div className="mt-3 flex justify-end">
          <ChevronRight className="h-4 w-4 text-foreground-muted group-hover:text-accent transition-colors" />
        </div>
      </div>
    </Link>
  );
}

interface ActiveBotsListProps {
  bots?: BotType[];
  isLoading?: boolean;
}

export function ActiveBotsList({ bots = [], isLoading = false }: ActiveBotsListProps) {
  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Active Bots</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2">
            {[1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-36" />
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  const activeBots = bots.filter((bot) => bot.is_active);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="text-lg">Active Bots</CardTitle>
        <Button variant="ghost" size="sm" asChild>
          <Link href="/bots">
            View All
            <ChevronRight className="ml-1 h-4 w-4" />
          </Link>
        </Button>
      </CardHeader>
      <CardContent>
        {activeBots.length === 0 ? (
          <div className="text-center py-8">
            <Bot className="h-12 w-12 mx-auto text-foreground-muted mb-3" />
            <p className="text-foreground-muted">No active bots</p>
            <Button variant="outline" className="mt-4" asChild>
              <Link href="/bots/new">Create a Bot</Link>
            </Button>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {activeBots.slice(0, 4).map((bot) => (
              <BotMiniCard key={bot.id} bot={bot} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
