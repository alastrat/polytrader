'use client';

import { useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Bot } from 'lucide-react';
import Link from 'next/link';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { AgentForm } from '@/components/agents';
import { botsApi } from '@/lib/api';

export default function NewAgentPage() {
  const searchParams = useSearchParams();
  const urlBotId = searchParams.get('bot_id');
  const [selectedBotId, setSelectedBotId] = useState<string | null>(urlBotId);

  const { data: bots, isLoading: botsLoading } = useQuery({
    queryKey: ['bots'],
    queryFn: () => botsApi.list(),
  });

  const botId = selectedBotId || urlBotId;
  const botsList = bots || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link href={botId ? `/bots/${botId}` : '/agents'}>
            <ArrowLeft className="h-5 w-5" />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-foreground">Create Agent</h1>
          <p className="text-foreground-muted">
            Set up a new AI trading agent
          </p>
        </div>
      </div>

      <div className="max-w-2xl space-y-6">
        {/* Bot Selector */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bot className="h-5 w-5" />
              Select Bot
            </CardTitle>
          </CardHeader>
          <CardContent>
            {botsLoading ? (
              <Skeleton className="h-10 w-full" />
            ) : botsList.length === 0 ? (
              <div className="text-center py-4">
                <p className="text-foreground-muted mb-4">
                  No bots available. Create a bot first.
                </p>
                <Button asChild>
                  <Link href="/bots/new">Create Bot</Link>
                </Button>
              </div>
            ) : (
              <Select
                value={botId || ''}
                onValueChange={(value) => setSelectedBotId(value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select a bot for this agent" />
                </SelectTrigger>
                <SelectContent>
                  {botsList.map((bot) => (
                    <SelectItem key={bot.id} value={bot.id}>
                      {bot.name} ({bot.mode})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </CardContent>
        </Card>

        {/* Agent Form - only show when bot is selected */}
        {botId && <AgentForm botId={botId} />}
      </div>
    </div>
  );
}
