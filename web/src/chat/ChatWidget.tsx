import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { ChatAdapter, Message, Source } from "./types";
import "./ChatWidget.css";

export interface ChatWidgetProps {
  /** What answers the messages. See ./types.ts. */
  adapter: ChatAdapter;
  title?: string;
  placeholder?: string;
  /** First message shown in an empty conversation. */
  welcome?: string;
  /** Clickable example questions shown in an empty conversation. */
  suggestions?: string[];
  /** "inline" fills its container; "floating" is a launcher button in the corner. */
  variant?: "inline" | "floating";
  className?: string;
}

let nextId = 0;
const newId = () => `m${++nextId}`;

export function ChatWidget({
  adapter,
  title = "Ask the documents",
  placeholder = "Ask a question…",
  welcome = "Ask me anything about the documents in the index.",
  suggestions = [],
  variant = "inline",
  className = "",
}: ChatWidgetProps) {
  const [open, setOpen] = useState(variant === "inline");
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Cancel an in-flight request if the widget goes away.
  useEffect(() => () => abortRef.current?.abort(), []);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, pending]);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  async function send(text: string) {
    const question = text.trim();
    if (!question || pending) return;
    const userMsg: Message = { id: newId(), role: "user", text: question };
    const history = [...messages, userMsg];
    setMessages(history);
    setDraft("");
    setPending(true);
    inputRef.current?.focus(); // e.g. after clicking a suggestion
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const reply = await adapter.send(question, history, controller.signal);
      if (controller.signal.aborted) return; // cleared while waiting
      setMessages((m) => [...m, { id: newId(), role: "assistant", ...reply }]);
    } catch (err) {
      if (controller.signal.aborted) return;
      const text = err instanceof Error ? err.message : "Something went wrong.";
      setMessages((m) => [...m, { id: newId(), role: "assistant", text, error: true }]);
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
        setPending(false);
      }
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void send(draft);
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter sends; Shift+Enter adds a new line.
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void send(draft);
    }
  }

  function clear() {
    abortRef.current?.abort();
    abortRef.current = null;
    setPending(false);
    setMessages([]);
  }

  if (variant === "floating" && !open) {
    return (
      <button className={`csc-launcher ${className}`} onClick={() => setOpen(true)} aria-label={`Open ${title}`}>
        <ChatIcon />
      </button>
    );
  }

  return (
    <section className={`csc csc--${variant} ${className}`} aria-label={title}>
      <header className="csc-header">
        <h2>{title}</h2>
        <div className="csc-header-actions">
          {messages.length > 0 && (
            <button type="button" onClick={clear} className="csc-text-btn">
              Clear
            </button>
          )}
          {variant === "floating" && (
            <button type="button" onClick={() => setOpen(false)} className="csc-icon-btn" aria-label="Close chat">
              ×
            </button>
          )}
        </div>
      </header>

      <div className="csc-messages" ref={listRef} aria-live="polite">
        {messages.length === 0 && (
          <div className="csc-empty">
            <p>{welcome}</p>
            {suggestions.length > 0 && (
              <div className="csc-suggestions">
                {suggestions.map((s) => (
                  <button key={s} type="button" onClick={() => void send(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`csc-msg csc-msg--${m.role}${m.error ? " csc-msg--error" : ""}`}>
            <p>{m.text}</p>
            {m.sources && m.sources.length > 0 && <Sources sources={m.sources} />}
          </div>
        ))}
        {pending && (
          <div className="csc-msg csc-msg--assistant csc-typing" aria-label="Searching">
            <span /><span /><span />
          </div>
        )}
      </div>

      <form className="csc-input" onSubmit={onSubmit}>
        <textarea
          ref={inputRef}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder={placeholder}
          rows={1}
          aria-label="Message"
        />
        <button type="submit" disabled={pending || !draft.trim()}>
          Send
        </button>
      </form>
    </section>
  );
}

function Sources({ sources }: { sources: Source[] }) {
  return (
    <ol className="csc-sources">
      {sources.map((s, i) => (
        <li key={i}>
          <details>
            <summary>
              <span className="csc-source-title">{s.title}</span>
              {s.detail && <span className="csc-source-detail">{s.detail}</span>}
              {s.score !== undefined && <span className="csc-score">{Math.round(s.score * 100)}%</span>}
            </summary>
            {s.snippet.startsWith("/files/") || s.snippet.startsWith("http") ? (
              <p>
                <a href={s.snippet} target="_blank" rel="noreferrer">Open document</a>
              </p>
            ) : (
              <p>{s.snippet}</p>
            )}
          </details>
        </li>
      ))}
    </ol>
  );
}

function ChatIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  );
}
