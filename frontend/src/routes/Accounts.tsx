import { FormEvent, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Pause, Play, Plus, Save, Trash2 } from "lucide-react";
import { api, type AccountInput } from "../api/client";
import type { Account } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

type Draft = {
  interval_minutes: string;
  max_posts_per_run: string;
  tags: string;
  priority: string;
};

const blankAccount: AccountInput = {
  handle: "",
  enabled: true,
  interval_minutes: 60,
  max_posts_per_run: 30,
  tags: [],
  priority: "normal"
};

function toDraft(account: Account): Draft {
  return {
    interval_minutes: String(account.interval_minutes),
    max_posts_per_run: String(account.max_posts_per_run),
    tags: account.tags.join(", "),
    priority: account.priority
  };
}

export default function Accounts() {
  const queryClient = useQueryClient();
  const [newAccount, setNewAccount] = useState<AccountInput>(blankAccount);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const accounts = useQuery({ queryKey: ["accounts"], queryFn: api.accounts });

  useEffect(() => {
    if (!accounts.data) return;
    setDrafts((current) => {
      const next = { ...current };
      for (const account of accounts.data) {
        if (!next[account.handle]) next[account.handle] = toDraft(account);
      }
      return next;
    });
  }, [accounts.data]);

  function invalidate() {
    queryClient.invalidateQueries({ queryKey: ["accounts"] });
    queryClient.invalidateQueries({ queryKey: ["status"] });
  }

  const create = useMutation({ mutationFn: api.createAccount, onSuccess: () => { setNewAccount(blankAccount); invalidate(); } });
  const update = useMutation({ mutationFn: ({ handle, input }: { handle: string; input: Partial<AccountInput> }) => api.updateAccount(handle, input), onSuccess: invalidate });
  const pause = useMutation({ mutationFn: api.pauseAccount, onSuccess: invalidate });
  const resume = useMutation({ mutationFn: api.resumeAccount, onSuccess: invalidate });
  const remove = useMutation({ mutationFn: api.deleteAccount, onSuccess: invalidate });
  const fetchNow = useMutation({ mutationFn: api.fetchNow, onSuccess: invalidate });

  function submitNew(event: FormEvent) {
    event.preventDefault();
    create.mutate({
      ...newAccount,
      handle: newAccount.handle.trim().replace(/^@/, "").toLowerCase(),
      tags: newAccount.tags
    });
  }

  function save(account: Account) {
    const draft = drafts[account.handle];
    if (!draft) return;
    update.mutate({
      handle: account.handle,
      input: {
        interval_minutes: Number(draft.interval_minutes),
        max_posts_per_run: Number(draft.max_posts_per_run),
        tags: draft.tags.split(",").map((item) => item.trim()).filter(Boolean),
        priority: draft.priority,
        enabled: account.enabled
      }
    });
  }

  if (accounts.isLoading) return <LoadingState label="Loading monitored handles" />;
  if (accounts.isError) return <ErrorState message="Could not load monitored handles" onRetry={() => accounts.refetch()} />;

  return (
    <>
      <PageHeader title="Monitored Handles" description="X/Twitter handles collected by the local browser task runner." />
      <form className="panel form-grid" onSubmit={submitNew}>
        <label className="field">
          <span>Handle</span>
          <input value={newAccount.handle} onChange={(event) => setNewAccount({ ...newAccount, handle: event.target.value })} placeholder="alice" />
        </label>
        <label className="field">
          <span>Interval minutes</span>
          <input type="number" min={5} value={newAccount.interval_minutes} onChange={(event) => setNewAccount({ ...newAccount, interval_minutes: Number(event.target.value) })} />
        </label>
        <label className="field">
          <span>Max posts</span>
          <input type="number" min={1} max={200} value={newAccount.max_posts_per_run} onChange={(event) => setNewAccount({ ...newAccount, max_posts_per_run: Number(event.target.value) })} />
        </label>
        <label className="field">
          <span>Tags</span>
          <input value={newAccount.tags.join(", ")} onChange={(event) => setNewAccount({ ...newAccount, tags: event.target.value.split(",").map((item) => item.trim()).filter(Boolean) })} />
        </label>
        <button className="button button-primary form-action" type="submit" disabled={!newAccount.handle.trim() || create.isPending}>
          <Plus size={16} /> Add
        </button>
      </form>
      {create.error && <div className="inline-error">Could not create handle.</div>}
      {accounts.data!.length === 0 ? <EmptyState label="No monitored handles yet" /> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Handle</th>
                <th>Status</th>
                <th>Interval</th>
                <th>Max</th>
                <th>Tags</th>
                <th>Last</th>
                <th>Next</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {accounts.data!.map((account) => {
                const draft = drafts[account.handle] || toDraft(account);
                const busy = fetchNow.isPending || update.isPending || pause.isPending || resume.isPending || remove.isPending;
                return (
                  <tr key={account.handle}>
                    <td><strong>@{account.handle}</strong></td>
                    <td><span className={`pill ${account.enabled ? "ok" : ""}`}>{account.enabled ? "enabled" : "paused"}</span></td>
                    <td><input className="cell-input" type="number" min={5} value={draft.interval_minutes} onChange={(event) => setDrafts({ ...drafts, [account.handle]: { ...draft, interval_minutes: event.target.value } })} /></td>
                    <td><input className="cell-input" type="number" min={1} max={200} value={draft.max_posts_per_run} onChange={(event) => setDrafts({ ...drafts, [account.handle]: { ...draft, max_posts_per_run: event.target.value } })} /></td>
                    <td><input className="cell-input wide" value={draft.tags} onChange={(event) => setDrafts({ ...drafts, [account.handle]: { ...draft, tags: event.target.value } })} /></td>
                    <td>{account.state?.last_status || "never"}</td>
                    <td>{account.state?.next_fetch_at || "not scheduled"}</td>
                    <td className="actions">
                      <button className="icon-button" type="button" title="Save" onClick={() => save(account)} disabled={busy}><Save size={16} /></button>
                      <button className="icon-button" type="button" title="Fetch now" onClick={() => fetchNow.mutate(account.handle)} disabled={busy}><Download size={16} /></button>
                      {account.enabled ? (
                        <button className="icon-button" type="button" title="Pause" onClick={() => pause.mutate(account.handle)} disabled={busy}><Pause size={16} /></button>
                      ) : (
                        <button className="icon-button" type="button" title="Resume" onClick={() => resume.mutate(account.handle)} disabled={busy}><Play size={16} /></button>
                      )}
                      <button className="icon-button danger" type="button" title="Delete" onClick={() => window.confirm(`Delete @${account.handle}?`) && remove.mutate(account.handle)} disabled={busy}><Trash2 size={16} /></button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {fetchNow.data && <div className="notice">Fetch {fetchNow.data.status}: {fetchNow.data.posts} posts</div>}
    </>
  );
}
