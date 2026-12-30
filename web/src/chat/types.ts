/**
 * The contract between the chat UI and whatever answers it.
 *
 * The widget knows nothing about Context Search: it hands the user's text
 * (and the conversation so far) to an adapter and renders what comes back.
 * To plug in a different backend (an LLM, a RAG service, a mock), write
 * another object that implements ChatAdapter.
 */

export interface Source {
  /** Where the passage came from, e.g. a file path or URL. */
  title: string;
  /** The matching passage. */
  snippet: string;
  /** Relevance, 0 to 1, if the backend provides one. */
  score?: number;
  /** Extra label shown next to the title, e.g. "chunk 2". */
  detail?: string;
}

export interface Reply {
  text: string;
  sources?: Source[];
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  sources?: Source[];
  error?: boolean;
}

export interface ChatAdapter {
  /** Answer one user message. Throw to show an error bubble. */
  send(text: string, history: Message[], signal: AbortSignal): Promise<Reply>;
}
