'use client';

import { useState, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { StrategyForm } from '@/components/strategies';
import { useBots, useCreateStrategy } from '@/lib/hooks';
import type { StrategyCreateInput } from '@/types';

function NewStrategyContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialBotId = searchParams.get('bot_id') || '';

  const [selectedBotId, setSelectedBotId] = useState(initialBotId);
  const { data: bots, isLoading: botsLoading } = useBots();
  const createStrategy = useCreateStrategy();

  const handleSubmit = async (data: StrategyCreateInput) => {
    if (!selectedBotId) {
      toast.error('Please select a bot first');
      return;
    }

    try {
      await createStrategy.mutateAsync({ botId: selectedBotId, data });
      toast.success('Strategy created successfully');
      router.push('/strategies');
    } catch (error) {
      toast.error('Failed to create strategy');
    }
  };

  if (botsLoading) {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-96" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link href="/strategies">
            <ArrowLeft className="h-5 w-5" />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-foreground">Create Strategy</h1>
          <p className="text-foreground-muted">
            Configure a new trading strategy
          </p>
        </div>
      </div>

      {/* Bot Selector */}
      {!bots || bots.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-foreground-muted mb-4">
              You need to create a bot first before adding strategies.
            </p>
            <Button asChild>
              <Link href="/bots/new">Create Bot</Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Select Bot</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <Label>Bot</Label>
                <Select value={selectedBotId} onValueChange={setSelectedBotId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select a bot for this strategy" />
                  </SelectTrigger>
                  <SelectContent>
                    {bots.map((bot) => (
                      <SelectItem key={bot.id} value={bot.id}>
                        {bot.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Form */}
          {selectedBotId && (
            <StrategyForm
              onSubmit={handleSubmit}
              mode="create"
              isLoading={createStrategy.isPending}
            />
          )}
        </>
      )}
    </div>
  );
}

export default function NewStrategyPage() {
  return (
    <Suspense fallback={
      <div className="max-w-2xl mx-auto space-y-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-96" />
      </div>
    }>
      <NewStrategyContent />
    </Suspense>
  );
}
