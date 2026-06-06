"use client";

import React, { useMemo, useRef, useState } from "react";

type Role = "user" | "assistant";

type ChatMessage = {
  id: string;
  role: Role;
  content: string;
  response?: ChatResponse;
};

type Citation = {
  source_id?: string;
  kind?: string;
  title: string;
  uri?: string;
  url?: string;
  snippet?: string;

  // optional debug/UX fields returned by backend
  chunk_index?: number;
  start_char?: number;
  end_char?: number;
};


type ToolResult = {
  name: string;
  input?: unknown;
  output?: unknown;
  status?: "ok" | "error" | string;
  error?: string | null;
};

type ChatMeta = {
  request_id: string;
  created_at?: string;
  retrieved_chunks?: number;
  model?: string | null;
};

type ChatResponse = {
  answer: string;
  citations?: Citation[];
  tools?: ToolResult[];
  tool_results?: ToolResult[];
  meta?: ChatMeta;
};


function citationHref(c: Citation): string | undefined {
  const raw = (c.uri ?? c.url)?.trim();
  if (!raw) return undefined;

  const m = raw.match(/^policies\/(.+?)\.md$/);
  if (m) return `/policies/${m[1]}`;

  return raw;
}


function stripCitationMarkers(text: string): string {
  // removes [policy:xxxx], [guide:xxxx], etc.
  return text.replace(/\[[a-z]+:[a-z0-9]+\]/gi, "").trim();
}

function normalizeTools(resp: ChatResponse): ToolResult[] {
  return resp.tools ?? resp.tool_results ?? [];
}

function ToolPanel({ resp }: { resp: ChatResponse }) {
  const tools = normalizeTools(resp);
  const meta = resp.meta;

  if ((!meta || Object.keys(meta).length === 0) && tools.length === 0) return null;

  return (
    <details className="mt-3 rounded-lg border border-neutral-200 bg-neutral-50 p-3">
      <summary className="cursor-pointer select-none text-sm text-neutral-700">
        Debug (request id / tools)
      </summary>

      {meta && (
        <div className="mt-2 text-xs text-neutral-700">
          <div><span className="font-medium">request_id:</span> {meta.request_id}</div>
          {meta.model !== undefined && <div><span className="font-medium">model:</span> {meta.model ?? "null"}</div>}
          {meta.retrieved_chunks !== undefined && (
            <div><span className="font-medium">retrieved_chunks:</span> {meta.retrieved_chunks}</div>
          )}
          {meta.created_at && <div><span className="font-medium">created_at:</span> {meta.created_at}</div>}
        </div>
      )}

      {tools.length > 0 && (
        <div className="mt-3 space-y-2">
          {tools.map((t, idx) => (
            <div key={`${t.name}-${idx}`} className="rounded-md border border-neutral-200 bg-white p-2">
              <div className="flex items-center justify-between text-xs">
                <div className="font-medium text-neutral-800">{t.name}</div>
                <div className="text-neutral-600">{t.status}</div>
              </div>
              {t.error && <div className="mt-1 text-xs text-red-600">{t.error}</div>}
              <pre className="mt-2 overflow-auto rounded bg-neutral-50 p-2 text-xs">
                {JSON.stringify(t.output ?? null, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </details>
  );
}

function uid() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

export default function AssistantChat({ tourId }: { tourId: string | null }) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: uid(),
      role: "assistant",
      content:
        "Hi! Ask me about tours, policies, or pricing. I’ll cite sources when available.",
    },
  ]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [lastMeta, setLastMeta] = useState<{
    citations?: Citation[];
    tool_results?: ToolResult[];
    meta?: ChatMeta;
  }>({});
  const sessionId = useMemo(() => uid(), []);
  const abortRef = useRef<AbortController | null>(null);

  async function send() {
    const text = input.trim();
    if (!text || isSending) return;

    setInput("");
    setLastMeta({});
    setIsSending(true);

    const userMsg: ChatMessage = { id: uid(), role: "user", content: text };

    // Build history INCLUDING the message we just typed (state updates are async)
    const historyForRequest = [...messages, userMsg].slice(-10).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    // Optimistically render user message
    setMessages((prev) => [...prev, userMsg]);

    abortRef.current?.abort();
    abortRef.current = new AbortController();

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "content-type": "application/json" },
        signal: abortRef.current.signal,
        body: JSON.stringify({
          question: text,
          session_id: sessionId,
          tour_id: tourId,
          history: historyForRequest,
        }),
      });

      if (!res.ok) {
        const msg = await res.text().catch(() => "");
        throw new Error(`Chat failed: ${res.status} ${msg}`.trim());
      }

      const data = (await res.json()) as ChatResponse;

      const assistantMsg: ChatMessage = {
        id: uid(),
        role: "assistant",
        content: data.answer ?? "(No answer returned)",
        response: data,
      };

      setMessages((prev) => [...prev, assistantMsg]);

      const toolResults = data.tool_results ?? data.tools ?? [];

      setLastMeta({
        citations: data.citations ?? [],
        tool_results: toolResults,
        meta: data.meta,
      });
    } catch (err) {
      const assistantMsg: ChatMessage = {
        id: uid(),
        role: "assistant",
        content:
          err instanceof Error
            ? `Error: ${err.message}`
            : "Error: unknown failure",
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } finally {
      setIsSending(false);
    }
  }

  return (
    <section style={{ display: "grid", gap: 12 }}>
      <div
        style={{
          border: "1px solid rgba(0,0,0,0.12)",
          borderRadius: 12,
          padding: 12,
          minHeight: 360,
          overflow: "auto",
        }}
      >
        {messages.map((m) => (
          <div
            key={m.id}
            style={{
              display: "flex",
              justifyContent: m.role === "user" ? "flex-end" : "flex-start",
              marginBottom: 10,
            }}
          >
            {/* wrapper keeps ToolPanel under the bubble */}
            <div style={{ maxWidth: "78%" }}>
              <div
                style={{
                  padding: "10px 12px",
                  borderRadius: 12,
                  border: "1px solid rgba(0,0,0,0.10)",
                  background: m.role === "user" ? "rgba(0,0,0,0.04)" : "white",
                  whiteSpace: "pre-wrap",
                }}
              >
                {stripCitationMarkers(m.content)}
              </div>

              {m.role === "assistant" && m.response ? <ToolPanel resp={m.response} /> : null}
            </div>
          </div>
        ))}


      </div>

      {(lastMeta.citations?.length ?? 0) > 0 && (
        <div
          style={{
            border: "1px solid rgba(0,0,0,0.12)",
            borderRadius: 12,
            padding: 12,
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: 8 }}>Sources</div>
          <ul style={{ margin: 0, paddingLeft: 18 }}>

            {lastMeta.citations!.map((c, i) => {
              const href = citationHref(c);

              return (
                <li key={`${c.title}-${i}`}>
                  {href ? (
                    <a
                      href={href}
                      target="_blank"
                      rel="noopener noreferrer"
                      style={{ textDecoration: "underline" }}
                    >
                      {c.title}
                    </a>
                  ) : (
                    <span>{c.title}</span>
                  )}

                  {c.snippet ? (
                    <div style={{ opacity: 0.8, marginTop: 4 }}>{c.snippet}</div>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </div>
      )}

      <div style={{ display: "flex", gap: 8 }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void send();
            }
          }}
          placeholder="Ask something…"
          style={{
            flex: 1,
            padding: "12px 12px",
            borderRadius: 12,
            border: "1px solid rgba(0,0,0,0.12)",
          }}
          disabled={isSending}
        />
        <button
          onClick={() => void send()}
          disabled={isSending || !input.trim()}
          style={{
            padding: "12px 14px",
            borderRadius: 12,
            border: "1px solid rgba(0,0,0,0.12)",
            cursor: isSending ? "not-allowed" : "pointer",
          }}
        >
          {isSending ? "Sending…" : "Send"}
        </button>
      </div>
    </section>
  );
}

