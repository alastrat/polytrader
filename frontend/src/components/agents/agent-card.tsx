'use client';

import Link from 'next/link';
import {
  Brain,
  Play,
  Square,
  MoreVertical,
  Settings,
  Trash2,
  ExternalLink,
  MessageSquare,
  RefreshCw,
  Calendar,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { cn } from '@/lib/utils';
import type { Agent, SchedulerStatus } from '@/types';

interface AgentCardProps {
  agent: Agent;
  schedulerStatus?: SchedulerStatus | null;
  onStartScheduler?: (id: string) => void;
  onStopScheduler?: (id: string) => void;
  onRunCycle?: (id: string) => void;
  onDelete?: (id: string) => void;
  isRunningCycle?: boolean;
  isStartingScheduler?: boolean;
}

const personalityColors: Record<string, string> = {
  superforecaster: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  aggressive: 'bg-red-500/10 text-red-500 border-red-500/20',
  conservative: 'bg-green-500/10 text-green-500 border-green-500/20',
  contrarian: 'bg-purple-500/10 text-purple-500 border-purple-500/20',
};

const personalityDescriptions: Record<string, string> = {
  superforecaster: 'Systematic probabilistic reasoning',
  aggressive: 'High conviction, larger positions',
  conservative: 'Risk-averse, smaller positions',
  contrarian: 'Fades crowd sentiment',
};

export function AgentCard({
  agent,
  schedulerStatus,
  onStartScheduler,
  onStopScheduler,
  onRunCycle,
  onDelete,
  isRunningCycle,
  isStartingScheduler,
}: AgentCardProps) {
  const isScheduled = !!schedulerStatus;

  return (
    <Card className="hover:border-border-light transition-colors">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-accent-muted">
              <Brain className="h-5 w-5 text-accent" />
            </div>
            <div>
              <Link
                href={`/agents/${agent.id}`}
                className="font-semibold text-foreground hover:text-accent transition-colors"
              >
                {agent.name}
              </Link>
              <div className="flex items-center gap-2 mt-1">
                <span
                  className={cn(
                    'status-dot',
                    agent.is_active ? 'status-running' : 'status-stopped'
                  )}
                />
                <span className="text-sm text-foreground-muted">
                  {agent.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Badge
              variant="outline"
              className={cn('capitalize', personalityColors[agent.personality])}
            >
              {agent.personality}
            </Badge>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon-sm">
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem asChild>
                  <Link href={`/agents/${agent.id}`}>
                    <ExternalLink className="mr-2 h-4 w-4" />
                    View Details
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link href={`/agents/${agent.id}/chat`}>
                    <MessageSquare className="mr-2 h-4 w-4" />
                    Chat
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link href={`/agents/${agent.id}/settings`}>
                    <Settings className="mr-2 h-4 w-4" />
                    Settings
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => onDelete?.(agent.id)}
                  className="text-danger"
                  disabled={agent.is_active}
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
        <div className="text-sm text-foreground-muted">
          {personalityDescriptions[agent.personality]}
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-foreground-muted">Provider</p>
            <p className="font-medium">{agent.llm_provider}</p>
          </div>
          <div>
            <p className="text-sm text-foreground-muted">Model</p>
            <p className="font-medium text-sm truncate">{agent.llm_model}</p>
          </div>
        </div>

        {isScheduled && schedulerStatus && (
          <div className="p-3 rounded-lg bg-background-secondary border border-border">
            <div className="flex items-center gap-2 mb-2">
              <Calendar className="h-4 w-4 text-accent" />
              <span className="text-sm font-medium">Automated Trading</span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs text-foreground-muted">
              <div>
                Cycles: <span className="text-foreground">{schedulerStatus.cycles_completed}</span>
              </div>
              <div>
                Interval: <span className="text-foreground">{schedulerStatus.trade_interval}h</span>
              </div>
            </div>
          </div>
        )}
      </CardContent>

      <CardFooter className="gap-2">
        {isScheduled ? (
          <>
            <Button
              variant="outline"
              size="sm"
              className="flex-1"
              onClick={() => onRunCycle?.(agent.id)}
              loading={isRunningCycle}
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Run Now
            </Button>
            <Button
              variant="destructive"
              size="sm"
              className="flex-1"
              onClick={() => onStopScheduler?.(agent.id)}
            >
              <Square className="mr-2 h-4 w-4" />
              Stop
            </Button>
          </>
        ) : (
          <>
            <Button
              variant="outline"
              size="sm"
              className="flex-1"
              onClick={() => onRunCycle?.(agent.id)}
              loading={isRunningCycle}
              disabled={!agent.is_active}
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Run Cycle
            </Button>
            <Button
              variant="success"
              size="sm"
              className="flex-1"
              onClick={() => onStartScheduler?.(agent.id)}
              loading={isStartingScheduler}
              disabled={!agent.is_active}
            >
              <Play className="mr-2 h-4 w-4" />
              Automate
            </Button>
          </>
        )}
      </CardFooter>
    </Card>
  );
}
