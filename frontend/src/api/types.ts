export type ConversationStatus = "open" | "pending" | "resolved";
export type ConversationPriority = "low" | "normal" | "high" | "urgent";

export interface Agent {
  id: string;
  name: string;
  email: string;
}

export interface Customer {
  id: string;
  name: string | null;
}

export interface Team {
  id: string;
  name: string;
}

export interface Conversation {
  id: string;
  customer: Customer;
  channel: string;
  status: ConversationStatus;
  priority: ConversationPriority;
  assignee: Agent | null;
  team: Team | null;
  tags: string[];
  intent: string | null;
  sentiment: number | null;
  last_message_at: string | null;
  created_at: string;
}

export interface ConversationDetail extends Conversation {
  customer_id: string;
  assignee_id: string | null;
  team_id: string | null;
  resolved_at: string | null;
  updated_at: string;
}

export interface ConversationPage {
  items: Conversation[];
  next_cursor: string | null;
}

export interface Message {
  id: string;
  conversation_id: string;
  direction: "in" | "out";
  sender_type: "customer" | "agent" | "bot";
  content: string;
  content_type: string;
  ai_meta: Record<string, unknown>;
  created_at: string;
}

export interface MessagePage {
  items: Message[];
  next_cursor: string | null;
}

export interface CurrentUser {
  id: string;
  name: string;
  email: string;
  role: "admin" | "supervisor" | "agent";
  status: "online" | "away" | "offline";
  team_id: string | null;
}

export interface RealtimeEvent {
  event_id: string;
  type: string;
  occurred_at: string;
  payload: Record<string, unknown>;
}

 
export type AutomationTrigger =
  | "message_received"
  | "keyword_match"
  | "sentiment_negative"
  | "agent_unavailable";

export type AutomationActionType =
  | "add_tag"
  | "set_priority"
  | "assign_to_team"
  | "escalate_to_human"
  | "send_auto_reply";

export type RoutingStrategy = "round_robin" | "least_loaded";

export interface AutomationAction {
  type: AutomationActionType;
  value?: string;
}

export interface AutomationRule {
  id: string;
  name: string;
  enabled: boolean;
  trigger: AutomationTrigger;
  conditions: Record<string, unknown>;
  actions: AutomationAction[];
  execution_order: number;
  created_at: string;
  updated_at: string;
}

export interface AutomationRulePayload {
  name: string;
  enabled: boolean;
  trigger: AutomationTrigger;
  conditions: Record<string, unknown>;
  actions: AutomationAction[];
  execution_order: number;
}

export interface AutomationLog {
  id: string;
  rule_id: string | null;
  conversation_id: string | null;
  succeeded: boolean;
  details: Record<string, unknown>;
  error_message: string | null;
  created_at: string;
}

export interface AutomationDryRunResult {
  matched: boolean;
  rule_id: string;
  rule_name: string;
  actions: AutomationAction[];
}

export interface RoutingResult {
  conversation: ConversationDetail;
  strategy: RoutingStrategy;
  assigned_agent_id: string;
}


export interface CopilotResult {
  conversation_id: string;
  provider: string;
  summary: string;
  intent: string;
  sentiment: number;
  sentiment_label: "negative" | "neutral" | "positive";
  confidence: number;
  suggested_reply: string;
  automation_outcomes: Array<Record<string, unknown>>;
}

export interface AnalyticsKpis {
  total_conversations: number;
  open_conversations: number;
  pending_conversations: number;
  resolved_conversations: number;
  avg_first_response_minutes: number | null;
  avg_resolution_hours: number | null;
  inbound_messages: number;
  outbound_messages: number;
}

export interface DailyMetric {
  date: string;
  conversations: number;
  resolved: number;
}

export interface BreakdownMetric {
  label: string;
  count: number;
}

export interface AgentWorkload {
  agent_id: string;
  name: string;
  active_conversations: number;
  resolved_conversations: number;
}

export interface AnalyticsOverview {
  period_days: number;
  start_date: string;
  end_date: string;
  kpis: AnalyticsKpis;
  daily: DailyMetric[];
  channels: BreakdownMetric[];
  statuses: BreakdownMetric[];
  agents: AgentWorkload[];
}
