'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Plus, Bot as BotIcon, Grid, List } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import { BotCard } from '@/components/bots';
import {
  useBotsPolling,
  useStartBot,
  useStopBot,
  usePauseBot,
  useDeleteBot,
} from '@/lib/hooks';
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

export default function BotsPage() {
  const { data: bots, isLoading } = useBotsPolling();
  const startBot = useStartBot();
  const stopBot = useStopBot();
  const pauseBot = usePauseBot();
  const deleteBot = useDeleteBot();

  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [view, setView] = useState<'grid' | 'list'>('grid');

  const handleStart = async (id: string) => {
    try {
      await startBot.mutateAsync(id);
      toast.success('Bot started successfully');
    } catch (error) {
      toast.error('Failed to start bot');
    }
  };

  const handleStop = async (id: string) => {
    try {
      await stopBot.mutateAsync(id);
      toast.success('Bot stopped successfully');
    } catch (error) {
      toast.error('Failed to stop bot');
    }
  };

  const handlePause = async (id: string) => {
    try {
      await pauseBot.mutateAsync(id);
      toast.success('Bot paused');
    } catch (error) {
      toast.error('Failed to pause bot');
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await deleteBot.mutateAsync(deleteId);
      toast.success('Bot deleted successfully');
      setDeleteId(null);
    } catch (error) {
      toast.error('Failed to delete bot');
    }
  };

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
          <h1 className="text-2xl font-bold text-foreground">Bots</h1>
          <p className="text-foreground-muted">
            Manage your trading bots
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
            <Link href="/bots/new">
              <Plus className="mr-2 h-4 w-4" />
              New Bot
            </Link>
          </Button>
        </div>
      </div>

      {/* Bots Grid/List */}
      {!bots || bots.length === 0 ? (
        <div className="text-center py-16">
          <BotIcon className="h-16 w-16 mx-auto text-foreground-muted mb-4" />
          <h2 className="text-xl font-semibold mb-2">No bots yet</h2>
          <p className="text-foreground-muted mb-6">
            Create your first trading bot to get started
          </p>
          <Button asChild>
            <Link href="/bots/new">
              <Plus className="mr-2 h-4 w-4" />
              Create Bot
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
          {bots.map((bot) => (
            <BotCard
              key={bot.id}
              bot={bot}
              onStart={handleStart}
              onStop={handleStop}
              onPause={handlePause}
              onDelete={setDeleteId}
              isStarting={startBot.isPending && startBot.variables === bot.id}
              isStopping={stopBot.isPending && stopBot.variables === bot.id}
            />
          ))}
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Bot</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this bot? This action cannot be
              undone. All associated data including positions and orders will be
              permanently deleted.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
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
