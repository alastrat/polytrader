'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  MessageSquare,
  Clock,
  Wrench,
  ChevronDown,
  ChevronRight,
  User,
  Bot,
  History,
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { cn } from '@/lib/utils';
import { agentsApi } from '@/lib/api';
import type { SessionSummary, SessionTurn, ToolCallRecord } from '@/types';

interface SessionViewerProps {
  agentId: string;
}

export function SessionViewer({ agentId }: SessionViewerProps) {
  const [selectedSession, setSelectedSession] = useState<string | null>(null);

  const {
    data: sessions,
    isLoading: sessionsLoading,
  } = useQuery({
    queryKey: ['agent-sessions', agentId],
    queryFn: () => agentsApi.getSessions(agentId),
  });

  const {
    data: transcript,
    isLoading: transcriptLoading,
  } = useQuery({
    queryKey: ['agent-session-transcript', agentId, selectedSession],
    queryFn: () => agentsApi.getSessionTranscript(agentId, selectedSession!),
    enabled: !!selectedSession,
  });

  if (sessionsLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-16" />
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  const sessionList = sessions || [];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <History className="h-5 w-5" />
          Session History
        </CardTitle>
      </CardHeader>

      <CardContent>
        <div className="grid grid-cols-3 gap-4 h-[500px]">
          {/* Sessions list */}
          <div className="border border-border rounded-lg overflow-hidden">
            <div className="bg-background-secondary px-3 py-2 border-b border-border">
              <span className="text-sm font-medium">Sessions ({sessionList.length})</span>
            </div>
            <ScrollArea className="h-[calc(100%-40px)]">
              {sessionList.length === 0 ? (
                <div className="p-4 text-center text-foreground-muted text-sm">
                  No sessions yet
                </div>
              ) : (
                <div className="p-2 space-y-1">
                  {sessionList.map((session: SessionSummary) => (
                    <button
                      key={session.session_id}
                      onClick={() => setSelectedSession(session.session_id)}
                      className={cn(
                        'w-full p-3 rounded-md text-left transition-colors',
                        selectedSession === session.session_id
                          ? 'bg-accent text-accent-foreground'
                          : 'hover:bg-background-secondary'
                      )}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium truncate">
                          {session.session_id.slice(0, 8)}...
                        </span>
                        <Badge variant="secondary" className="text-xs">
                          {session.turns} turns
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2 text-xs text-foreground-muted">
                        <Wrench className="h-3 w-3" />
                        <span>{session.tool_calls} tool calls</span>
                      </div>
                      {session.last_activity && (
                        <div className="flex items-center gap-2 text-xs text-foreground-muted mt-1">
                          <Clock className="h-3 w-3" />
                          <span>
                            {formatDistanceToNow(new Date(session.last_activity), { addSuffix: true })}
                          </span>
                        </div>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </ScrollArea>
          </div>

          {/* Transcript view */}
          <div className="col-span-2 border border-border rounded-lg overflow-hidden">
            <div className="bg-background-secondary px-3 py-2 border-b border-border">
              <span className="text-sm font-medium">
                {selectedSession ? `Transcript: ${selectedSession.slice(0, 12)}...` : 'Select a session'}
              </span>
            </div>
            <ScrollArea className="h-[calc(100%-40px)]">
              {!selectedSession ? (
                <div className="flex items-center justify-center h-full text-foreground-muted">
                  <div className="text-center">
                    <MessageSquare className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p>Select a session to view the transcript</p>
                  </div>
                </div>
              ) : transcriptLoading ? (
                <div className="p-4 space-y-4">
                  {[1, 2, 3].map((i) => (
                    <Skeleton key={i} className="h-32" />
                  ))}
                </div>
              ) : (
                <div className="p-4 space-y-4">
                  {(transcript || []).map((turn: SessionTurn, index: number) => (
                    <TurnDisplay key={index} turn={turn} index={index} />
                  ))}
                </div>
              )}
            </ScrollArea>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function TurnDisplay({ turn, index }: { turn: SessionTurn; index: number }) {
  const [isToolsOpen, setIsToolsOpen] = useState(false);

  return (
    <div className="border border-border rounded-lg overflow-hidden">
      <div className="bg-background-secondary px-3 py-2 border-b border-border flex items-center justify-between">
        <span className="text-sm font-medium">Turn {index + 1}</span>
        <span className="text-xs text-foreground-muted">
          {new Date(turn.timestamp).toLocaleString()}
        </span>
      </div>

      <div className="p-3 space-y-3">
        {/* User message */}
        {turn.user_message && (
          <div className="flex gap-2">
            <div className="w-6 h-6 rounded-full bg-accent flex items-center justify-center flex-shrink-0">
              <User className="h-3 w-3 text-accent-foreground" />
            </div>
            <div className="flex-1 text-sm">{turn.user_message}</div>
          </div>
        )}

        {/* Tool calls */}
        {turn.tool_calls && turn.tool_calls.length > 0 && (
          <Collapsible open={isToolsOpen} onOpenChange={setIsToolsOpen}>
            <CollapsibleTrigger asChild>
              <button className="flex items-center gap-2 text-sm text-foreground-muted hover:text-foreground transition-colors">
                {isToolsOpen ? (
                  <ChevronDown className="h-4 w-4" />
                ) : (
                  <ChevronRight className="h-4 w-4" />
                )}
                <Wrench className="h-4 w-4" />
                <span>{turn.tool_calls.length} tool call(s)</span>
              </button>
            </CollapsibleTrigger>
            <CollapsibleContent className="mt-2 space-y-2">
              {turn.tool_calls.map((tc: ToolCallRecord, i: number) => (
                <div
                  key={tc.id || i}
                  className="bg-background-secondary rounded-md p-2 text-xs font-mono"
                >
                  <div className="text-accent font-semibold mb-1">{tc.name}</div>
                  <pre className="overflow-x-auto text-foreground-muted">
                    {JSON.stringify(tc.arguments, null, 2)}
                  </pre>
                  {turn.tool_results && turn.tool_results[i] && (
                    <div className="mt-2 pt-2 border-t border-border">
                      <div className="text-foreground-muted mb-1">Result:</div>
                      <pre className="overflow-x-auto">
                        {typeof turn.tool_results[i] === 'string'
                          ? turn.tool_results[i]
                          : JSON.stringify(turn.tool_results[i], null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              ))}
            </CollapsibleContent>
          </Collapsible>
        )}

        {/* Assistant response */}
        {turn.assistant_response && (
          <div className="flex gap-2">
            <div className="w-6 h-6 rounded-full bg-background-secondary flex items-center justify-center flex-shrink-0">
              <Bot className="h-3 w-3" />
            </div>
            <div className="flex-1 text-sm whitespace-pre-wrap">
              {turn.assistant_response}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
