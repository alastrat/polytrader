'use client';

import Link from 'next/link';
import {
  Bot,
  Play,
  Pause,
  Square,
  MoreVertical,
  Settings,
  Trash2,
  ExternalLink,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { formatCurrency, formatPercent, cn } from '@/lib/utils';
import type { Bot as BotType } from '@/types';

interface BotCardProps {
  bot: BotType;
  onStart?: (id: string) => void;
  onStop?: (id: string) => void;
  onPause?: (id: string) => void;
  onDelete?: (id: string) => void;
  isStarting?: boolean;
  isStopping?: boolean;
}

export function BotCard({
  bot,
  onStart,
  onStop,
  onPause,
  onDelete,
  isStarting,
  isStopping,
}: BotCardProps) {
  const pnl = parseFloat(bot.pnl);
  const pnlPct = parseFloat(bot.pnl_pct);
  const isPositive = pnl >= 0;
  const capital = parseFloat(bot.current_capital);
  const initialCapital = parseFloat(bot.initial_capital);
  const progress = initialCapital > 0 ? (capital / initialCapital) * 100 : 100;

  return (
    <Card className="hover:border-border-light transition-colors">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-accent-muted">
              <Bot className="h-5 w-5 text-accent" />
            </div>
            <div>
              <Link
                href={`/bots/${bot.id}`}
                className="font-semibold text-foreground hover:text-accent transition-colors"
              >
                {bot.name}
              </Link>
              <div className="flex items-center gap-2 mt-1">
                <span
                  className={cn(
                    'status-dot',
                    bot.is_active ? 'status-running' : 'status-stopped'
                  )}
                />
                <span className="text-sm text-foreground-muted">
                  {bot.is_active ? 'Running' : 'Stopped'}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Badge variant={bot.mode === 'live' ? 'success' : 'secondary'}>
              {bot.mode}
            </Badge>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon-sm">
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem asChild>
                  <Link href={`/bots/${bot.id}`}>
                    <ExternalLink className="mr-2 h-4 w-4" />
                    View Details
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link href={`/bots/${bot.id}/settings`}>
                    <Settings className="mr-2 h-4 w-4" />
                    Settings
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => onDelete?.(bot.id)}
                  className="text-danger"
                  disabled={bot.is_active}
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-foreground-muted">Current Capital</p>
            <p className="text-lg font-semibold tabular-nums">
              {formatCurrency(capital)}
            </p>
          </div>
          <div>
            <p className="text-sm text-foreground-muted">Initial Capital</p>
            <p className="text-lg font-semibold tabular-nums text-foreground-muted">
              {formatCurrency(initialCapital)}
            </p>
          </div>
        </div>

        <div>
          <div className="flex justify-between text-sm mb-2">
            <span className="text-foreground-muted">Progress</span>
            <span className="font-medium tabular-nums">{progress.toFixed(1)}%</span>
          </div>
          <Progress
            value={Math.min(progress, 200)}
            className="h-2"
            indicatorClassName={progress >= 100 ? 'bg-success' : 'bg-danger'}
          />
        </div>

        <div className="flex justify-between items-center pt-2 border-t border-border">
          <span className="text-sm text-foreground-muted">P&L</span>
          <span
            className={cn(
              'text-lg font-bold tabular-nums',
              isPositive ? 'text-success' : 'text-danger'
            )}
          >
            {formatCurrency(pnl)} ({formatPercent(pnlPct)})
          </span>
        </div>
      </CardContent>

      <CardFooter className="gap-2">
        {bot.is_active ? (
          <>
            <Button
              variant="outline"
              size="sm"
              className="flex-1"
              onClick={() => onPause?.(bot.id)}
            >
              <Pause className="mr-2 h-4 w-4" />
              Pause
            </Button>
            <Button
              variant="destructive"
              size="sm"
              className="flex-1"
              onClick={() => onStop?.(bot.id)}
              loading={isStopping}
            >
              <Square className="mr-2 h-4 w-4" />
              Stop
            </Button>
          </>
        ) : (
          <Button
            variant="success"
            size="sm"
            className="flex-1"
            onClick={() => onStart?.(bot.id)}
            loading={isStarting}
          >
            <Play className="mr-2 h-4 w-4" />
            Start
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
