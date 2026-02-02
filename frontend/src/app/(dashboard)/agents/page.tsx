'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Brain, Grid, List } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import { AgentCard } from '@/components/agents';
import { agentsApi } from '@/lib/api';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import type { Agent, SchedulerStatus } from '@/types';

export default function AgentsPage() {
  const queryClient = useQueryClient();
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [view, setView] = useState<'grid' | 'list'>('grid');

  const { data: agentsResponse, isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: () => agentsApi.list(),
    refetchInterval: 10000, // Poll every 10s
  });

  const { data: schedulersResponse } = useQuery({
    queryKey: ['active-schedulers'],
    queryFn: () => agentsApi.listActiveSchedulers(),
    refetchInterval: 10000,
  });

  const agents = agentsResponse || [];
  const schedulers = schedulersResponse || [];

  // Map scheduler status by agent ID
  const schedulerMap = new Map<string, SchedulerStatus>();
  schedulers.forEach((s: SchedulerStatus) => {
    schedulerMap.set(s.agent_id, s);
  });

  const startSchedulerMutation = useMutation({
    mutationFn: (agentId: string) => agentsApi.startScheduler(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['active-schedulers'] });
      toast.success('Automated trading started');
    },
    onError: () => {
      toast.error('Failed to start automated trading');
    },
  });

  const stopSchedulerMutation = useMutation({
    mutationFn: (agentId: string) => agentsApi.stopScheduler(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['active-schedulers'] });
      toast.success('Automated trading stopped');
    },
    onError: () => {
      toast.error('Failed to stop automated trading');
    },
  });

  const runCycleMutation = useMutation({
    mutationFn: (agentId: string) => agentsApi.runTradeCycle(agentId),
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

  const deleteMutation = useMutation({
    mutationFn: (agentId: string) => agentsApi.delete(agentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] });
      toast.success('Agent deleted');
      setDeleteId(null);
    },
    onError: () => {
      toast.error('Failed to delete agent');
    },
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <Skeleton className="h-8 w-32" />
          <Skeleton className="h-10 w-32" />
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Skeleton key={i} className="h-72" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">AI Agents</h1>
          <p className="text-foreground-muted">
            Manage your autonomous trading agents
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Tabs value={view} onValueChange={(v) => setView(v as 'grid' | 'list')}>
            <TabsList>
              <TabsTrigger value="grid">
                <Grid className="h-4 w-4" />
              </TabsTrigger>
              <TabsTrigger value="list">
                <List className="h-4 w-4" />
              </TabsTrigger>
            </TabsList>
          </Tabs>
          <Button asChild>
            <Link href="/agents/new">
              <Plus className="mr-2 h-4 w-4" />
              New Agent
            </Link>
          </Button>
        </div>
      </div>

      {/* Agents Grid/List */}
      {agents.length === 0 ? (
        <div className="text-center py-16">
          <Brain className="h-16 w-16 mx-auto text-foreground-muted mb-4" />
          <h2 className="text-xl font-semibold mb-2">No agents yet</h2>
          <p className="text-foreground-muted mb-6">
            Create your first AI trading agent to get started
          </p>
          <Button asChild>
            <Link href="/agents/new">
              <Plus className="mr-2 h-4 w-4" />
              Create Agent
            </Link>
          </Button>
        </div>
      ) : (
        <div
          className={
            view === 'grid'
              ? 'grid gap-4 md:grid-cols-2 lg:grid-cols-3'
              : 'space-y-4'
          }
        >
          {agents.map((agent: Agent) => (
            <AgentCard
              key={agent.id}
              agent={agent}
              schedulerStatus={schedulerMap.get(agent.id)}
              onStartScheduler={(id) => startSchedulerMutation.mutate(id)}
              onStopScheduler={(id) => stopSchedulerMutation.mutate(id)}
              onRunCycle={(id) => runCycleMutation.mutate(id)}
              onDelete={setDeleteId}
              isRunningCycle={runCycleMutation.isPending && runCycleMutation.variables === agent.id}
              isStartingScheduler={startSchedulerMutation.isPending && startSchedulerMutation.variables === agent.id}
            />
          ))}
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Agent</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this agent? This action cannot be
              undone. All memory and session history will be permanently deleted.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => deleteId && deleteMutation.mutate(deleteId)}
              className="bg-danger hover:bg-danger/90"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
