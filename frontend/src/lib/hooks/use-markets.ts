'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { marketsApi, MarketListParams } from '@/lib/api';
import { usePolling, POLLING_INTERVALS } from './use-polling';

export const marketKeys = {
  all: ['markets'] as const,
  lists: () => [...marketKeys.all, 'list'] as const,
  list: (params?: MarketListParams) => [...marketKeys.lists(), params] as const,
  details: () => [...marketKeys.all, 'detail'] as const,
  detail: (id: string) => [...marketKeys.details(), id] as const,
  orderbook: (marketId: string, outcomeId: string) =>
    [...marketKeys.all, 'orderbook', marketId, outcomeId] as const,
  prices: (marketId: string, outcomeId: string) =>
    [...marketKeys.all, 'prices', marketId, outcomeId] as const,
  categories: () => [...marketKeys.all, 'categories'] as const,
};

export function useMarkets(params?: MarketListParams) {
  return useQuery({
    queryKey: marketKeys.list(params),
    queryFn: () => marketsApi.list(params),
  });
}

export function useMarketsPolling(params?: MarketListParams) {
  return usePolling(
    marketKeys.list(params),
    () => marketsApi.list(params),
    { interval: POLLING_INTERVALS.MARKET_PRICES }
  );
}

export function useMarket(id: string) {
  return useQuery({
    queryKey: marketKeys.detail(id),
    queryFn: () => marketsApi.get(id),
    enabled: !!id,
  });
}

export function useMarketPolling(id: string) {
  return usePolling(
    marketKeys.detail(id),
    () => marketsApi.get(id),
    { interval: POLLING_INTERVALS.MARKET_PRICES, enabled: !!id }
  );
}

export function useOrderbook(marketId: string, outcomeId: string) {
  return useQuery({
    queryKey: marketKeys.orderbook(marketId, outcomeId),
    queryFn: () => marketsApi.getOrderbook(marketId, outcomeId),
    enabled: !!marketId && !!outcomeId,
  });
}

export function useOrderbookPolling(marketId: string, outcomeId: string) {
  return usePolling(
    marketKeys.orderbook(marketId, outcomeId),
    () => marketsApi.getOrderbook(marketId, outcomeId),
    { interval: POLLING_INTERVALS.MARKET_PRICES, enabled: !!marketId && !!outcomeId }
  );
}

export function usePriceHistory(marketId: string, outcomeId: string, days?: number) {
  return useQuery({
    queryKey: marketKeys.prices(marketId, outcomeId),
    queryFn: () => marketsApi.getPriceHistory(marketId, outcomeId, days),
    enabled: !!marketId && !!outcomeId,
  });
}

export function useMarketCategories() {
  return useQuery({
    queryKey: marketKeys.categories(),
    queryFn: () => marketsApi.getCategories(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useSyncMarkets() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => marketsApi.sync(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: marketKeys.lists() });
    },
  });
}
