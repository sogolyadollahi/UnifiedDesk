import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, ArrowDownLeft, BarChart3, Check, CheckCheck, ChevronDown, Headset, Inbox,
  LifeBuoy, LogOut, MessageCircle, MoreHorizontal, Paperclip, Plus, Search,
  Send, ShieldCheck, Sparkles, Tag, Wifi, WifiOff, X, Workflow, Route
} from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  analyzeConversation, assignConversation, autoAssignConversation, getConversation, getConversations, getMessages,
  sendMessage, simulateInbound, updateConversation
} from "../api/client";
import type {
  CopilotResult, Conversation, ConversationPriority, ConversationStatus, Message, MessagePage, RealtimeEvent, RoutingStrategy
} from "../api/types";
import { useAuthStore } from "../store/auth";

type StatusFilter = ConversationStatus | "all";

function channelLabel(channel: string) {
  const value = channel.toLowerCase();
  if (value.includes("telegram")) return "Telegram";
  if (value.includes("instagram")) return "Instagram";
  if (value.includes("whatsapp")) return "WhatsApp";
  if (value.includes("web")) return "Web chat";
  return channel;
}

function channelClass(channel: string) {
  const value = channel.toLowerCase();
  if (value.includes("telegram")) return "telegram";
  if (value.includes("instagram")) return "instagram";
  if (value.includes("whatsapp")) return "whatsapp";
  return "webchat";
}

function channelInitial(channel: string) {
  const value = channel.toLowerCase();
  if (value.includes("telegram")) return "T";
  if (value.includes("instagram")) return "◎";
  if (value.includes("whatsapp")) return "W";
  return "↗";
}

function timeLabel(value: string | null) {
  if (!value) return "No activity";
  const date = new Date(value);
  if (date.toDateString() === new Date().toDateString()) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }
  return date.toLocaleDateString([], { month: "short", day: "numeric" });
}

function initials(name: string | null | undefined) {
  if (!name) return "GU";
  return name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

export default function InboxPage({ onNavigate }: { onNavigate: (page: "inbox" | "automations" | "analytics") => void }) {
  const queryClient = useQueryClient();
  const { token, user, logout } = useAuthStore();
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("open");
  const [channelFilter, setChannelFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [tagDraft, setTagDraft] = useState("");
  const [typingAgent, setTypingAgent] = useState(false);
  const [connected, setConnected] = useState(false);
  const [routingStrategy, setRoutingStrategy] = useState<RoutingStrategy>("least_loaded");
  const [copilotResult, setCopilotResult] = useState<CopilotResult | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const messageEndRef = useRef<HTMLDivElement | null>(null);

  const conversationQuery = useQuery({
    queryKey: ["conversations", statusFilter, channelFilter, search],
    queryFn: () => getConversations({ status: statusFilter, channel: channelFilter, search })
  });
  const conversations = conversationQuery.data?.items ?? [];

  useEffect(() => {
    if (conversations.length && (!selectedId || !conversations.some((item) => item.id === selectedId))) {
      setSelectedId(conversations[0].id);
    }
    if (!conversations.length) setSelectedId(null);
  }, [conversations, selectedId]);

  const selectedConversation = useQuery({
    queryKey: ["conversation", selectedId],
    queryFn: () => getConversation(selectedId!),
    enabled: Boolean(selectedId)
  });
  const messagesQuery = useQuery({
    queryKey: ["messages", selectedId],
    queryFn: () => getMessages(selectedId!),
    enabled: Boolean(selectedId)
  });
  const messages = messagesQuery.data?.items ?? [];
  const detail = selectedConversation.data;

  useEffect(() => {
    setCopilotResult(null);
  }, [selectedId]);

  useEffect(() => {
    messageEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, selectedId]);

  useEffect(() => {
    if (!token) return;
    let disposed = false;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    let heartbeat: ReturnType<typeof setInterval> | undefined;
    let typingTimer: ReturnType<typeof setTimeout> | undefined;
    let socket: WebSocket | null = null;

    const connect = () => {
      if (disposed) return;
      const url = new URL("/api/v1/ws", window.location.href);
      url.protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      url.searchParams.set("token", token);
      socket = new WebSocket(url);
      socketRef.current = socket;

      socket.onopen = () => {
        setConnected(true);
        heartbeat = setInterval(() => {
          if (socket?.readyState === WebSocket.OPEN) socket.send("ping");
        }, 25_000);
        queryClient.invalidateQueries({ queryKey: ["conversations"] });
      };
      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as RealtimeEvent;
          if (message.type === "typing.started") {
            setTypingAgent(true);
            if (typingTimer) clearTimeout(typingTimer);
            typingTimer = setTimeout(() => setTypingAgent(false), 2500);
          }
          if (message.type === "typing.stopped") {
            if (typingTimer) clearTimeout(typingTimer);
            setTypingAgent(false);
          }
          if (message.type === "message.created" || message.type === "conversation.updated" || message.type === "conversation.assigned") {
            queryClient.invalidateQueries({ queryKey: ["conversations"] });
            queryClient.invalidateQueries({ queryKey: ["conversation"] });
            queryClient.invalidateQueries({ queryKey: ["messages"] });
          }
        } catch {
          // Ignore malformed frames; subsequent events remain processable.
        }
      };
      socket.onclose = () => {
        setConnected(false);
        setTypingAgent(false);
        if (heartbeat) clearInterval(heartbeat);
        if (typingTimer) clearTimeout(typingTimer);
        socketRef.current = null;
        if (!disposed) retryTimer = setTimeout(connect, 1800);
      };
      socket.onerror = () => socket?.close();
    };

    connect();
    return () => {
      disposed = true;
      if (retryTimer) clearTimeout(retryTimer);
      if (heartbeat) clearInterval(heartbeat);
      if (typingTimer) clearTimeout(typingTimer);
      socket?.close();
      socketRef.current = null;
    };
  }, [token, queryClient]);

  const sendMutation = useMutation({
    mutationFn: (content: string) => sendMessage(selectedId!, content),
    onMutate: async (content) => {
      const conversationId = selectedId!;
      const queryKey = ["messages", conversationId] as const;
      await queryClient.cancelQueries({ queryKey });
      const previous = queryClient.getQueryData<MessagePage>(queryKey);
      const optimisticMessage: Message = {
        id: "optimistic-" + Date.now(),
        conversation_id: conversationId,
        direction: "out",
        sender_type: "agent",
        content,
        content_type: "text",
        ai_meta: {},
        created_at: new Date().toISOString()
      };
      queryClient.setQueryData<MessagePage>(queryKey, (current) => ({
        items: [...(current?.items ?? []), optimisticMessage],
        next_cursor: current?.next_cursor ?? null
      }));
      return { previous, queryKey, optimisticId: optimisticMessage.id };
    },
    onError: (_error, _content, context) => {
      if (!context) return;
      if (context.previous) {
        queryClient.setQueryData(context.queryKey, context.previous);
      } else {
        queryClient.setQueryData<MessagePage>(context.queryKey, (current) =>
          current
            ? { ...current, items: current.items.filter((item) => item.id !== context.optimisticId) }
            : current
        );
      }
    },
    onSuccess: () => setDraft(""),
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["messages", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
  });

  const inboundMutation = useMutation({
    mutationFn: () => simulateInbound(selectedId!, "Hi, I need an update on my order. Can you help?"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["messages", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
    }
  });

  const updateMutation = useMutation({
    mutationFn: (changes: Partial<Pick<Conversation, "status" | "priority" | "tags">>) =>
      updateConversation(selectedId!, changes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
  });

  const assignMutation = useMutation({
    mutationFn: () => assignConversation(selectedId!, user!.id, user!.team_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
  });

  const autoAssignMutation = useMutation({
    mutationFn: () => autoAssignConversation(selectedId!, routingStrategy),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
  });

  const copilotMutation = useMutation({
    mutationFn: () => analyzeConversation(selectedId!),
    onSuccess: (result) => {
      setCopilotResult(result);
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
  });

  const channelOptions = useMemo(
    () => Array.from(new Set((conversationQuery.data?.items ?? []).map((item) => item.channel))),
    [conversationQuery.data]
  );
  const isResolved = detail?.status === "resolved";

  function submitDraft() {
    const content = draft.trim();
    if (!content || !selectedId || sendMutation.isPending) return;
    sendMutation.mutate(content);
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ type: "typing.stopped", conversation_id: selectedId }));
    }
  }

  function handleSend(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    submitDraft();
  }

  function handleDraftChange(value: string) {
    setDraft(value);
    if (selectedId && socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ type: "typing.started", conversation_id: selectedId }));
    }
  }

  function addTag(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = tagDraft.trim().toLowerCase();
    if (!value || !detail || detail.tags.includes(value)) return;
    updateMutation.mutate({ tags: [...detail.tags, value] });
    setTagDraft("");
  }

  return (
    <div className="workspace">
      <aside className="app-sidebar">
        <div className="sidebar-brand">
          <span className="brand-mark"><Headset size={19} /></span>
          <span>unified<span className="brand-accent">desk</span></span>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar">U</div>
          <div><strong>UnifiedDesk</strong><small>Support workspace</small></div>
          <ChevronDown size={15} />
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <button className="sidebar-link active"><Inbox size={17} /><span>Inbox</span><span className="sidebar-count">{conversations.length}</span></button>
        <button className="sidebar-link" onClick={() => onNavigate("automations")}><Workflow size={17} /><span>Automations</span></button>
        <button className="sidebar-link" onClick={() => onNavigate("analytics")}><BarChart3 size={17} /><span>Analytics</span></button>
        <div className="sidebar-section-label channels-label">CHANNELS</div>
        <button className={"channel-link " + (channelFilter === "all" ? "selected" : "")} onClick={() => setChannelFilter("all")}><span className="channel-dot all-dot"><MessageCircle size={12} /></span>All channels</button>
        {channelOptions.map((channel) => (
          <button key={channel} className={"channel-link " + (channelFilter === channel ? "selected" : "")} onClick={() => setChannelFilter(channel)}>
            <span className={"channel-dot " + channelClass(channel)}>{channelInitial(channel)}</span>{channelLabel(channel)}
          </button>
        ))}
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span className="online-dot" />System operational</div>
          <div className="profile-row">
            <div className="profile-avatar">{initials(user?.name)}</div>
            <div className="profile-meta"><strong>{user?.name}</strong><small>{user?.role}</small></div>
            <button className="icon-button subtle" title="Sign out" onClick={logout}><LogOut size={16} /></button>
          </div>
        </div>
      </aside>

      <section className="inbox-column">
        <div className="column-heading">
          <div><div className="eyebrow">CUSTOMER SUPPORT</div><h1>Inbox <span>{conversations.length}</span></h1></div>
          <span className={"connection-pill " + (connected ? "connected" : "")}>{connected ? <Wifi size={13} /> : <WifiOff size={13} />}{connected ? "Live" : "Offline"}</span>
        </div>
        <div className="inbox-search"><Search size={16} /><input placeholder="Search conversations…" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
        <div className="status-tabs">
          {(["open", "pending", "resolved", "all"] as StatusFilter[]).map((status) => (
            <button key={status} className={statusFilter === status ? "active" : ""} onClick={() => setStatusFilter(status)}>
              {status === "all" ? "All" : status[0].toUpperCase() + status.slice(1)}
            </button>
          ))}
        </div>
        <div className="conversation-list">
          {conversationQuery.isLoading && <div className="list-state"><span className="spinner" />Loading conversations…</div>}
          {conversationQuery.isError && <div className="list-state error-state">Could not load conversations. Check that the API is running.</div>}
          {!conversationQuery.isLoading && !conversationQuery.isError && conversations.length === 0 && (
            <div className="list-state empty-state"><Inbox size={24} /><strong>No conversations here</strong><span>Try another filter or create demo traffic.</span></div>
          )}
          {conversations.map((conversation) => (
            <ConversationRow key={conversation.id} conversation={conversation} active={selectedId === conversation.id} onClick={() => setSelectedId(conversation.id)} />
          ))}
        </div>
        <div className="list-footer"><span><span className="online-dot" /> Live inbox</span><span>{conversations.length} loaded</span></div>
      </section>

      <main className="thread-column">
        {!selectedId ? (
          <div className="thread-empty"><div className="empty-art"><MessageCircle size={34} /></div><h2>Your inbox is clear</h2><p>Select a conversation to view the full customer thread.</p></div>
        ) : (
          <>
            <header className="thread-header">
              <div className="thread-customer">
                <div className="customer-avatar large">{initials(detail?.customer.name)}</div>
                <div><h2>{detail?.customer.name ?? "Unknown customer"}</h2><div className="thread-subtitle"><span className={"channel-dot mini " + channelClass(detail?.channel ?? "webchat")}>{channelInitial(detail?.channel ?? "webchat")}</span>{channelLabel(detail?.channel ?? "web chat")} <span className="meta-divider">·</span> #{selectedId.slice(0, 8)}</div></div>
              </div>
              <div className="thread-actions"><button className="icon-button" title="More actions"><MoreHorizontal size={19} /></button></div>
            </header>
            <div className="thread-toolbar">
              <div className={"status-pill " + (detail?.status ?? "open")}><span />{detail?.status ?? "Loading"}</div>
              <span className={"priority-label priority-" + (detail?.priority ?? "normal")}>{detail?.priority ?? "normal"} priority</span>
              <div className="toolbar-spacer" />
              <button className="text-action" onClick={() => updateMutation.mutate({ status: isResolved ? "open" : "resolved" })} disabled={updateMutation.isPending}>
                <Check size={14} />{isResolved ? "Reopen" : "Resolve"}
              </button>
            </div>
            <div className="message-stream">
              <div className="thread-date"><span />CONVERSATION HISTORY<span /></div>
              {messagesQuery.isLoading && <div className="list-state">Loading messages…</div>}
              {messagesQuery.isError && <div className="list-state error-state">Could not load this message history.</div>}
              {messages.map((message) => <MessageBubble key={message.id} message={message} />)}
              {typingAgent && <div className="typing-indicator"><span /><span /><span /> Agent is typing</div>}
              <div ref={messageEndRef} />
            </div>
            <div className="composer-wrap">
              {sendMutation.isError && <div className="inline-error">{sendMutation.error.message}</div>}
              {inboundMutation.isError && <div className="inline-error">{inboundMutation.error.message}</div>}
              {copilotMutation.isError && <div className="inline-error">{copilotMutation.error.message}</div>}
              <form className="composer" onSubmit={handleSend}>
                <textarea
                  value={draft}
                  onChange={(event) => handleDraftChange(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      event.currentTarget.form?.requestSubmit();
                    }
                  }}
                  placeholder={isResolved ? "Reopen this conversation to reply…" : "Write a reply…"}
                  disabled={isResolved || sendMutation.isPending}
                  rows={2}
                />
                <div className="composer-footer">
                  <div className="composer-tools">
                    <button type="button" className="icon-button subtle" title="Attachments (not implemented)" disabled><Paperclip size={16} /></button>
                    <button type="button" className="copilot-trigger" title="Analyze this conversation with AI" onClick={() => copilotMutation.mutate()} disabled={copilotMutation.isPending || messages.length === 0}><Sparkles size={14} />{copilotMutation.isPending ? "Analyzing…" : "AI Copilot"}</button>
                    <span className="composer-hint">Shift + Enter for a new line</span>
                  </div>
                  <div className="composer-actions">
                    <button type="button" className="simulate-button" onClick={() => inboundMutation.mutate()} disabled={inboundMutation.isPending}><ArrowDownLeft size={14} />{inboundMutation.isPending ? "Simulating…" : "Simulate inbound"}</button>
                    <button className="send-button" disabled={!draft.trim() || isResolved || sendMutation.isPending} title="Send reply"><Send size={15} />Send</button>
                  </div>
                </div>
              </form>
            </div>
          </>
        )}
      </main>

      <aside className="details-column">
        <div className="details-heading"><h3>Customer details</h3><span className="details-kicker">PROFILE</span></div>
        {detail ? (
          <>
            <div className="customer-profile">
              <div className="customer-avatar profile-large">{initials(detail.customer.name)}</div>
              <h2>{detail.customer.name ?? "Unknown customer"}</h2>
              <span>Conversation started {new Date(detail.created_at).toLocaleDateString([], { month: "short", day: "numeric" })}</span>
            </div>
            <div className="detail-section">
              <div className="detail-section-title">ASSIGNMENT <button className="text-action small" onClick={() => assignMutation.mutate()} disabled={assignMutation.isPending}><Plus size={13} />Assign to me</button></div>
              <div className="assignee-card"><div className="assignee-avatar">{initials(detail.assignee?.name ?? user?.name)}</div><div><strong>{detail.assignee?.name ?? "Unassigned"}</strong><small>{detail.assignee?.email ?? "No agent assigned"}</small></div><ChevronDown size={15} /></div>
              <div className="auto-route-controls"><select aria-label="Automatic routing strategy" value={routingStrategy} onChange={(event) => setRoutingStrategy(event.target.value as RoutingStrategy)}><option value="least_loaded">Least loaded</option><option value="round_robin">Round robin</option></select><button className="auto-route-button" onClick={() => autoAssignMutation.mutate()} disabled={autoAssignMutation.isPending || isResolved || !detail.team_id}><Route size={13} />{autoAssignMutation.isPending ? "Routing…" : "Auto-assign"}</button></div>{!detail.team_id && <div className="muted-copy">Select a team before using automatic routing.</div>}
              {autoAssignMutation.isError && <div className="inline-error">{autoAssignMutation.error.message}</div>}
              {assignMutation.isError && <div className="inline-error">{assignMutation.error.message}</div>}
            </div>
            <div className="detail-section">
              <div className="detail-section-title">CONVERSATION</div>
              <div className="detail-field"><span>Status</span><strong className={"field-status " + detail.status}>{detail.status}</strong></div>
              <div className="detail-field"><span>Priority</span><select value={detail.priority} onChange={(event) => updateMutation.mutate({ priority: event.target.value as ConversationPriority })}><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select></div>
              <div className="detail-field"><span>Last activity</span><strong>{timeLabel(detail.last_message_at)}</strong></div>
            </div>
            <div className="detail-section">
              <div className="detail-section-title"><span>TAGS</span><Tag size={14} /></div>
              <div className="tag-list">
                {detail.tags.map((tag) => <span className="tag-chip" key={tag}>{tag}<button title={"Remove " + tag} onClick={() => updateMutation.mutate({ tags: detail.tags.filter((item) => item !== tag) })}><X size={11} /></button></span>)}
                {detail.tags.length === 0 && <span className="muted-copy">No tags yet</span>}
              </div>
              <form className="tag-add" onSubmit={addTag}><input value={tagDraft} onChange={(event) => setTagDraft(event.target.value)} placeholder="Add a tag…" /><button disabled={!tagDraft.trim()}><Plus size={14} /></button></form>
            </div>
            <div className="detail-section">
              <div className="detail-section-title">AI INSIGHTS <Sparkles size={14} /></div>
              <div className="insight-card"><div><span className="insight-icon"><ShieldCheck size={14} /></span><strong>Detected intent</strong></div><p>{detail.intent?.replaceAll("_", " ") ?? "Not classified yet"}</p></div>
              <div className="insight-card"><div><span className="insight-icon sentiment"><Activity size={14} /></span><strong>Sentiment</strong></div><p>{detail.sentiment === null ? "Not analyzed yet" : detail.sentiment > 0.25 ? "Positive" : detail.sentiment < -0.25 ? "Negative" : "Neutral"}{detail.sentiment !== null && <small> · score {detail.sentiment.toFixed(2)}</small>}</p></div>
              {copilotResult && <div className="copilot-result">
                <div className="copilot-result-heading"><Sparkles size={14} /><strong>Copilot analysis</strong><small>{copilotResult.provider}</small></div>
                <p className="copilot-summary">{copilotResult.summary}</p>
                <div className="copilot-meta"><span>Intent: <strong>{copilotResult.intent.replaceAll("_", " ")}</strong></span><span>Confidence: <strong>{Math.round(copilotResult.confidence * 100)}%</strong></span></div>
                <div className="copilot-suggestion"><span>Suggested reply · review before sending</span><p>{copilotResult.suggested_reply}</p><button type="button" onClick={() => setDraft(copilotResult.suggested_reply)}>Use this draft</button></div>
                {copilotResult.automation_outcomes.length > 0 && <small className="copilot-automation-note">{copilotResult.automation_outcomes.length} sentiment automation(s) evaluated.</small>}
              </div>}
            </div>
          </>
        ) : (
          <div className="details-loading">Loading customer profile…</div>
        )}
        <div className="details-footer"><LifeBuoy size={14} /> Customer context at a glance</div>
      </aside>
    </div>
  );
}

function ConversationRow({
  conversation,
  active,
  onClick
}: {
  conversation: Conversation;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button className={"conversation-row " + (active ? "active" : "")} onClick={onClick}>
      <div className="row-avatar-wrap">
        <div className="customer-avatar">{initials(conversation.customer.name)}</div>
        <span className={"channel-badge " + channelClass(conversation.channel)}>{channelInitial(conversation.channel)}</span>
      </div>
      <div className="row-content">
        <div className="row-top"><strong>{conversation.customer.name ?? "Unknown customer"}</strong><time>{timeLabel(conversation.last_message_at)}</time></div>
        <div className="row-preview">{conversation.intent?.replaceAll("_", " ") ?? "Conversation started"}</div>
        <div className="row-bottom"><span className={"priority-dot priority-" + conversation.priority} />{conversation.assignee?.name ?? "Unassigned"}<span className="row-status">{conversation.status}</span></div>
      </div>
    </button>
  );
}

function MessageBubble({ message }: { message: Message }) {
  const outgoing = message.direction === "out";
  return (
    <div className={"message-line " + (outgoing ? "outgoing" : "incoming")}>
      {!outgoing && <div className="message-avatar">CU</div>}
      <div className="message-body">
        <div className="message-meta">{outgoing ? "You" : message.sender_type === "bot" ? "UnifiedDesk bot" : "Customer"} <span>·</span> {new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
        <div className="message-bubble" dir="auto">{message.content}</div>
        {outgoing && <div className="message-receipt"><CheckCheck size={13} /> Sent</div>}
      </div>
      {outgoing && <div className="message-avatar agent-avatar">ME</div>}
    </div>
  );
}
