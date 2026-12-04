import type {
  CopilotResult,
  Conversation,
  ConversationDetail,
  ConversationPage,
  ConversationStatus,
  CurrentUser,
  Message,
  MessagePage
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const accessToken = token === undefined
    ? localStorage.getItem("unifieddesk_access_token")
    : token;
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", "Bearer " + accessToken);

  const response = await fetch(API_BASE + path, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body && typeof body.detail === "string"
      ? body.detail
      : "Request failed (" + response.status + ")";
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function login(email: string, password: string) {
  return request<{ access_token: string; token_type: string }>(
    "/auth/login",
    { method: "POST", body: JSON.stringify({ email, password }) },
    null
  );
}

export function getCurrentUser(token?: string) {
  return request<CurrentUser>("/auth/me", {}, token);
}

export function getConversations(filters: {
  status?: ConversationStatus | "all";
  search?: string;
  channel?: string;
}) {
  const params = new URLSearchParams();
  if (filters.status && filters.status !== "all") params.set("status", filters.status);
  if (filters.search?.trim()) params.set("search", filters.search.trim());
  if (filters.channel && filters.channel !== "all") params.set("channel", filters.channel);
  const query = params.toString();
  return request<ConversationPage>("/conversations" + (query ? "?" + query : ""));
}

export function getConversation(id: string) {
  return request<ConversationDetail>("/conversations/" + id);
}

export function getMessages(conversationId: string) {
  return request<MessagePage>("/conversations/" + conversationId + "/messages?limit=100");
}

export function sendMessage(conversationId: string, content: string) {
  return request<Message>("/conversations/" + conversationId + "/messages", {
    method: "POST",
    body: JSON.stringify({ content })
  });
}

export function updateConversation(
  conversationId: string,
  changes: Partial<Pick<Conversation, "status" | "priority" | "tags">>
) {
  return request<ConversationDetail>("/conversations/" + conversationId, {
    method: "PATCH",
    body: JSON.stringify(changes)
  });
}

export function assignConversation(
  conversationId: string,
  assigneeId: string,
  teamId: string | null
) {
  return request<ConversationDetail>("/conversations/" + conversationId + "/assign", {
    method: "POST",
    body: JSON.stringify({ assignee_id: assigneeId, team_id: teamId })
  });
}

export function simulateInbound(conversationId: string, content: string) {
  return request<Message>("/dev/simulate-inbound", {
    method: "POST",
    body: JSON.stringify({ conversation_id: conversationId, content })
  });
}

 
import type {
  AutomationDryRunResult,
  AutomationLog,
  AutomationRule,
  AutomationRulePayload,
  RoutingResult,
  RoutingStrategy
} from "./types";

export function getAutomationRules() {
  return request<AutomationRule[]>("/automations/rules");
}

export function createAutomationRule(payload: AutomationRulePayload) {
  return request<AutomationRule>("/automations/rules", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function updateAutomationRule(
  ruleId: string,
  changes: Partial<AutomationRulePayload>
) {
  return request<AutomationRule>("/automations/rules/" + ruleId, {
    method: "PATCH",
    body: JSON.stringify(changes)
  });
}

export function deleteAutomationRule(ruleId: string) {
  return request<void>("/automations/rules/" + ruleId, { method: "DELETE" });
}

export function getAutomationLogs(limit = 50) {
  return request<AutomationLog[]>("/automations/logs?limit=" + limit);
}

export function dryRunAutomationRule(
  ruleId: string,
  payload: { trigger: string; content: string; sentiment?: number }
) {
  return request<AutomationDryRunResult>(
    "/automations/rules/" + ruleId + "/dry-run",
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export function autoAssignConversation(
  conversationId: string,
  strategy: RoutingStrategy
) {
  return request<RoutingResult>("/routing/conversations/" + conversationId + "/assign", {
    method: "POST",
    body: JSON.stringify({ strategy })
  });
}


export function analyzeConversation(conversationId: string) {
  return request<CopilotResult>(
    "/ai/conversations/" + conversationId + "/copilot",
    { method: "POST" }
  );
}


import type { AnalyticsOverview } from "./types";

export function getAnalyticsOverview(days: 7 | 30 | 90) {
  return request<AnalyticsOverview>("/analytics/overview?days=" + days);
}
