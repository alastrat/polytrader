'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { strategiesApi, StrategyListParams } from '@/lib/api';
import type { StrategyCreateInput, StrategyUpdateInput } from '@/types';

export const strategyKeys = {
  all: ['strategies'] as const,
  lists: () => [...strategyKeys.all, 'list'] as const,
  list: (params?: StrategyListParams) => [...strategyKeys.lists(), params] as const,
  details: () => [...strategyKeys.all, 'detail'] as const,
  detail: (id: string) => [...strategyKeys.details(), id] as const,
  types: () => [...strategyKeys.all, 'types'] as const,
};

export function useStrategies(params?: StrategyListParams) {
  return useQuery({
    queryKey: strategyKeys.list(params),
    queryFn: () => strategiesApi.list(params),
  });
}

export function useStrategy(id: string) {
  return useQuery({
    queryKey: strategyKeys.detail(id),
    queryFn: () => strategiesApi.get(id),
    enabled: !!id,
  });
}

export function useStrategyTypes() {
  return useQuery({
    queryKey: strategyKeys.types(),
    queryFn: () => strategiesApi.getTypes(),
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}

export function useCreateStrategy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ botId, data }: { botId: string; data: StrategyCreateInput }) =>
      strategiesApi.create(botId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: strategyKeys.lists() });
    },
  });
}

export function useUpdateStrategy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: StrategyUpdateInput }) =>
      strategiesApi.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: strategyKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: strategyKeys.lists() });
    },
  });
}

export function useDeleteStrategy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => strategiesApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: strategyKeys.lists() });
    },
  });
}

export function useToggleStrategy() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      strategiesApi.toggleActive(id, isActive),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: strategyKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: strategyKeys.lists() });
    },
  });
}
