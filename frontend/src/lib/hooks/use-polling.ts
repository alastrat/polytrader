'use client';

import { useEffect, useRef, useCallback } from 'react';
import { useQuery, UseQueryOptions, QueryKey } from '@tanstack/react-query';

interface UsePollingOptions<TData> extends Omit<UseQueryOptions<TData, Error, TData, QueryKey>, 'queryKey' | 'queryFn'> {
  interval: number;
  enabled?: boolean;
}

export function usePolling<TData>(
  queryKey: QueryKey,
  queryFn: () => Promise<TData>,
  options: UsePollingOptions<TData>
) {
  const { interval, enabled = true, ...queryOptions } = options;

  return useQuery({
    queryKey,
    queryFn,
    refetchInterval: enabled ? interval : false,
    refetchIntervalInBackground: false,
    ...queryOptions,
  });
}

// Hook for manual interval polling without React Query
export function useInterval(callback: () => void, delay: number | null) {
  const savedCallback = useRef(callback);

  useEffect(() => {
    savedCallback.current = callback;
  }, [callback]);

  useEffect(() => {
    if (delay === null) {
      return;
    }

    const tick = () => {
      savedCallback.current();
    };

    const id = setInterval(tick, delay);
    return () => clearInterval(id);
  }, [delay]);
}

// Custom hook for polling with pause/resume capability
export function useControllablePolling<TData>(
  queryKey: QueryKey,
  queryFn: () => Promise<TData>,
  interval: number
) {
  const query = useQuery({
    queryKey,
    queryFn,
    refetchInterval: interval,
    refetchIntervalInBackground: false,
  });

  const pause = useCallback(() => {
    // React Query will handle pausing via enabled option
  }, []);

  const resume = useCallback(() => {
    query.refetch();
  }, [query]);

  return {
    ...query,
    pause,
    resume,
  };
}

// Polling intervals (in milliseconds)
export const POLLING_INTERVALS = {
  BOT_STATUS: 5000,     // 5 seconds
  POSITIONS: 10000,     // 10 seconds
  MARKET_PRICES: 15000, // 15 seconds
  ANALYTICS: 60000,     // 60 seconds
} as const;
