import api from './client';
import type { Strategy, StrategyCreateInput, StrategyUpdateInput } from '@/types';

export interface StrategyListParams {
  bot_id?: string;
  type?: string;
  is_active?: boolean;
  skip?: number;
  limit?: number;
}

export const strategiesApi = {
  list: (params?: StrategyListParams) =>
    api.get<Strategy[]>('/strategies', { params }),

  get: (id: string) =>
    api.get<Strategy>(`/strategies/${id}`),

  create: (botId: string, data: StrategyCreateInput) =>
    api.post<Strategy & { message: string }>('/strategies', { ...data, bot_id: botId }),

  update: (id: string, data: StrategyUpdateInput) =>
    api.patch<Strategy & { message: string }>(`/strategies/${id}`, data),

  delete: (id: string) =>
    api.delete<{ message: string }>(`/strategies/${id}`),

  getTypes: () =>
    api.get<{ types: string[]; descriptions: Record<string, string> }>('/strategies/types'),

  toggleActive: (id: string, isActive: boolean) =>
    api.patch<Strategy>(`/strategies/${id}`, { is_active: isActive }),
};

export default strategiesApi;
