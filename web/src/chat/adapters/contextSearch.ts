import type { ChatAdapter, Reply } from "../types";

export interface ContextSearchOptions {
  /** Base URL of the Context Search API. Default "/api" (proxied in dev and in Docker). */
  baseUrl?: string;
  /** Number of passages to return, 1 to 50. Default 5. */
  k?: number;
  /** Hide hits scoring below this. Default 0 (show all). */
  minScore?: number;
}

interface SearchHit {
  score: number;
  path: string;
  chunk: number;
  text: string;
}

/**
 * Answers with the passages GET /search returns. It does not generate prose:
 * the reply text is a one-line summary and the passages are the sources.
 */
export function contextSearchAdapter(options: ContextSearchOptions = {}): ChatAdapter {
  const baseUrl = (options.baseUrl || "/api").replace(/\/$/, "");
  const k = options.k ?? 5;
  const minScore = options.minScore ?? 0;

  return {
    async send(text, _history, signal): Promise<Reply> {
      const url = `${baseUrl}/search?q=${encodeURIComponent(text)}&k=${k}`;
      const res = await fetch(url, { signal });
      if (!res.ok) {
        throw new Error(`Search failed (HTTP ${res.status})`);
      }
      if (!res.headers.get("content-type")?.includes("application/json")) {
        // Usually a wrong baseUrl: the request reached a web page, not the API.
        throw new Error(`Expected JSON from ${baseUrl}/search; check the API URL.`);
      }
      const body: { results: SearchHit[] } = await res.json();
      const hits = body.results.filter((h) => h.score >= minScore);
      if (hits.length === 0) {
        return { text: "I couldn't find anything relevant in the documents." };
      }
      const files = new Set(hits.map((h) => h.path)).size;
      return {
        // Closest matches, best first; the score says how close each one is.
        text: `Top ${hits.length} matching passage${hits.length === 1 ? "" : "s"} from ${files} document${files === 1 ? "" : "s"}, best first:`,
        sources: hits.map((h) => ({
          title: h.path,
          detail: `chunk ${h.chunk}`,
          snippet: h.text,
          score: h.score,
        })),
      };
    },
  };
}
