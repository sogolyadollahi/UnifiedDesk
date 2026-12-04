import { useState } from "react";
import {
  Activity, ArrowDownLeft, ArrowUpRight, BarChart3, Clock3,
  Headset, Inbox, MessageCircle, RefreshCw, Workflow
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { getAnalyticsOverview } from "../api/client";
import { useAuthStore } from "../store/auth";

type Period = 7 | 30 | 90;

function channelName(value: string) {
  if (value === "webchat") return "Web chat";
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function shortDate(value: string) {
  return new Date(value + "T12:00:00").toLocaleDateString([], {
    month: "short",
    day: "numeric"
  });
}

function duration(value: number | null, unit: "min" | "hrs") {
  if (value === null) return "—";
  if (unit === "min") {
    return value < 60 ? value.toFixed(1) + " min" : (value / 60).toFixed(1) + " hrs";
  }
  return value < 1 ? Math.round(value * 60) + " min" : value.toFixed(1) + " hrs";
}

export default function AnalyticsPage({
  onNavigate
}: {
  onNavigate: (page: "inbox" | "automations" | "analytics") => void;
}) {
  const user = useAuthStore((state) => state.user);
  const [period, setPeriod] = useState<Period>(30);
  const query = useQuery({
    queryKey: ["analytics-overview", period],
    queryFn: () => getAnalyticsOverview(period)
  });
  const data = query.data;
  const maxDaily = Math.max(1, ...(data?.daily.map((item) => item.conversations) ?? [0]));
  const maxChannel = Math.max(1, ...(data?.channels.map((item) => item.count) ?? [0]));
  const totalStatus = data?.statuses.reduce((sum, item) => sum + item.count, 0) ?? 0;

  return (
    <div className="analytics-shell">
      <aside className="app-sidebar">
        <div className="sidebar-brand">
          <span className="brand-mark"><Headset size={19} /></span>
          <span>unified<span className="brand-accent">desk</span></span>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar">U</div>
          <div><strong>UnifiedDesk</strong><small>Support workspace</small></div>
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <button className="sidebar-link" onClick={() => onNavigate("inbox")}><Inbox size={17} /><span>Inbox</span></button>
        <button className="sidebar-link" onClick={() => onNavigate("automations")}><Workflow size={17} /><span>Automations</span></button>
        <button className="sidebar-link active"><BarChart3 size={17} /><span>Analytics</span></button>
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span className="online-dot" />Operations overview</div>
          <div className="profile-row">
            <div className="profile-avatar">{(user?.name ?? "U").split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</div>
            <div className="profile-meta"><strong>{user?.name}</strong><small>{user?.role}</small></div>
          </div>
        </div>
      </aside>

      <main className="analytics-main">
        <header className="analytics-header">
          <div>
            <div className="eyebrow">WORKSPACE / PERFORMANCE</div>
            <h1>Analytics</h1>
            <p>Measure support volume, response performance, and team workload.</p>
          </div>
          <div className="analytics-toolbar">
            <div className="period-switch">
              {([7, 30, 90] as Period[]).map((days) => (
                <button key={days} className={period === days ? "active" : ""} onClick={() => setPeriod(days)}>{days} days</button>
              ))}
            </div>
            <button className="automation-refresh" onClick={() => query.refetch()} disabled={query.isFetching}><RefreshCw size={14} className={query.isFetching ? "spin-icon" : ""} /> Refresh</button>
          </div>
        </header>

        {query.isLoading && <div className="analytics-state">Loading analytics…</div>}
        {query.isError && <div className="analytics-state error-state">Could not load analytics. Check that the backend and database are running.</div>}
        {data && (
          <>
            <div className="analytics-range">Showing {shortDate(data.start_date)} – {shortDate(data.end_date)}</div>
            <section className="analytics-kpis">
              <article className="analytics-kpi">
                <span className="analytics-kpi-icon violet"><MessageCircle size={17} /></span>
                <div><small>Total conversations</small><strong>{data.kpis.total_conversations.toLocaleString()}</strong><span>Created in selected period</span></div>
              </article>
              <article className="analytics-kpi">
                <span className="analytics-kpi-icon green"><Clock3 size={17} /></span>
                <div><small>First response</small><strong>{duration(data.kpis.avg_first_response_minutes, "min")}</strong><span>Average time to first agent reply</span></div>
              </article>
              <article className="analytics-kpi">
                <span className="analytics-kpi-icon blue"><Activity size={17} /></span>
                <div><small>Resolution time</small><strong>{duration(data.kpis.avg_resolution_hours, "hrs")}</strong><span>Average time to resolve</span></div>
              </article>
              <article className="analytics-kpi">
                <span className="analytics-kpi-icon amber"><ArrowDownLeft size={17} /></span>
                <div><small>Messages handled</small><strong>{(data.kpis.inbound_messages + data.kpis.outbound_messages).toLocaleString()}</strong><span>{data.kpis.inbound_messages} inbound · {data.kpis.outbound_messages} outbound</span></div>
              </article>
            </section>

            <section className="analytics-primary-grid">
              <article className="analytics-panel">
                <div className="analytics-panel-heading"><div><span className="panel-kicker">VOLUME</span><h2>Conversation activity</h2></div><span className="analytics-legend"><i /> Created <i className="resolved-dot" /> Resolved</span></div>
                <div className="daily-chart">
                  {data.daily.map((item) => (
                    <div className="daily-column" key={item.date} title={shortDate(item.date) + ": " + item.conversations + " created, " + item.resolved + " resolved"}>
                      <div className="daily-bars">
                        <span className="daily-created" style={{ height: ((item.conversations / maxDaily) * 100) + "%" }} />
                        <span className="daily-resolved" style={{ height: ((item.resolved / maxDaily) * 100) + "%" }} />
                      </div>
                      {(period === 7 || data.daily.indexOf(item) % (period === 30 ? 5 : 15) === 0) && <small>{shortDate(item.date)}</small>}
                    </div>
                  ))}
                </div>
              </article>

              <article className="analytics-panel">
                <div className="analytics-panel-heading"><div><span className="panel-kicker">DISTRIBUTION</span><h2>Conversation status</h2></div></div>
                <div className="status-total"><strong>{totalStatus}</strong><span>conversations</span></div>
                <div className="status-stacked">
                  {data.statuses.map((item) => (
                    <span key={item.label} className={"status-segment " + item.label} style={{ width: (totalStatus ? item.count / totalStatus * 100 : 0) + "%" }} />
                  ))}
                </div>
                <div className="status-breakdown">
                  {data.statuses.map((item) => (
                    <div key={item.label}><span className={"status-key " + item.label} /> <span>{item.label}</span><strong>{item.count}</strong><small>{totalStatus ? Math.round(item.count / totalStatus * 100) : 0}%</small></div>
                  ))}
                </div>
              </article>
            </section>

            <section className="analytics-secondary-grid">
              <article className="analytics-panel">
                <div className="analytics-panel-heading"><div><span className="panel-kicker">CHANNELS</span><h2>Conversation sources</h2></div></div>
                {data.channels.length === 0 ? <p className="analytics-empty">No channel data for this period.</p> : (
                  <div className="channel-bars">
                    {data.channels.map((item) => (
                      <div className="channel-bar-row" key={item.label}>
                        <span>{channelName(item.label)}</span>
                        <div><i style={{ width: (item.count / maxChannel * 100) + "%" }} /></div>
                        <strong>{item.count}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </article>

              <article className="analytics-panel">
                <div className="analytics-panel-heading"><div><span className="panel-kicker">TEAM</span><h2>Agent workload</h2></div><span className="agent-count">{data.agents.length} agents</span></div>
                {data.agents.length === 0 ? <p className="analytics-empty">No assigned conversations in this period.</p> : (
                  <div className="agent-workload-table">
                    <div className="agent-workload-head"><span>Agent</span><span>Active</span><span>Resolved</span></div>
                    {data.agents.map((agent) => (
                      <div className="agent-workload-row" key={agent.agent_id}>
                        <span><i>{agent.name.split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</i>{agent.name}</span>
                        <strong>{agent.active_conversations}</strong>
                        <strong>{agent.resolved_conversations}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </article>
            </section>
          </>
        )}
        <footer className="analytics-footer"><ArrowUpRight size={13} /> Metrics are calculated from stored conversations and messages. First response and resolution averages exclude conversations without the required timestamps.</footer>
      </main>
    </div>
  );
}
