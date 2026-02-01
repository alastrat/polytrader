'use client';

import { Play, Pause, Square, Settings } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import type { Bot } from '@/types';

interface BotControlsProps {
  bot: Bot;
  onStart?: () => void;
  onStop?: () => void;
  onPause?: () => void;
  isStarting?: boolean;
  isStopping?: boolean;
  isPausing?: boolean;
}

export function BotControls({
  bot,
  onStart,
  onStop,
  onPause,
  isStarting,
  isStopping,
  isPausing,
}: BotControlsProps) {
  return (
    <div className="flex items-center gap-4">
      <div className="flex items-center gap-2">
        <span
          className={cn(
            'status-dot',
            bot.is_active ? 'status-running' : 'status-stopped'
          )}
        />
        <span className="text-sm font-medium">
          {bot.is_active ? 'Running' : 'Stopped'}
        </span>
      </div>

      <Badge variant={bot.mode === 'live' ? 'success' : 'secondary'}>
        {bot.mode === 'live' ? 'Live' : 'Paper'}
      </Badge>

      <div className="flex items-center gap-2 ml-auto">
        {bot.is_active ? (
          <>
            <Button
              variant="outline"
              size="sm"
              onClick={onPause}
              loading={isPausing}
            >
              <Pause className="mr-2 h-4 w-4" />
              Pause
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={onStop}
              loading={isStopping}
            >
              <Square className="mr-2 h-4 w-4" />
              Stop
            </Button>
          </>
        ) : (
          <Button
            variant="success"
            onClick={onStart}
            loading={isStarting}
          >
            <Play className="mr-2 h-4 w-4" />
            Start Bot
          </Button>
        )}
      </div>
    </div>
  );
}
