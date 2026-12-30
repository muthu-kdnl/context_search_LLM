import type { ChatAdapter } from "../types";

/** Echoes the question back after a short delay. For building UI without a backend. */
export function mockAdapter(delayMs = 600): ChatAdapter {
  return {
    send(text, _history, signal) {
      return new Promise((resolve, reject) => {
        const timer = setTimeout(
          () =>
            resolve({
              text: `You asked: "${text}"`,
              sources: [{ title: "mock/example.md", snippet: "A sample passage from the mock adapter.", score: 0.9 }],
            }),
          delayMs,
        );
        signal.addEventListener("abort", () => {
          clearTimeout(timer);
          reject(new DOMException("Aborted", "AbortError"));
        });
      });
    },
  };
}
