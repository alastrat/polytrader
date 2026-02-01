'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { botsApi } from '@/lib/api';
import type { Bot, BotCreateInput, BotUpdateInput } from '@/types';
import { usePolling, POLLING_INTERVALS } from './use-polling';

export const botKeys = {
  all: ['bots'] as const,
  lists: () => [...botKeys.all, 'list'] as const,
  list: (params?: Record<string, unknown>) => [...botKeys.lists(), params] as const,
  details: () => [...botKeys.all, 'detail'] as const,
  detail: (id: string) => [...botKeys.details(), id] as const,
};

export function useBots(params?: { skip?: number; limit?: number }) {
  return useQuery({
    queryKey: botKeys.list(params),
    queryFn: () => botsApi.list(params),
  });
}

export function useBotsPolling(params?: { skip?: number; limit?: number }) {
  return usePolling(
    botKeys.list(params),
    () => botsApi.list(params),
    { interval: POLLING_INTERVALS.BOT_STATUS }
  );
}

export function useBot(id: string) {
  return useQuery({
    queryKey: botKeys.detail(id),
    queryFn: () => botsApi.get(id),
    enabled: !!id,
  });
}

export function useBotPolling(id: string) {
  return usePolling(
    botKeys.detail(id),
    () => botsApi.get(id),
    { interval: POLLING_INTERVALS.BOT_STATUS, enabled: !!id }
  );
}

export function useCreateBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: BotCreateInput) => botsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: botKeys.lists() });
    },
  });
}

export function useUpdateBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: BotUpdateInput }) =>
      botsApi.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: botKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: botKeys.lists() });
    },
  });
}

export function useDeleteBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => botsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: botKeys.lists() });
    },
  });
}

export function useStartBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => botsApi.start(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: botKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: botKeys.lists() });
    },
  });
}

export function useStopBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => botsApi.stop(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: botKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: botKeys.lists() });
    },
  });
}

export function usePauseBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => botsApi.pause(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: botKeys.detail(id) });
    },
  });
}
