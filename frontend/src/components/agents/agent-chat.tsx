'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, RefreshCw, Loader2, Bot, User } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { cn } from '@/lib/utils';
import { agentsApi } from '@/lib/api';
import type { Agent } from '@/types';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

interface AgentChatProps {
  agent: Agent;
  sessionId?: string;
}

export function AgentChat({ agent, sessionId: initialSessionId }: AgentChatProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(initialSessionId);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await agentsApi.sendMessage(agent.id, {
        content: userMessage.content,
        session_id: sessionId,
      });

      const assistantMessage: Message = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.response,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
      if (response.session_id) {
        setSessionId(response.session_id);
      }
    } catch (error) {
      toast.error('Failed to send message');
      // Remove the user message on error
      setMessages((prev) => prev.filter((m) => m.id !== userMessage.id));
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleRunCycle = async () => {
    setIsLoading(true);
    try {
      const response = await agentsApi.runTradeCycle(agent.id);

      const systemMessage: Message = {
        id: `system-${Date.now()}`,
        role: 'assistant',
        content: `**Trade Cycle Complete**\n\n${response.response}\n\n---\n*Trades Executed: ${response.trades_executed} | Markets Analyzed: ${response.markets_analyzed} | Duration: ${response.duration_seconds.toFixed(1)}s*`,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, systemMessage]);
      toast.success(
        response.trades_executed > 0
          ? `Executed ${response.trades_executed} trade(s)`
          : 'Cycle completed - no trades'
      );
    } catch (error) {
      toast.error('Failed to run trade cycle');
    } finally {
      setIsLoading(false);
    }
  };

  const handleClearChat = () => {
    setMessages([]);
    setSessionId(undefined);
  };

  return (
    <Card className="flex flex-col h-[600px]">
      <CardHeader className="flex-shrink-0 flex flex-row items-center justify-between border-b border-border">
        <CardTitle className="flex items-center gap-2">
          <Bot className="h-5 w-5" />
          Chat with {agent.name}
        </CardTitle>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleRunCycle}
            disabled={isLoading || !agent.is_active}
          >
            <RefreshCw className="mr-2 h-4 w-4" />
            Run Trade Cycle
          </Button>
          <Button variant="ghost" size="sm" onClick={handleClearChat}>
            Clear
          </Button>
        </div>
      </CardHeader>

      <CardContent className="flex-1 flex flex-col p-0 overflow-hidden">
        {/* Messages area */}
        <ScrollArea className="flex-1 p-4" ref={scrollRef}>
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center text-foreground-muted">
              <Bot className="h-12 w-12 mb-4 opacity-50" />
              <p className="text-lg font-medium mb-2">Start a conversation</p>
              <p className="text-sm max-w-md">
                Ask {agent.name} about markets, get trading recommendations, or run a trade cycle.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={cn(
                    'flex gap-3',
                    message.role === 'user' ? 'flex-row-reverse' : ''
                  )}
                >
                  <div
                    className={cn(
                      'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0',
                      message.role === 'user'
                        ? 'bg-accent text-accent-foreground'
                        : 'bg-background-secondary'
                    )}
                  >
                    {message.role === 'user' ? (
                      <User className="h-4 w-4" />
                    ) : (
                      <Bot className="h-4 w-4" />
                    )}
                  </div>
                  <div
                    className={cn(
                      'rounded-lg px-4 py-2 max-w-[80%]',
                      message.role === 'user'
                        ? 'bg-accent text-accent-foreground'
                        : 'bg-background-secondary'
                    )}
                  >
                    <div className="whitespace-pre-wrap text-sm">{message.content}</div>
                    <div
                      className={cn(
                        'text-xs mt-1',
                        message.role === 'user'
                          ? 'text-accent-foreground/70'
                          : 'text-foreground-muted'
                      )}
                    >
                      {message.timestamp.toLocaleTimeString()}
                    </div>
                  </div>
                </div>
              ))}
              {isLoading && (
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full flex items-center justify-center bg-background-secondary">
                    <Bot className="h-4 w-4" />
                  </div>
                  <div className="rounded-lg px-4 py-2 bg-background-secondary">
                    <Loader2 className="h-4 w-4 animate-spin" />
                  </div>
                </div>
              )}
            </div>
          )}
        </ScrollArea>

        {/* Input area */}
        <div className="flex-shrink-0 p-4 border-t border-border">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <Textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                agent.is_active
                  ? 'Type a message... (Enter to send, Shift+Enter for new line)'
                  : 'Agent is inactive. Activate it to chat.'
              }
              className="min-h-[44px] max-h-[120px] resize-none"
              disabled={isLoading || !agent.is_active}
            />
            <Button
              type="submit"
              size="icon"
              disabled={!input.trim() || isLoading || !agent.is_active}
            >
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </div>
      </CardContent>
    </Card>
  );
}
