import type { ChatAdapter, Reply } from "../types";

export interface RagChatOptions {
  /** Base URL of the Context Search API. Default "/api" (proxied in dev and in Docker). */
  baseUrl?: string;
  /** Number of passages to retrieve, 1 to 50. Default 5. */
  k?: number;
}

interface ChatSource {
  title: string;
  url: string;
  score: number;
}

interface ChatResponse {
  answer: string;
  sources: ChatSource[];
}

export function ragChatAdapter(options: RagChatOptions = {}): ChatAdapter {
  const baseUrl = (options.baseUrl || "/api").replace(/\/$/, "");
  const k = options.k ?? 5;

  return {
    async send(text, history, signal): Promise<Reply> {
      let priorHistory = history;
      const last = history[history.length - 1];
      if (last?.role === "user" && last.text === text) {
        priorHistory = history.slice(0, -1);
      }
      const priorMessages = priorHistory
        .filter((message) => !message.error)
        .map((message) => ({ role: message.role, content: message.text }));

      const res = await fetch(`${baseUrl}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, k, history: priorMessages }),
        signal,
      });
      if (!res.ok) {
        throw new Error(`Chat failed (HTTP ${res.status})`);
      }
      if (!res.headers.get("content-type")?.includes("application/json")) {
        throw new Error(`Expected JSON from ${baseUrl}/chat; check the API URL.`);
      }
      const body: ChatResponse = await res.json();
      return {
        text: body.answer,
        sources: body.sources.map((source) => ({
          title: source.title,
          snippet: source.url,
          score: source.score,
        })),
      };
    },
  };
}
