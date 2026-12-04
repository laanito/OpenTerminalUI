import { api } from "./base";
export type ConsentReview = { client_name: string; redirect_uri: string; scopes: string[]; expires_at: number; csrf_token: string; available_scopes?: string[] };
export type AgentConnection = { id: string; client_id: string; name: string; scopes: string[]; created_at: number; expires_at: number; revoked_at: number | null };
export const connectionStatus = async (): Promise<{ enabled: boolean }> => (await api.get("/oauth/status")).data;
export const reviewConnection = async (id: string): Promise<ConsentReview> => (await api.get(`/oauth/consent/${encodeURIComponent(id)}`, { withCredentials: true })).data;
export const decideConnection = async (id: string, csrf: string, name: string, decision: "approve" | "deny", scopes: string[]): Promise<{ redirect_url: string }> => (await api.post(`/oauth/consent/${encodeURIComponent(id)}`, { csrf_token: csrf, name, decision, scopes }, { withCredentials: true })).data;
export const listConnections = async (offset = 0): Promise<AgentConnection[]> => (await api.get("/oauth/connections", { params: { limit: 50, offset } })).data;
export const revokeConnection = async (id: string): Promise<void> => { await api.delete(`/oauth/connections/${encodeURIComponent(id)}`, { withCredentials: true }); };
