import { FormEvent, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { api } from "../api/client";
import type { Settings as SettingsType } from "../api/types";
import { PageHeader } from "../components/PageHeader";
import { ErrorState, LoadingState } from "../components/States";

function cloneSettings(value: SettingsType): SettingsType {
  return { ...value };
}

export default function Settings() {
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const [form, setForm] = useState<SettingsType | null>(null);
  const save = useMutation({
    mutationFn: api.updateSettings,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["settings"] });
      await queryClient.invalidateQueries({ queryKey: ["status"] });
    }
  });

  useEffect(() => {
    if (query.data) setForm(cloneSettings(query.data));
  }, [query.data]);

  if (query.isError) return <ErrorState message="Could not load settings" onRetry={() => query.refetch()} />;
  if (query.isLoading || !form) return <LoadingState label="Loading settings" />;

  function patch(update: Partial<SettingsType>) {
    setForm((current) => current ? { ...current, ...update } : current);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!form) return;
    save.mutate({
      ...form,
      global_enabled: form.risk_acknowledged && form.global_enabled
    });
  }

  return (
    <>
      <PageHeader title="Settings" description="Global scheduler, browser, and analysis configuration." />
      <form className="panel settings-form" onSubmit={submit}>
        <div className="switch-row">
          <label><input type="checkbox" checked={form.risk_acknowledged} onChange={(event) => patch({ risk_acknowledged: event.target.checked, global_enabled: event.target.checked ? form.global_enabled : false })} /> Risk acknowledged</label>
          <label><input type="checkbox" checked={form.global_enabled} disabled={!form.risk_acknowledged} onChange={(event) => patch({ global_enabled: event.target.checked })} /> Global enabled</label>
          <label><input type="checkbox" checked={form.daily_brief_enabled} onChange={(event) => patch({ daily_brief_enabled: event.target.checked })} /> Daily brief</label>
        </div>
        {!form.risk_acknowledged && <div className="notice warning">Risk acknowledgement is required before enabling scheduled fetches.</div>}
        <div className="form-grid">
          <NumberField label="Default interval" value={form.default_interval_minutes} min={5} max={10080} onChange={(value) => patch({ default_interval_minutes: value })} />
          <NumberField label="Jitter percent" value={form.jitter_percent} min={0} max={100} onChange={(value) => patch({ jitter_percent: value })} />
          <NumberField label="Failure cooldown" value={form.failure_cooldown_minutes} min={1} max={10080} onChange={(value) => patch({ failure_cooldown_minutes: value })} />
          <NumberField label="Browser timeout" value={form.browser_timeout_seconds} min={10} max={300} onChange={(value) => patch({ browser_timeout_seconds: value })} />
          <NumberField label="Analysis since hours" value={form.analysis_since_hours} min={1} max={720} onChange={(value) => patch({ analysis_since_hours: value })} />
          <NumberField label="Analysis max posts" value={form.analysis_max_posts} min={1} max={1000} onChange={(value) => patch({ analysis_max_posts: value })} />
          <TextField label="Daily brief time" value={form.daily_brief_time} onChange={(value) => patch({ daily_brief_time: value })} />
          <TextField label="Quiet hours" value={form.quiet_hours} onChange={(value) => patch({ quiet_hours: value })} placeholder="23:00-07:00" />
          <TextField label="Browser profile dir" value={form.browser_profile_dir} onChange={(value) => patch({ browser_profile_dir: value })} />
          <TextField label="LLM provider" value={form.llm_provider} onChange={(value) => patch({ llm_provider: value })} />
          <TextField label="LLM model" value={form.llm_model} onChange={(value) => patch({ llm_model: value })} />
        </div>
        {save.error && <div className="inline-error">Could not save settings.</div>}
        {save.isSuccess && <div className="notice">Settings saved.</div>}
        <button className="button button-primary" type="submit" disabled={save.isPending}>
          <Save size={16} /> Save settings
        </button>
      </form>
    </>
  );
}

function NumberField({
  label,
  value,
  min,
  max,
  onChange
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (value: number) => void;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input type="number" min={min} max={max} value={value} onChange={(event) => onChange(Number(event.target.value))} />
    </label>
  );
}

function TextField({
  label,
  value,
  onChange,
  placeholder
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}
