import { FormEvent, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Search } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import { PageHeader } from "../components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export default function Posts() {
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState(params.get("q") || "");
  const [handle, setHandle] = useState(params.get("handle") || "");
  const posts = useQuery({
    queryKey: ["posts", params.get("q") || "", params.get("handle") || ""],
    queryFn: () => api.posts({ q: params.get("q") || undefined, handle: params.get("handle") || undefined })
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    const next = new URLSearchParams();
    if (q.trim()) next.set("q", q.trim());
    if (handle.trim()) next.set("handle", handle.trim().replace(/^@/, "").toLowerCase());
    setParams(next);
  }

  const exportUrl = `/posts/export.csv?${params.toString()}`;

  return (
    <>
      <PageHeader
        title="Posts"
        description="Recently observed posts stored in the local SQLite database."
        actions={<a className="button" href={exportUrl}><Download size={16} /> CSV</a>}
      />
      <form className="panel filter-bar" onSubmit={submit}>
        <label className="field">
          <span>Keyword</span>
          <input value={q} onChange={(event) => setQ(event.target.value)} />
        </label>
        <label className="field">
          <span>Handle</span>
          <input value={handle} onChange={(event) => setHandle(event.target.value)} placeholder="alice" />
        </label>
        <button className="button button-primary form-action" type="submit"><Search size={16} /> Search</button>
      </form>
      {posts.isLoading ? <LoadingState label="Loading posts" /> : posts.isError ? (
        <ErrorState message="Could not load posts" onRetry={() => posts.refetch()} />
      ) : posts.data!.length === 0 ? <EmptyState label="No posts match the current filters" /> : (
        <div className="post-list">
          {posts.data!.map((post) => (
            <article className="post-item" key={post.id}>
              <div className="post-meta">
                <strong>@{post.author_handle}</strong>
                <span>{post.posted_at || post.first_seen_at}</span>
              </div>
              <p>{post.text}</p>
              {post.url && <a href={post.url} target="_blank" rel="noreferrer">{post.url}</a>}
            </article>
          ))}
        </div>
      )}
    </>
  );
}
