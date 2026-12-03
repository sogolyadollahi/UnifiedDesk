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
