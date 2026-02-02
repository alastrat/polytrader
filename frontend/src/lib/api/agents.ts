import api from './client';
import type {
  Agent,
  AgentCreateInput,
  AgentUpdateInput,
  AgentMessage,
  AgentMessageResponse,
  TradeCycleResponse,
  AgentMemory,
  SessionSummary,
  SessionTurn,
  SchedulerConfig,
  SchedulerStatus,
  AgentStatus,
} from '@/types';

export interface AgentListParams {
  bot_id?: string;
  is_active?: boolean;
}

export const agentsApi = {
  // CRUD operations
  list: (params?: AgentListParams) =>
    api.get<Agent[]>('/agents', { params }),

  get: (id: string) =>
    api.get<Agent>(`/agents/${id}`),

  create: (botId: string, data: AgentCreateInput) =>
    api.post<Agent>(`/agents/bots/${botId}/agents`, data),

  update: (id: string, data: AgentUpdateInput) =>
    api.patch<Agent>(`/agents/${id}`, data),

  delete: (id: string) =>
    api.delete<void>(`/agents/${id}`),

  // Messaging
  sendMessage: (agentId: string, message: AgentMessage) =>
    api.post<AgentMessageResponse>(`/agents/${agentId}/message`, message),

  // Trade cycles
  runTradeCycle: (agentId: string) =>
    api.post<TradeCycleResponse>(`/agents/${agentId}/trade-cycle`),

  runPositionReview: (agentId: string) =>
    api.post<AgentMessageResponse>(`/agents/${agentId}/position-review`),

  runRiskCheck: (agentId: string) =>
    api.post<AgentMessageResponse>(`/agents/${agentId}/risk-check`),

  // Memory
  getMemory: (agentId: string) =>
    api.get<AgentMemory>(`/agents/${agentId}/memory`),

  // Sessions
  getSessions: (agentId: string) =>
    api.get<SessionSummary[]>(`/agents/${agentId}/sessions`),

  getSessionTranscript: (agentId: string, sessionId: string) =>
    api.get<SessionTurn[]>(`/agents/${agentId}/sessions/${sessionId}`),

  // Status
  getStatus: (agentId: string) =>
    api.get<AgentStatus>(`/agents/${agentId}/status`),

  // Scheduler
  startScheduler: (agentId: string, config?: SchedulerConfig) =>
    api.post<SchedulerStatus>(`/agents/${agentId}/scheduler/start`, config),

  stopScheduler: (agentId: string) =>
    api.post<{ agent_id: string; scheduler_stopped: boolean; cycles_completed: number }>(
      `/agents/${agentId}/scheduler/stop`
    ),

  getSchedulerStatus: (agentId: string) =>
    api.get<SchedulerStatus | null>(`/agents/${agentId}/scheduler/status`),

  listActiveSchedulers: () =>
    api.get<SchedulerStatus[]>('/agents/scheduler/active'),
};

export default agentsApi;
