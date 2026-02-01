'use client';

import Link from 'next/link';
import {
  BrainCircuit,
  TrendingUp,
  BarChart2,
  MessageSquare,
  GitBranch,
  MoreVertical,
  Settings,
  Trash2,
  ToggleLeft,
  ToggleRight,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Switch } from '@/components/ui/switch';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { cn } from '@/lib/utils';
import type { Strategy, StrategyType } from '@/types';

const strategyIcons: Record<StrategyType, typeof BrainCircuit> = {
  momentum: TrendingUp,
  mean_reversion: BarChart2,
  sentiment: MessageSquare,
  arbitrage: GitBranch,
};

const strategyColors: Record<StrategyType, string> = {
  momentum: 'text-accent',
  mean_reversion: 'text-success',
  sentiment: 'text-blue-400',
  arbitrage: 'text-purple-400',
};

interface StrategyCardProps {
  strategy: Strategy;
  onToggle?: (id: string, isActive: boolean) => void;
  onDelete?: (id: string) => void;
}

export function StrategyCard({ strategy, onToggle, onDelete }: StrategyCardProps) {
  const Icon = strategyIcons[strategy.type] || BrainCircuit;
  const color = strategyColors[strategy.type] || 'text-foreground';
  const allocation = parseFloat(strategy.allocation_pct);
  const score = parseFloat(strategy.performance_score);

  return (
    <Card className="hover:border-border-light transition-colors">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className={cn('p-2 rounded-lg bg-background-tertiary', color)}>
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <Link
                href={`/strategies/${strategy.id}`}
                className="font-semibold text-foreground hover:text-accent transition-colors"
              >
                {strategy.name}
              </Link>
              <p className="text-sm text-foreground-muted capitalize">
                {strategy.type.replace('_', ' ')}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Switch
              checked={strategy.is_active}
              onCheckedChange={(checked) => onToggle?.(strategy.id, checked)}
            />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon-sm">
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem asChild>
                  <Link href={`/strategies/${strategy.id}`}>
                    <Settings className="mr-2 h-4 w-4" />
                    Settings
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => onDelete?.(strategy.id)}
                  className="text-danger"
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
            <p className="text-sm text-foreground-muted">Allocation</p>
            <p className="text-lg font-semibold tabular-nums">{allocation}%</p>
          </div>
          <div>
            <p className="text-sm text-foreground-muted">Performance</p>
            <p
              className={cn(
                'text-lg font-semibold tabular-nums',
                score >= 0 ? 'text-success' : 'text-danger'
              )}
            >
              {score >= 0 ? '+' : ''}{score.toFixed(2)}
            </p>
          </div>
        </div>

        <div>
          <div className="flex justify-between text-sm mb-2">
            <span className="text-foreground-muted">Allocation</span>
            <span className="font-medium tabular-nums">{allocation}%</span>
          </div>
          <Progress value={allocation} className="h-1.5" />
        </div>

        <Badge variant={strategy.is_active ? 'success' : 'secondary'}>
          {strategy.is_active ? 'Active' : 'Inactive'}
        </Badge>
      </CardContent>
    </Card>
  );
}
