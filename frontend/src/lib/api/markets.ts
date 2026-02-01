import api from './client';
import type { Market, Orderbook } from '@/types';

export interface MarketListParams {
  category?: string;
  search?: string;
  skip?: number;
  limit?: number;
}

export const marketsApi = {
  list: (params?: MarketListParams) =>
    api.get<Market[]>('/markets', { params }),

  get: (id: string) =>
    api.get<Market>(`/markets/${id}`),

  sync: () =>
    api.post<{ message: string; synced_count: number }>('/markets/sync'),

  getOrderbook: (marketId: string, outcomeId: string) =>
    api.get<Orderbook>(`/markets/${marketId}/orderbook`, { params: { outcome_id: outcomeId } }),

  getPriceHistory: (marketId: string, outcomeId: string, days?: number) =>
    api.get<{ prices: { timestamp: string; price: string }[] }>(
      `/markets/${marketId}/prices`,
      { params: { outcome_id: outcomeId, days } }
    ),

  getCategories: () =>
    api.get<string[]>('/markets/categories'),
};

export default marketsApi;
