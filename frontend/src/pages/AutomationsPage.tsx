import { FormEvent, useEffect, useState } from "react";
import {
  Activity, ArrowLeft, BarChart3, Bot, CheckCircle2, CircleAlert, Clock3, FlaskConical,
  ListChecks, LoaderCircle, Power, RefreshCw, Save, Trash2, Workflow, X
} from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createAutomationRule, deleteAutomationRule, dryRunAutomationRule,
  getAutomationLogs, getAutomationRules, updateAutomationRule
} from "../api/client";
import type {
  AutomationActionType, AutomationLog, AutomationRule, AutomationRulePayload,
  AutomationTrigger
} from "../api/types";
import { useAuthStore } from "../store/auth";

const triggerLabels: Record<AutomationTrigger, string> = {
  message_received: "Message received",
  keyword_match: "Keyword match",
  sentiment_negative: "Negative sentiment",
  agent_unavailable: "Agent unavailable"
};

const actionLabels: Record<AutomationActionType, string> = {
  add_tag: "Add conversation tag",
  set_priority: "Set priority",
  assign_to_team: "Assign to team",
  escalate_to_human: "Escalate to human",
  send_auto_reply: "Send automatic reply"
};

const emptyForm = {
  name: "",
  trigger: "keyword_match" as AutomationTrigger,
  keyword: "",
  action: "add_tag" as AutomationActionType,
  value: "",
  execution_order: "100"
};

function actionDescription(action: { type: AutomationActionType; value?: string }) {
  if (action.type === "escalate_to_human") return actionLabels[action.type];
  if (action.type === "set_priority") return "Set priority to " + action.value;
  if (action.type === "add_tag") return "Add tag: " + action.value;
  if (action.type === "assign_to_team") return "Assign to team " + (action.value ?? "");
  return "Auto-reply: " + (action.value ?? "");
}

function dateTime(value: string) {
  return new Date(value).toLocaleString([], {
    month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"
  });
}

function logSummary(log: AutomationLog) {
  const details = log.details as { trigger?: string; actions_executed?: unknown[] };
  return {
    trigger: details.trigger ?? "Unknown trigger",
    count: Array.isArray(details.actions_executed) ? details.actions_executed.length : 0
  };
}

export default function AutomationsPage({ onNavigate }: { onNavigate: (page: "inbox" | "automations" | "analytics") => void }) {
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [sampleContent, setSampleContent] = useState("I need help with my order. This is really frustrating.");
  const [notice, setNotice] = useState("");

  const rulesQuery = useQuery({
    queryKey: ["automation-rules"],
    queryFn: getAutomationRules
  });
  const logsQuery = useQuery({
    queryKey: ["automation-logs"],
    queryFn: () => getAutomationLogs(50)
  });
  const rules = rulesQuery.data ?? [];
  const enabledCount = rules.filter((rule) => rule.enabled).length;

  const saveMutation = useMutation({
    mutationFn: (payload: AutomationRulePayload) =>
      editingId
        ? updateAutomationRule(editingId, payload)
        : createAutomationRule(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["automation-rules"] });
      queryClient.invalidateQueries({ queryKey: ["automation-logs"] });
      setForm(emptyForm);
      setEditingId(null);
      setNotice("Rule saved.");
    },
    onError: (error) => setNotice(error.message)
  });

  const toggleMutation = useMutation({
    mutationFn: ({ rule, enabled }: { rule: AutomationRule; enabled: boolean }) =>
      updateAutomationRule(rule.id, { enabled }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["automation-rules"] }),
    onError: (error) => setNotice(error.message)
  });

  const deleteMutation = useMutation({
    mutationFn: deleteAutomationRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["automation-rules"] });
      queryClient.invalidateQueries({ queryKey: ["automation-logs"] });
      setNotice("Rule deleted.");
      if (editingId) cancelEdit();
    },
    onError: (error) => setNotice(error.message)
  });

  const dryRunMutation = useMutation({
    mutationFn: (rule: AutomationRule) => dryRunAutomationRule(rule.id, {
      trigger: rule.trigger,
      content: sampleContent,
      sentiment: -0.8
    }),
  });

  useEffect(() => {
    if (!notice) return;
    const timeout = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(timeout);
  }, [notice]);

  function cancelEdit() {
    setEditingId(null);
    setForm(emptyForm);
  }

  function beginEdit(rule: AutomationRule) {
    const firstAction = rule.actions[0];
    const conditions = rule.conditions as { keywords?: string[] };
    setEditingId(rule.id);
    setForm({
      name: rule.name,
      trigger: rule.trigger,
      keyword: (conditions.keywords ?? []).join(", "),
      action: firstAction?.type ?? "add_tag",
      value: firstAction?.value ?? "",
      execution_order: String(rule.execution_order)
    });
    setNotice("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function submitRule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const conditions: Record<string, unknown> = {};
    if (form.trigger === "keyword_match") {
      const keywords = form.keyword.split(",").map((item) => item.trim()).filter(Boolean);
      if (!keywords.length) {
        setNotice("Enter at least one keyword.");
        return;
      }
      conditions.keywords = keywords;
    }
    if (form.trigger === "sentiment_negative") conditions.sentiment_below = -0.5;
    const action = form.action === "escalate_to_human"
      ? { type: form.action }
      : { type: form.action, value: form.value.trim() };
    if (form.action !== "escalate_to_human" && !form.value.trim()) {
      setNotice("This action requires a value.");
      return;
    }
    saveMutation.mutate({
      name: form.name.trim(),
      enabled: true,
      trigger: form.trigger,
      conditions,
      actions: [action, ...(rules.find((rule) => rule.id === editingId)?.actions.slice(1) ?? [])],
      execution_order: Number(form.execution_order) || 100
    });
  }

  const needsValue = form.action !== "escalate_to_human";

  return (
    <div className="automation-shell">
      <aside className="app-sidebar">
        <div className="sidebar-brand">
          <span className="brand-mark"><Workflow size={19} /></span>
          <span>unified<span className="brand-accent">desk</span></span>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar">U</div>
          <div><strong>UnifiedDesk</strong><small>Support workspace</small></div>
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <button className="sidebar-link" onClick={() => onNavigate("inbox")}><ArrowLeft size={17} /><span>Inbox</span></button>
        <button className="sidebar-link active"><Workflow size={17} /><span>Automations</span><span className="sidebar-count">{enabledCount}</span></button>
        <button className="sidebar-link" onClick={() => onNavigate("analytics")}><BarChart3 size={17} /><span>Analytics</span></button>
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span className="online-dot" />Automation engine</div>
          <div className="profile-row">
            <div className="profile-avatar">{(user?.name ?? "U").split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</div>
            <div className="profile-meta"><strong>{user?.name}</strong><small>{user?.role}</small></div>
          </div>
        </div>
      </aside>

      <main className="automation-main">
        <header className="automation-header">
          <div>
            <div className="eyebrow">WORKSPACE / OPERATIONS</div>
            <h1>Automations</h1>
            <p>Define how UnifiedDesk reacts to incoming customer conversations.</p>
          </div>
          <button className="automation-refresh" onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["automation-rules"] });
            queryClient.invalidateQueries({ queryKey: ["automation-logs"] });
          }}><RefreshCw size={14} /> Refresh</button>
        </header>

        <section className="automation-stats">
          <div className="automation-stat"><span className="stat-icon violet"><Workflow size={17} /></span><div><strong>{rules.length}</strong><small>Total rules</small></div></div>
          <div className="automation-stat"><span className="stat-icon green"><Power size={17} /></span><div><strong>{enabledCount}</strong><small>Enabled rules</small></div></div>
          <div className="automation-stat"><span className="stat-icon blue"><Activity size={17} /></span><div><strong>{logsQuery.data?.length ?? "—"}</strong><small>Recent executions</small></div></div>
        </section>

        <div className="automation-grid">
          <section className="automation-panel rule-editor">
            <div className="automation-panel-heading">
              <div><span className="panel-kicker">{editingId ? "UPDATE AUTOMATION" : "RULE BUILDER"}</span><h2>{editingId ? "Edit rule" : "Create a rule"}</h2></div>
              {editingId && <button className="icon-button" onClick={cancelEdit} title="Cancel editing"><X size={15} /></button>}
            </div>
            <form className="automation-form" onSubmit={submitRule}>
              <label>Rule name<input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="e.g. Route billing questions" maxLength={120} required /></label>
              <label>When this happens<select value={form.trigger} onChange={(event) => setForm({ ...form, trigger: event.target.value as AutomationTrigger })}>
                {Object.entries(triggerLabels).map(([value, label]) => <option key={value} value={value} disabled={value === "agent_unavailable"}>{value === "agent_unavailable" ? label + " (coming soon)" : label}</option>)}
              </select></label>
              {form.trigger === "keyword_match" && <label>Keywords <small>Separate multiple keywords with commas</small><input value={form.keyword} onChange={(event) => setForm({ ...form, keyword: event.target.value })} placeholder="refund, billing, invoice" required /></label>}
              {form.trigger === "sentiment_negative" && <div className="automation-note"><Activity size={14} /> Runs when a conversation already has a sentiment score below -0.5. Sentiment scoring is provided by the AI milestone.</div>}
              {form.trigger === "agent_unavailable" && <div className="automation-note"><CircleAlert size={14} /> This trigger is reserved in the API but is not yet connected to an agent availability event.</div>}
              <div className="automation-form-divider"><span>THEN DO THIS</span></div>
              <label>Action<select value={form.action} onChange={(event) => setForm({ ...form, action: event.target.value as AutomationActionType, value: "" })}>
                {Object.entries(actionLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select></label>
              {needsValue && <label>{form.action === "set_priority" ? "Priority" : form.action === "send_auto_reply" ? "Reply text" : form.action === "assign_to_team" ? "Team ID" : "Tag value"}
                {form.action === "set_priority" ? <select value={form.value} onChange={(event) => setForm({ ...form, value: event.target.value })} required><option value="">Choose priority</option><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select> :
                <input value={form.value} onChange={(event) => setForm({ ...form, value: event.target.value })} placeholder={form.action === "send_auto_reply" ? "Thanks for contacting us…" : form.action === "assign_to_team" ? "Paste a team UUID" : "vip"} required /> }
              </label>}
              <label>Execution order<input type="number" min="0" max="10000" value={form.execution_order} onChange={(event) => setForm({ ...form, execution_order: event.target.value })} /></label>
              {notice && <div className="inline-error">{notice}</div>}
              <div className="automation-form-actions">
                {editingId && <button type="button" className="secondary-button" onClick={cancelEdit}>Cancel</button>}
                <button className="primary-button" disabled={saveMutation.isPending || !form.name.trim()}><Save size={14} />{saveMutation.isPending ? "Saving…" : editingId ? "Update rule" : "Create rule"}</button>
              </div>
            </form>
          </section>

          <div className="automation-right-column">
            <section className="automation-panel rules-panel">
              <div className="automation-panel-heading">
                <div><span className="panel-kicker">AUTOMATION LIBRARY</span><h2>Rules <span className="heading-count">{rules.length}</span></h2></div>
                <ListChecks size={18} />
              </div>
              {rulesQuery.isLoading && <div className="automation-empty"><LoaderCircle className="spin-icon" size={18} />Loading rules…</div>}
              {rulesQuery.isError && <div className="automation-empty error-state">Could not load automation rules.</div>}
              {!rulesQuery.isLoading && !rules.length && <div className="automation-empty">No rules yet. Create your first automation.</div>}
              <div className="automation-rule-list">
                {rules.map((rule) => (
                  <article className={"automation-rule-card " + (!rule.enabled ? "disabled-rule" : "")} key={rule.id}>
                    <div className="rule-card-top">
                      <div className="rule-title-wrap"><span className={"rule-state-dot " + (rule.enabled ? "enabled" : "")} /><div><h3>{rule.name}</h3><small>{triggerLabels[rule.trigger] ?? rule.trigger} · Order {rule.execution_order}</small></div></div>
                      <span className={"rule-status " + (rule.enabled ? "on" : "")}>{rule.enabled ? "Enabled" : "Paused"}</span>
                    </div>
                    <div className="rule-action-list">{rule.actions.map((action, index) => <span key={index}><Bot size={12} />{actionDescription(action)}</span>)}</div>
                    <div className="rule-card-footer">
                      <button onClick={() => dryRunMutation.mutate(rule)} disabled={dryRunMutation.isPending}><FlaskConical size={13} />Test</button>
                      <button onClick={() => beginEdit(rule)}><Save size={13} />Edit</button>
                      <button onClick={() => toggleMutation.mutate({ rule, enabled: !rule.enabled })} disabled={toggleMutation.isPending}><Power size={13} />{rule.enabled ? "Pause" : "Enable"}</button>
                      <button className="danger-action" onClick={() => {
                        if (window.confirm("Delete the rule '" + rule.name + "'?")) deleteMutation.mutate(rule.id);
                      }} disabled={deleteMutation.isPending}><Trash2 size={13} /></button>
                    </div>
                  </article>
                ))}
              </div>
              {dryRunMutation.isSuccess && <div className={"dry-run-result " + (dryRunMutation.data.matched ? "matched" : "")}>
                {dryRunMutation.data.matched ? <CheckCircle2 size={15} /> : <CircleAlert size={15} />}
                <div><strong>{dryRunMutation.data.matched ? "Rule matched" : "Rule did not match"}</strong><small>{dryRunMutation.data.rule_name} · {dryRunMutation.data.actions.length} action(s) would run</small></div>
              </div>}
              {dryRunMutation.isError && <div className="inline-error">{dryRunMutation.error.message}</div>}
            </section>

            <section className="automation-panel dry-run-panel">
              <div className="automation-panel-heading"><div><span className="panel-kicker">RULE SIMULATOR</span><h2>Dry-run input</h2></div><FlaskConical size={18} /></div>
              <p>Choose Test on a rule to evaluate this sample message. No actions are executed.</p>
              <textarea value={sampleContent} onChange={(event) => setSampleContent(event.target.value)} rows={3} />
              <small>Negative sentiment test score: -0.80</small>
            </section>
          </div>
        </div>

        <section className="automation-panel execution-panel">
          <div className="automation-panel-heading"><div><span className="panel-kicker">AUDIT TRAIL</span><h2>Recent executions</h2></div><span className="execution-count">{logsQuery.data?.length ?? 0} events</span></div>
          {logsQuery.isLoading && <div className="automation-empty">Loading execution history…</div>}
          {logsQuery.isError && <div className="automation-empty error-state">Could not load execution history.</div>}
          {!logsQuery.isLoading && !(logsQuery.data?.length) && <div className="automation-empty">No automation executions recorded yet. Trigger a rule from an incoming message.</div>}
          {!!logsQuery.data?.length && <div className="execution-table-wrap"><table className="execution-table">
            <thead><tr><th>Result</th><th>Trigger</th><th>Actions</th><th>Conversation</th><th>Time</th><th>Details</th></tr></thead>
            <tbody>{logsQuery.data.map((log) => {
              const summary = logSummary(log);
              return <tr key={log.id}>
                <td><span className={"execution-result " + (log.succeeded ? "success" : "failed")}>{log.succeeded ? <CheckCircle2 size={13} /> : <CircleAlert size={13} />}{log.succeeded ? "Success" : "Failed"}</span></td>
                <td>{summary.trigger.replaceAll("_", " ")}</td><td>{summary.count}</td>
                <td><span className="mono-id">{log.conversation_id?.slice(0, 8) ?? "—"}</span></td>
                <td><span className="execution-time"><Clock3 size={12} />{dateTime(log.created_at)}</span></td>
                <td>{log.error_message ? <span className="log-error" title={log.error_message}>{log.error_message}</span> : <span className="muted-copy">Completed</span>}</td>
              </tr>;
            })}</tbody>
          </table></div>}
        </section>
      </main>
    </div>
  );
}
