import api from './client';
import type { PerformanceMetrics, DailyPnL, DailySnapshot, Trade, Withdrawal, WithdrawalCalculation } from '@/types';

export const analyticsApi = {
  getPerformance: (botId: string) =>
    api.get<PerformanceMetrics>(`/analytics/bots/${botId}/performance`),

  getDailyPnL: (botId: string, date?: string) =>
    api.get<DailyPnL>(`/analytics/bots/${botId}/pnl/daily`, { params: { date } }),

  getWeeklyPnL: (botId: string) =>
    api.get<DailyPnL>(`/analytics/bots/${botId}/pnl/weekly`),

  getSnapshots: (botId: string, days?: number) =>
    api.get<DailySnapshot[]>(`/analytics/bots/${botId}/snapshots`, { params: { days } }),

  getTrades: (botId: string, params?: { days?: number; skip?: number; limit?: number }) =>
    api.get<Trade[]>(`/analytics/bots/${botId}/trades`, { params }),

  getWithdrawals: (botId: string, limit?: number) =>
    api.get<Withdrawal[]>(`/analytics/bots/${botId}/withdrawals`, { params: { limit } }),

  requestWithdrawal: (botId: string) =>
    api.post<WithdrawalCalculation>(`/analytics/bots/${botId}/withdrawals`),
};

export default analyticsApi;
