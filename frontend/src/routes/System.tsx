import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, LogIn, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export default function System() {
  const queryClient = useQueryClient();
  const status = useQuery({ queryKey: ["status"], queryFn: api.status });
  const events = useQuery({ queryKey: ["events"], queryFn: api.events });
  const refreshAll = () => {
    queryClient.invalidateQueries({ queryKey: ["status"] });
    queryClient.invalidateQueries({ queryKey: ["events"] });
  };
  const checkLogin = useMutation({ mutationFn: api.checkLogin, onSuccess: refreshAll });
  const openLogin = useMutation({ mutationFn: api.openLoginBrowser, onSuccess: refreshAll });
  const backup = useMutation({ mutationFn: api.backupDb, onSuccess: refreshAll });

  if (status.isLoading || events.isLoading) return <LoadingState label="Loading system status" />;
  if (status.isError) return <ErrorState message="Could not load system status" onRetry={() => status.refetch()} />;
  if (events.isError) return <ErrorState message="Could not load events" onRetry={() => events.refetch()} />;

  const browserBusy = Boolean(status.data?.browser.busy);

  return (
    <>
      <PageHeader
        title="System"
        description="Browser login, maintenance, and runtime events."
        actions={
          <>
            <button className="button" type="button" onClick={refreshAll}><RefreshCw size={16} /> Refresh</button>
            <button className="button" type="button" onClick={() => checkLogin.mutate()} disabled={browserBusy || checkLogin.isPending}>
              <ShieldCheck size={16} /> Check Login
            </button>
            <button className="button" type="button" onClick={() => openLogin.mutate()} disabled={browserBusy || openLogin.isPending}>
              <LogIn size={16} /> Open Login
            </button>
            <button className="button button-primary" type="button" onClick={() => backup.mutate()} disabled={backup.isPending}>
              <Archive size={16} /> Backup DB
            </button>
          </>
        }
      />
      <section className="metric-grid">
        <div className="metric"><span>Browser</span><strong>{browserBusy ? "Busy" : "Idle"}</strong></div>
        <div className="metric"><span>Task</span><strong>{status.data?.browser.current_task || "None"}</strong></div>
        <div className="metric"><span>Login</span><strong>{status.data?.login_status}</strong></div>
        <div className="metric"><span>Global</span><strong>{status.data?.settings.global_enabled ? "Enabled" : "Paused"}</strong></div>
      </section>
      {checkLogin.data && <div className="notice">Login check: {checkLogin.data.status}</div>}
      {openLogin.data && <div className="notice">{openLogin.data.message}</div>}
      {backup.data && <div className="notice">Backup created: {backup.data.path}</div>}
      {(checkLogin.error || openLogin.error || backup.error) && <div className="inline-error">System action failed.</div>}
      <section className="panel">
        <h2>Events</h2>
        {events.data!.length === 0 ? <EmptyState label="No events recorded" /> : (
          <div className="event-list">
            {events.data!.map((event) => (
              <div className="event-row" key={event.id}>
                <span className={`pill ${event.level === "info" ? "ok" : ""}`}>{event.level}</span>
                <strong>{event.source}</strong>
                <span>{event.message}</span>
                <time>{event.created_at}</time>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
