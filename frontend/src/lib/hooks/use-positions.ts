'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { positionsApi, ordersApi, PositionListParams, OrderListParams } from '@/lib/api';
import { usePolling, POLLING_INTERVALS } from './use-polling';

export const positionKeys = {
  all: ['positions'] as const,
  lists: () => [...positionKeys.all, 'list'] as const,
  list: (params?: PositionListParams) => [...positionKeys.lists(), params] as const,
  details: () => [...positionKeys.all, 'detail'] as const,
  detail: (id: string) => [...positionKeys.details(), id] as const,
};

export const orderKeys = {
  all: ['orders'] as const,
  lists: () => [...orderKeys.all, 'list'] as const,
  list: (params?: OrderListParams) => [...orderKeys.lists(), params] as const,
  details: () => [...orderKeys.all, 'detail'] as const,
  detail: (id: string) => [...orderKeys.details(), id] as const,
  byPosition: (positionId: string) => [...orderKeys.all, 'position', positionId] as const,
};

export function usePositions(params?: PositionListParams) {
  return useQuery({
    queryKey: positionKeys.list(params),
    queryFn: () => positionsApi.list(params),
  });
}

export function usePositionsPolling(params?: PositionListParams) {
  return usePolling(
    positionKeys.list(params),
    () => positionsApi.list(params),
    { interval: POLLING_INTERVALS.POSITIONS }
  );
}

export function usePosition(id: string) {
  return useQuery({
    queryKey: positionKeys.detail(id),
    queryFn: () => positionsApi.get(id),
    enabled: !!id,
  });
}

export function usePositionOrders(positionId: string) {
  return useQuery({
    queryKey: orderKeys.byPosition(positionId),
    queryFn: () => positionsApi.getOrders(positionId),
    enabled: !!positionId,
  });
}

export function useClosePosition() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => positionsApi.close(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: positionKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: positionKeys.lists() });
    },
  });
}

export function useOrders(params?: OrderListParams) {
  return useQuery({
    queryKey: orderKeys.list(params),
    queryFn: () => ordersApi.list(params),
  });
}

export function useOrder(id: string) {
  return useQuery({
    queryKey: orderKeys.detail(id),
    queryFn: () => ordersApi.get(id),
    enabled: !!id,
  });
}

export function useCancelOrder() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => ordersApi.cancel(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: orderKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: orderKeys.lists() });
    },
  });
}
