"use client";

import React, { useMemo, useRef, useState } from "react";

type Role = "user" | "assistant";

type ChatMessage = {
  id: string;
  role: Role;
  content: string;
};

type Citation = {
  title: string;
  url?: string;
  snippet?: string;
};

type ToolResult = {
  name: string;
  input?: unknown;
  output?: unknown;
  status?: "ok" | "error";
  error?: string | null;
};

type ChatResponse = {
  answer: string;
  citations?: Citation[];
  // backend currently returns "tools", but keep "tool_results" support too
  tools?: ToolResult[];
  tool_results?: ToolResult[];
};

function uid() {
  return Math.random().toString(36).slice(2);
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
      };

      setMessages((prev) => [...prev, assistantMsg]);

      const toolResults = data.tool_results ?? data.tools ?? [];

      setLastMeta({
        citations: data.citations ?? [],
        tool_results: toolResults,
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
            <div
              style={{
                maxWidth: "78%",
                padding: "10px 12px",
                borderRadius: 12,
                border: "1px solid rgba(0,0,0,0.10)",
                background: m.role === "user" ? "rgba(0,0,0,0.04)" : "white",
                whiteSpace: "pre-wrap",
              }}
            >
              {m.content}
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
            {lastMeta.citations!.map((c, i) => (
              <li key={`${c.title}-${i}`}>
                {c.url ? (
                  <a href={c.url} style={{ textDecoration: "underline" }}>
                    {c.title}
                  </a>
                ) : (
                  <span>{c.title}</span>
                )}
                {c.snippet ? (
                  <div style={{ opacity: 0.8, marginTop: 4 }}>{c.snippet}</div>
                ) : null}
              </li>
            ))}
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
