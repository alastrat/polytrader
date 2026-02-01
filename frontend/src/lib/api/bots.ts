import api from './client';
import type { Bot, BotCreateInput, BotUpdateInput, Strategy, Position } from '@/types';

export interface BotListParams {
  skip?: number;
  limit?: number;
}

export const botsApi = {
  list: (params?: BotListParams) =>
    api.get<Bot[]>('/bots', { params }),

  get: (id: string) =>
    api.get<Bot>(`/bots/${id}`),

  create: (data: BotCreateInput) =>
    api.post<Bot & { message: string }>('/bots', data),

  update: (id: string, data: BotUpdateInput) =>
    api.patch<Bot & { message: string }>(`/bots/${id}`, data),

  delete: (id: string) =>
    api.delete<{ message: string }>(`/bots/${id}`),

  start: (id: string) =>
    api.post<{ id: string; is_active: boolean; message: string }>(`/bots/${id}/start`),

  stop: (id: string) =>
    api.post<{ id: string; is_active: boolean; message: string }>(`/bots/${id}/stop`),

  pause: (id: string) =>
    api.post<{ id: string; message: string }>(`/bots/${id}/pause`),

  getStrategies: (botId: string) =>
    api.get<Strategy[]>(`/bots/${botId}/strategies`),

  getPositions: (botId: string, status?: string) =>
    api.get<Position[]>(`/bots/${botId}/positions`, { params: { status } }),
};

export default botsApi;
