import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, FileDown, Sparkles } from "lucide-react";
import { api } from "../api/client";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export default function Reports() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.reports });
  const generate = useMutation({
    mutationFn: api.generateDailyBrief,
    onSuccess: async (report) => {
      await queryClient.invalidateQueries({ queryKey: ["reports"] });
      setSelectedId(report.id);
    }
  });

  const selected = useMemo(() => {
    if (!reports.data?.length) return null;
    return reports.data.find((report) => report.id === selectedId) || reports.data[0];
  }, [reports.data, selectedId]);

  function download() {
    if (!selected) return;
    const blob = new Blob([selected.markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${selected.title.replace(/\s+/g, "_")}.md`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <PageHeader
        title="Reports"
        description="Markdown briefs generated from locally stored posts."
        actions={
          <>
            <button className="button" type="button" onClick={() => selected && navigator.clipboard.writeText(selected.markdown)} disabled={!selected}>
              <Copy size={16} /> Copy
            </button>
            <button className="button" type="button" onClick={download} disabled={!selected}>
              <FileDown size={16} /> Download
            </button>
            <button className="button button-primary" type="button" onClick={() => generate.mutate()} disabled={generate.isPending}>
              <Sparkles size={16} /> Generate
            </button>
          </>
        }
      />
      {generate.error && <div className="inline-error">Could not generate daily brief.</div>}
      {reports.isLoading ? <LoadingState label="Loading reports" /> : reports.isError ? (
        <ErrorState message="Could not load reports" onRetry={() => reports.refetch()} />
      ) : reports.data!.length === 0 ? <EmptyState label="No reports yet" /> : (
        <section className="reports-layout">
          <aside className="report-list">
            {reports.data!.map((report) => (
              <button
                type="button"
                className={`report-list-item${selected?.id === report.id ? " active" : ""}`}
                key={report.id}
                onClick={() => setSelectedId(report.id)}
              >
                <strong>{report.title}</strong>
                <span>{report.created_at}</span>
              </button>
            ))}
          </aside>
          <article className="markdown-panel">
            <pre>{selected?.markdown}</pre>
          </article>
        </section>
      )}
    </>
  );
}
