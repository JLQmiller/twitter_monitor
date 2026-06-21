import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pause, Play, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { ApiError } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export default function Dashboard() {
  const queryClient = useQueryClient();
  const status = useQuery({ queryKey: ["status"], queryFn: api.status });
  const pause = useMutation({
    mutationFn: api.pauseSystem,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["status"] })
  });
  const resume = useMutation({
    mutationFn: api.resumeSystem,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["status"] })
  });

  if (status.isLoading) return <LoadingState label="Loading dashboard" />;
  if (status.isError) return <ErrorState message="Could not load dashboard" onRetry={() => status.refetch()} />;

  const data = status.data!;
  const resumeError = resume.error instanceof ApiError ? resume.error.message : "";

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="System health, browser state, and next monitored handles."
        actions={
          <>
            <button className="button" type="button" onClick={() => status.refetch()}>
              <RefreshCw size={16} /> Refresh
            </button>
            {data.settings.global_enabled ? (
              <button className="button" type="button" onClick={() => pause.mutate()} disabled={pause.isPending}>
                <Pause size={16} /> Pause
              </button>
            ) : (
              <button className="button button-primary" type="button" onClick={() => resume.mutate()} disabled={resume.isPending}>
                <Play size={16} /> Resume
              </button>
            )}
          </>
        }
      />
      {resumeError && <div className="inline-error">{resumeError}</div>}
      <section className="metric-grid">
        <div className="metric"><span>System</span><strong>{data.settings.global_enabled ? "Enabled" : "Paused"}</strong></div>
        <div className="metric"><span>Risk</span><strong>{data.settings.risk_acknowledged ? "Acknowledged" : "Pending"}</strong></div>
        <div className="metric"><span>Browser</span><strong>{data.browser.busy ? "Busy" : "Idle"}</strong></div>
        <div className="metric"><span>Task</span><strong>{data.browser.current_task || "None"}</strong></div>
        <div className="metric"><span>X Login</span><strong>{data.login_status}</strong></div>
        <div className="metric"><span>Runs Today</span><strong>{data.today.runs}</strong></div>
        <div className="metric"><span>New Posts</span><strong>{data.today.posts_new}</strong></div>
      </section>
      <section className="two-column">
        <div className="panel">
          <h2>Due Handles</h2>
          {data.due_accounts.length === 0 ? <EmptyState label="No due monitored handles" /> : (
            <div className="list">
              {data.due_accounts.map((account) => (
                <div className="list-row" key={account.handle}>
                  <strong>@{account.handle}</strong>
                  <span>{account.interval_minutes} min</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="panel">
          <h2>Recent Events</h2>
          {data.events.length === 0 ? <EmptyState label="No recent events" /> : (
            <div className="list">
              {data.events.map((event) => (
                <div className="list-row vertical" key={event.id}>
                  <strong>{event.level} · {event.source}</strong>
                  <span>{event.message}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </>
  );
}
