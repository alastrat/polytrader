'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { analyticsApi } from '@/lib/api';
import { usePolling, POLLING_INTERVALS } from './use-polling';

export const analyticsKeys = {
  all: ['analytics'] as const,
  performance: (botId: string) => [...analyticsKeys.all, 'performance', botId] as const,
  dailyPnL: (botId: string, date?: string) => [...analyticsKeys.all, 'dailyPnL', botId, date] as const,
  weeklyPnL: (botId: string) => [...analyticsKeys.all, 'weeklyPnL', botId] as const,
  snapshots: (botId: string, days?: number) => [...analyticsKeys.all, 'snapshots', botId, days] as const,
  trades: (botId: string, params?: Record<string, unknown>) => [...analyticsKeys.all, 'trades', botId, params] as const,
  withdrawals: (botId: string) => [...analyticsKeys.all, 'withdrawals', botId] as const,
};

export function usePerformance(botId: string) {
  return useQuery({
    queryKey: analyticsKeys.performance(botId),
    queryFn: () => analyticsApi.getPerformance(botId),
    enabled: !!botId,
  });
}

export function usePerformancePolling(botId: string) {
  return usePolling(
    analyticsKeys.performance(botId),
    () => analyticsApi.getPerformance(botId),
    { interval: POLLING_INTERVALS.ANALYTICS, enabled: !!botId }
  );
}

export function useDailyPnL(botId: string, date?: string) {
  return useQuery({
    queryKey: analyticsKeys.dailyPnL(botId, date),
    queryFn: () => analyticsApi.getDailyPnL(botId, date),
    enabled: !!botId,
  });
}

export function useWeeklyPnL(botId: string) {
  return useQuery({
    queryKey: analyticsKeys.weeklyPnL(botId),
    queryFn: () => analyticsApi.getWeeklyPnL(botId),
    enabled: !!botId,
  });
}

export function useSnapshots(botId: string, days?: number) {
  return useQuery({
    queryKey: analyticsKeys.snapshots(botId, days),
    queryFn: () => analyticsApi.getSnapshots(botId, days),
    enabled: !!botId,
  });
}

export function useTrades(botId: string, params?: { days?: number; skip?: number; limit?: number }) {
  return useQuery({
    queryKey: analyticsKeys.trades(botId, params),
    queryFn: () => analyticsApi.getTrades(botId, params),
    enabled: !!botId,
  });
}

export function useWithdrawals(botId: string, limit?: number) {
  return useQuery({
    queryKey: analyticsKeys.withdrawals(botId),
    queryFn: () => analyticsApi.getWithdrawals(botId, limit),
    enabled: !!botId,
  });
}

export function useRequestWithdrawal() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (botId: string) => analyticsApi.requestWithdrawal(botId),
    onSuccess: (_, botId) => {
      queryClient.invalidateQueries({ queryKey: analyticsKeys.withdrawals(botId) });
      queryClient.invalidateQueries({ queryKey: analyticsKeys.performance(botId) });
    },
  });
}
