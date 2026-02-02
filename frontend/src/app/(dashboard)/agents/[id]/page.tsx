'use client';

import { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  Brain,
  MessageSquare,
  FolderOpen,
  History,
  Settings,
  Play,
  Square,
  RefreshCw,
  Power,
  PowerOff,
} from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import { AgentChat, MemoryViewer, SessionViewer } from '@/components/agents';
import { cn } from '@/lib/utils';
import { agentsApi } from '@/lib/api';
import type { SchedulerStatus } from '@/types';

const personalityColors: Record<string, string> = {
  superforecaster: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  aggressive: 'bg-red-500/10 text-red-500 border-red-500/20',
  conservative: 'bg-green-500/10 text-green-500 border-green-500/20',
  contrarian: 'bg-purple-500/10 text-purple-500 border-purple-500/20',
};

export default function AgentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const agentId = params.id as string;
  const [activeTab, setActiveTab] = useState('chat');

  const { data: agentResponse, isLoading } = useQuery({
    queryKey: ['agent', agentId],
    queryFn: () => agentsApi.get(agentId),
    refetchInterval: 5000,
  });

  const { data: schedulerResponse } = useQuery({
    queryKey: ['agent-scheduler', agentId],
    queryFn: () => agentsApi.getSchedulerStatus(agentId),
    refetchInterval: 5000,
  });

  const { data: statusResponse } = useQuery({
    queryKey: ['agent-status', agentId],
    queryFn: () => agentsApi.getStatus(agentId),
    refetchInterval: 5000,
  });

  const agent = agentResponse;
  const schedulerStatus = schedulerResponse as SchedulerStatus | null;
  const status = statusResponse;

  const activateMutation = useMutation({
    mutationFn: () => agentsApi.update(agentId, { is_active: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] });
      toast.success('Agent activated');
    },
    onError: () => {
      toast.error('Failed to activate agent');
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: () => agentsApi.update(agentId, { is_active: false }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] });
      toast.success('Agent deactivated');
    },
    onError: () => {
      toast.error('Failed to deactivate agent');
    },
  });

  const startSchedulerMutation = useMutation({
    mutationFn: () => agentsApi.startScheduler(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent-scheduler', agentId] });
      toast.success('Automated trading started');
    },
    onError: () => {
      toast.error('Failed to start automated trading');
    },
  });

  const stopSchedulerMutation = useMutation({
    mutationFn: () => agentsApi.stopScheduler(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent-scheduler', agentId] });
      toast.success('Automated trading stopped');
    },
    onError: () => {
      toast.error('Failed to stop automated trading');
    },
  });

  const runCycleMutation = useMutation({
    mutationFn: () => agentsApi.runTradeCycle(agentId),
    onSuccess: (result) => {
      if (result.trades_executed > 0) {
        toast.success(`Executed ${result.trades_executed} trade(s)`);
      } else {
        toast.info('Cycle completed - no trades');
      }
    },
    onError: () => {
      toast.error('Failed to run trade cycle');
    },
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48" />
        <Skeleton className="h-[600px]" />
      </div>
    );
  }

  if (!agent) {
    return (
      <div className="text-center py-16">
        <p className="text-foreground-muted mb-4">Agent not found</p>
        <Button asChild>
          <Link href="/agents">Back to Agents</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link href="/agents">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-accent-muted">
              <Brain className="h-6 w-6 text-accent" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-foreground">{agent.name}</h1>
              <div className="flex items-center gap-2 mt-1">
                <span
                  className={cn(
                    'status-dot',
                    agent.is_active ? 'status-running' : 'status-stopped'
                  )}
                />
                <span className="text-foreground-muted">
                  {agent.is_active ? 'Active' : 'Inactive'}
                </span>
                <Badge
                  variant="outline"
                  className={cn('capitalize ml-2', personalityColors[agent.personality])}
                >
                  {agent.personality}
                </Badge>
              </div>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {agent.is_active ? (
            <Button
              variant="outline"
              onClick={() => deactivateMutation.mutate()}
              loading={deactivateMutation.isPending}
            >
              <PowerOff className="mr-2 h-4 w-4" />
              Deactivate
            </Button>
          ) : (
            <Button
              variant="success"
              onClick={() => activateMutation.mutate()}
              loading={activateMutation.isPending}
            >
              <Power className="mr-2 h-4 w-4" />
              Activate
            </Button>
          )}
          <Button variant="outline" asChild>
            <Link href={`/agents/${agentId}/settings`}>
              <Settings className="mr-2 h-4 w-4" />
              Settings
            </Link>
          </Button>
        </div>
      </div>

      {/* Status Cards */}
      <div className="grid grid-cols-4 gap-4">
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-foreground-muted">Provider</div>
            <div className="text-lg font-semibold">{agent.llm_provider}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-foreground-muted">Model</div>
            <div className="text-lg font-semibold truncate">{agent.llm_model}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-foreground-muted">Queue Status</div>
            <div className="text-lg font-semibold">
              {status?.queue_length || 0} pending
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-foreground-muted">Scheduler</div>
            <div className="flex items-center gap-2">
              {schedulerStatus ? (
                <>
                  <span className="text-lg font-semibold text-success">Running</span>
                  <Badge variant="secondary">{schedulerStatus.cycles_completed} cycles</Badge>
                </>
              ) : (
                <span className="text-lg font-semibold text-foreground-muted">Off</span>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="flex gap-2">
        <Button
          variant="outline"
          onClick={() => runCycleMutation.mutate()}
          disabled={!agent.is_active || runCycleMutation.isPending}
          loading={runCycleMutation.isPending}
        >
          <RefreshCw className="mr-2 h-4 w-4" />
          Run Trade Cycle
        </Button>
        {schedulerStatus ? (
          <Button
            variant="destructive"
            onClick={() => stopSchedulerMutation.mutate()}
            loading={stopSchedulerMutation.isPending}
          >
            <Square className="mr-2 h-4 w-4" />
            Stop Automation
          </Button>
        ) : (
          <Button
            variant="success"
            onClick={() => startSchedulerMutation.mutate()}
            disabled={!agent.is_active}
            loading={startSchedulerMutation.isPending}
          >
            <Play className="mr-2 h-4 w-4" />
            Start Automation
          </Button>
        )}
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="chat">
            <MessageSquare className="mr-2 h-4 w-4" />
            Chat
          </TabsTrigger>
          <TabsTrigger value="memory">
            <FolderOpen className="mr-2 h-4 w-4" />
            Memory
          </TabsTrigger>
          <TabsTrigger value="sessions">
            <History className="mr-2 h-4 w-4" />
            Sessions
          </TabsTrigger>
        </TabsList>

        <TabsContent value="chat" className="mt-4">
          <AgentChat agent={agent} sessionId={agent.current_session_id} />
        </TabsContent>

        <TabsContent value="memory" className="mt-4">
          <MemoryViewer agentId={agentId} />
        </TabsContent>

        <TabsContent value="sessions" className="mt-4">
          <SessionViewer agentId={agentId} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
