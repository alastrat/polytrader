import api from './client';
import type { Position, Order } from '@/types';

export interface PositionListParams {
  bot_id?: string;
  status?: 'open' | 'closed' | 'liquidated';
  skip?: number;
  limit?: number;
}

export interface OrderListParams {
  bot_id?: string;
  status?: string;
  skip?: number;
  limit?: number;
}

export const positionsApi = {
  list: (params?: PositionListParams) =>
    api.get<Position[]>('/positions', { params }),

  get: (id: string) =>
    api.get<Position>(`/positions/${id}`),

  getOrders: (positionId: string) =>
    api.get<Order[]>(`/positions/${positionId}/orders`),

  close: (id: string) =>
    api.post<Position & { message: string }>(`/positions/${id}/close`),
};

export const ordersApi = {
  list: (params?: OrderListParams) =>
    api.get<Order[]>('/orders', { params }),

  get: (id: string) =>
    api.get<Order>(`/orders/${id}`),

  cancel: (id: string) =>
    api.post<Order & { message: string }>(`/orders/${id}/cancel`),
};

export default positionsApi;
