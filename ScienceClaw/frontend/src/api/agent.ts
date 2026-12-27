import { apiClient, ApiResponse, createSSEConnection, SSECallbacks } from './client';
import type { FileInfo } from './file';
import { ListSessionItem, GetSessionResponse, ExternalSkillItem, ExternalToolItem, HubSkillSearchResponse, HubSkillPreview } from '../types/response';

// Re-export or alias if needed for backward compatibility, 
// but prefer using types from response.ts to ensure consistency.
export type Session = ListSessionItem; 
export type SessionDetail = GetSessionResponse;

export interface CreateSessionRequest {
  mode: string;
  model_config_id?: string;
}

export interface ChatRequest {
  message: string;
  timestamp?: number;
  event_id?: string;
  attachments?: string[];
  language?: string;
  model_config_id?: string;
}

export async function createSession(data: CreateSessionRequest): Promise<Session> {
  const response = await apiClient.put<ApiResponse<Session>>('/sessions', data);
  return response.data.data;
}

export async function listSessions(): Promise<Session[]> {
  const response = await apiClient.get<ApiResponse<{sessions: Session[]}>>('/sessions');
  return response.data.data.sessions;
}

export function listSessionsSSE(callbacks: SSECallbacks<any>): Promise<() => void> {
  // Note: backend does not have an SSE endpoint for session listing.
  // This function is kept for compatibility but should not be used in production.
  return createSSEConnection('/sessions', { method: 'GET' }, callbacks);
}

export function subscribeSessionNotifications(callbacks: SSECallbacks<any>): Promise<() => void> {
  return createSSEConnection('/sessions/notifications', { method: 'GET' }, callbacks);
}

export async function getSession(sessionId: string): Promise<SessionDetail> {
  const response = await apiClient.get<ApiResponse<SessionDetail>>(`/sessions/${sessionId}`);
  return response.data.data;
}

export async function deleteSession(sessionId: string): Promise<void> {
  await apiClient.delete(`/sessions/${sessionId}`);
}

// 置顶/取消置顶会话
export async function updateSessionPin(sessionId: string, pinned: boolean): Promise<{session_id: string, pinned: boolean}> {
  const response = await apiClient.patch<ApiResponse<{session_id: string, pinned: boolean}>>(`/sessions/${sessionId}/pin`, { pinned });
  return response.data.data;
}

// 重命名会话
export async function updateSessionTitle(sessionId: string, title: string): Promise<{session_id: string, title: string}> {
  const response = await apiClient.patch<ApiResponse<{session_id: string, title: string}>>(`/sessions/${sessionId}/title`, { title });
  return response.data.data;
}

export function chatWithSession(sessionId: string, data: ChatRequest, callbacks: SSECallbacks<any>): Promise<() => void> {
  return createSSEConnection(`/sessions/${sessionId}/chat`, { method: 'POST', body: data }, callbacks);
}

export async function stopSession(sessionId: string): Promise<void> {
  await apiClient.post(`/sessions/${sessionId}/stop`);
}

function currentShareToken(explicitToken?: string): string {
  if (explicitToken) return explicitToken;
  if (typeof window === 'undefined') return '';
  return new URLSearchParams(window.location.search).get('token') || '';
}

export async function shareSession(sessionId: string): Promise<{session_id: string, is_shared: boolean, share_token?: string | null, share_expires_at?: number | null}> {
  const response = await apiClient.post<ApiResponse<{session_id: string, is_shared: boolean, share_token?: string | null, share_expires_at?: number | null}>>(`/sessions/${sessionId}/share`);
  return response.data.data;
}

export async function unshareSession(sessionId: string): Promise<{session_id: string, is_shared: boolean}> {
  const response = await apiClient.delete<ApiResponse<{session_id: string, is_shared: boolean}>>(`/sessions/${sessionId}/share`);
  return response.data.data;
}

export async function getSharedSession(sessionId: string, token?: string): Promise<SessionDetail> {
  const response = await apiClient.get<ApiResponse<SessionDetail>>(`/sessions/shared/${sessionId}`, {
    params: { token: currentShareToken(token) },
  });
  return response.data.data;
}

export async function clearUnreadMessageCount(sessionId: string): Promise<void> {
  await apiClient.post(`/sessions/${sessionId}/clear_unread_message_count`);
}

// Tool Views
export async function viewShellSession(_sessionId: string, _shellSessionId: string): Promise<any> {
  throw new Error('Live shell session API is not available');
}

export async function viewFile(sessionId: string, filePath: string): Promise<{file: string, content: string}> {
  return readSandboxFile(sessionId, filePath);
}

export async function getVNCUrl(_sessionId?: string, _expireMinutes: number = 15): Promise<string> {
  const { getSandboxVncWsUrl } = await import('@/utils/sandbox');
  return getSandboxVncWsUrl();
}

export const getSessionFiles = async (session_id: string): Promise<FileInfo[]> => {
  const response = await apiClient.get<ApiResponse<FileInfo[]>>(`/sessions/${session_id}/files`);
  return response.data.data;
};

export const getSharedSessionFiles = async (session_id: string, token?: string): Promise<FileInfo[]> => {
  const response = await apiClient.get<ApiResponse<FileInfo[]>>(`/sessions/shared/${session_id}/files`, {
    params: { token: currentShareToken(token) },
  });
  return response.data.data;
};

export async function getSkills(): Promise<ExternalSkillItem[]> {
  const response = await apiClient.get<ApiResponse<ExternalSkillItem[]>>('/sessions/skills');
  return response.data.data;
}

export async function blockSkill(skillName: string, blocked: boolean): Promise<{skill_name: string, blocked: boolean}> {
  const response = await apiClient.put<ApiResponse<{skill_name: string, blocked: boolean}>>(`/sessions/skills/${encodeURIComponent(skillName)}/block`, { blocked });
  return response.data.data;
}

export async function deleteSkill(skillName: string): Promise<{skill_name: string, deleted: boolean}> {
  const response = await apiClient.delete<ApiResponse<{skill_name: string, deleted: boolean}>>(`/sessions/skills/${encodeURIComponent(skillName)}`);
  return response.data.data;
}

export async function getSkillFiles(skillName: string, path: string = ""): Promise<any[]> {
  const response = await apiClient.get<ApiResponse<any[]>>(`/sessions/skills/${skillName}/files`, { params: { path } });
  return response.data.data;
}

export async function readSkillFile(skillName: string, file: string): Promise<{file: string, content: string}> {
  const response = await apiClient.post<ApiResponse<{file: string, content: string}>>(`/sessions/skills/${skillName}/read`, { file });
  return response.data.data;
}

export function getSkillFileDownloadUrl(skillName: string, path: string): string {
    // Correct URL for sessions router
    return `/api/v1/sessions/skills/${encodeURIComponent(skillName)}/download?path=${encodeURIComponent(path)}`;
}

export async function saveSkillFromSession(sessionId: string, skillName: string): Promise<{skill_name: string, saved: boolean}> {
  const response = await apiClient.post<ApiResponse<{skill_name: string, saved: boolean}>>(`/sessions/${sessionId}/skills/save`, { skill_name: skillName });
  return response.data.data;
}

export async function searchHubSkills(query: string): Promise<HubSkillSearchResponse> {
  const response = await apiClient.get<ApiResponse<HubSkillSearchResponse>>('/sessions/skills/hub/search', {
    params: { q: query },
  });
  return response.data.data;
}

export async function previewHubSkill(source: string, skill: string): Promise<HubSkillPreview> {
  const response = await apiClient.get<ApiResponse<HubSkillPreview>>('/sessions/skills/hub/preview', {
    params: { source, skill },
    timeout: 90000,
  });
  return response.data.data;
}

export async function installHubSkill(source: string, skill: string): Promise<{skill_name: string, installed: boolean}> {
  const response = await apiClient.post<ApiResponse<{skill_name: string, installed: boolean}>>(
    '/sessions/skills/hub/install',
    { source, skill },
    { timeout: 90000 },
  );
  return response.data.data;
}

// ── External Tools API ──

export async function getTools(): Promise<ExternalToolItem[]> {
  const response = await apiClient.get<ApiResponse<ExternalToolItem[]>>('/sessions/tools');
  return response.data.data;
}

export async function blockTool(toolName: string, blocked: boolean): Promise<{tool_name: string, blocked: boolean}> {
  const response = await apiClient.put<ApiResponse<{tool_name: string, blocked: boolean}>>(`/sessions/tools/${encodeURIComponent(toolName)}/block`, { blocked });
  return response.data.data;
}

export async function deleteTool(toolName: string): Promise<{tool_name: string, deleted: boolean}> {
  const response = await apiClient.delete<ApiResponse<{tool_name: string, deleted: boolean}>>(`/sessions/tools/${encodeURIComponent(toolName)}`);
  return response.data.data;
}

export async function readToolFile(toolName: string): Promise<{file: string, content: string}> {
  const response = await apiClient.post<ApiResponse<{file: string, content: string}>>(`/sessions/tools/${encodeURIComponent(toolName)}/read`);
  return response.data.data;
}

export async function saveToolFromSession(sessionId: string, toolName: string, replaces?: string): Promise<{tool_name: string, saved: boolean, replaced?: string}> {
  const payload: Record<string, string> = { tool_name: toolName };
  if (replaces && replaces !== toolName) {
    payload.replaces = replaces;
  }
  const response = await apiClient.post<ApiResponse<{tool_name: string, saved: boolean, replaced?: string}>>(`/sessions/${sessionId}/tools/save`, payload);
  return response.data.data;
}

export async function readSandboxFile(sessionId: string, path: string): Promise<{file: string, content: string}> {
  const response = await apiClient.get<ApiResponse<{file: string, content: string}>>(`/sessions/${sessionId}/sandbox-file`, { params: { path } });
  return response.data.data;
}

export async function downloadSandboxFile(sessionId: string, path: string, shared = false): Promise<Blob> {
  const endpoint = shared
    ? `/sessions/shared/${sessionId}/sandbox-file/download`
    : `/sessions/${sessionId}/sandbox-file/download`;
  const response = await apiClient.get(endpoint, {
    params: shared ? { path, token: currentShareToken() } : { path },
    responseType: 'blob',
  });
  return response.data;
}

export async function optimizePrompt(query: string, modelConfigId?: string | null): Promise<{ optimized_query: string }> {
  const payload: Record<string, string> = { query };
  if (modelConfigId) payload.model_config_id = modelConfigId;
  const response = await apiClient.post<ApiResponse<{ optimized_query: string }>>('/science/optimize_prompt', payload);
  return response.data.data;
}
