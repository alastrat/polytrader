'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { Brain, Zap, Shield, TrendingDown } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { agentsApi } from '@/lib/api';
import type { Agent, AgentPersonality } from '@/types';

const agentSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100),
  llm_provider: z.string().min(1, 'Provider is required'),
  llm_model: z.string().min(1, 'Model is required'),
  personality: z.enum(['superforecaster', 'aggressive', 'conservative', 'contrarian']),
  custom_instructions: z.string().optional(),
});

type AgentFormData = z.infer<typeof agentSchema>;

interface AgentFormProps {
  botId: string;
  agent?: Agent;
  onSuccess?: () => void;
}

const personalities = [
  {
    value: 'superforecaster' as AgentPersonality,
    label: 'Superforecaster',
    description: 'Uses systematic probabilistic reasoning with base rates and calibrated confidence',
    icon: Brain,
    color: 'border-blue-500 bg-blue-500/10',
  },
  {
    value: 'aggressive' as AgentPersonality,
    label: 'Aggressive',
    description: 'Takes larger positions with high conviction, seeks asymmetric payoffs',
    icon: Zap,
    color: 'border-red-500 bg-red-500/10',
  },
  {
    value: 'conservative' as AgentPersonality,
    label: 'Conservative',
    description: 'Prioritizes capital preservation with smaller positions and higher thresholds',
    icon: Shield,
    color: 'border-green-500 bg-green-500/10',
  },
  {
    value: 'contrarian' as AgentPersonality,
    label: 'Contrarian',
    description: 'Fades crowd sentiment, looks for mispricings where narrative overshoots',
    icon: TrendingDown,
    color: 'border-purple-500 bg-purple-500/10',
  },
];

const providers = [
  { value: 'groq', label: 'Groq (Fast)' },
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'ollama', label: 'Ollama (Local)' },
];

const models: Record<string, { value: string; label: string }[]> = {
  groq: [
    { value: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B' },
    { value: 'llama-3.1-70b-versatile', label: 'Llama 3.1 70B' },
    { value: 'llama-3.1-8b-instant', label: 'Llama 3.1 8B (Fast)' },
    { value: 'mixtral-8x7b-32768', label: 'Mixtral 8x7B' },
  ],
  openai: [
    { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
    { value: 'gpt-4', label: 'GPT-4' },
    { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo' },
  ],
  anthropic: [
    { value: 'claude-3-5-sonnet-20241022', label: 'Claude 3.5 Sonnet' },
    { value: 'claude-3-opus-20240229', label: 'Claude 3 Opus' },
    { value: 'claude-3-sonnet-20240229', label: 'Claude 3 Sonnet' },
    { value: 'claude-3-haiku-20240307', label: 'Claude 3 Haiku' },
  ],
  ollama: [
    { value: 'llama3', label: 'Llama 3' },
    { value: 'llama3.1', label: 'Llama 3.1' },
    { value: 'mixtral', label: 'Mixtral' },
    { value: 'mistral', label: 'Mistral' },
  ],
};

export function AgentForm({ botId, agent, onSuccess }: AgentFormProps) {
  const router = useRouter();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const isEditing = !!agent;

  const form = useForm<AgentFormData>({
    resolver: zodResolver(agentSchema),
    defaultValues: {
      name: agent?.name ?? '',
      llm_provider: agent?.llm_provider ?? 'groq',
      llm_model: agent?.llm_model ?? 'llama-3.3-70b-versatile',
      personality: agent?.personality ?? 'superforecaster',
      custom_instructions: agent?.custom_instructions ?? '',
    },
  });

  const selectedProvider = form.watch('llm_provider');
  const selectedPersonality = form.watch('personality');

  const onSubmit = async (data: AgentFormData) => {
    setIsSubmitting(true);
    try {
      if (isEditing) {
        await agentsApi.update(agent.id, data);
        toast.success('Agent updated successfully');
      } else {
        await agentsApi.create(botId, data);
        toast.success('Agent created successfully');
      }
      onSuccess?.();
      router.push(`/bots/${botId}`);
    } catch (error) {
      toast.error(isEditing ? 'Failed to update agent' : 'Failed to create agent');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Basic Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Agent Name</FormLabel>
                  <FormControl>
                    <Input placeholder="e.g., Election Forecaster" {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="grid grid-cols-2 gap-4">
              <FormField
                control={form.control}
                name="llm_provider"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>LLM Provider</FormLabel>
                    <Select
                      onValueChange={(value) => {
                        field.onChange(value);
                        // Reset model when provider changes
                        form.setValue('llm_model', models[value][0].value);
                      }}
                      defaultValue={field.value}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select provider" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {providers.map((provider) => (
                          <SelectItem key={provider.value} value={provider.value}>
                            {provider.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="llm_model"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Model</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select model" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {(models[selectedProvider] || []).map((model) => (
                          <SelectItem key={model.value} value={model.value}>
                            {model.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Trading Personality</CardTitle>
          </CardHeader>
          <CardContent>
            <FormField
              control={form.control}
              name="personality"
              render={({ field }) => (
                <FormItem>
                  <FormControl>
                    <div className="grid grid-cols-2 gap-4">
                      {personalities.map((personality) => {
                        const Icon = personality.icon;
                        const isSelected = field.value === personality.value;
                        return (
                          <button
                            key={personality.value}
                            type="button"
                            onClick={() => field.onChange(personality.value)}
                            className={cn(
                              'p-4 rounded-lg border-2 text-left transition-all',
                              isSelected
                                ? personality.color
                                : 'border-border hover:border-border-light bg-background-secondary'
                            )}
                          >
                            <div className="flex items-center gap-2 mb-2">
                              <Icon className="h-5 w-5" />
                              <span className="font-semibold">{personality.label}</span>
                            </div>
                            <p className="text-sm text-foreground-muted">
                              {personality.description}
                            </p>
                          </button>
                        );
                      })}
                    </div>
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Custom Instructions</CardTitle>
          </CardHeader>
          <CardContent>
            <FormField
              control={form.control}
              name="custom_instructions"
              render={({ field }) => (
                <FormItem>
                  <FormControl>
                    <Textarea
                      placeholder="Add any custom instructions for this agent (optional)..."
                      className="min-h-[100px]"
                      {...field}
                    />
                  </FormControl>
                  <FormDescription>
                    These instructions will be appended to the agent&apos;s system prompt.
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        <div className="flex justify-end gap-4">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
          >
            Cancel
          </Button>
          <Button type="submit" loading={isSubmitting}>
            {isEditing ? 'Update Agent' : 'Create Agent'}
          </Button>
        </div>
      </form>
    </Form>
  );
}
