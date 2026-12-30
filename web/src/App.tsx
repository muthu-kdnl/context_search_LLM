import { useMemo } from "react";
import { ChatWidget, contextSearchAdapter, mockAdapter } from "./chat";

// VITE_CTX_API_URL is fixed at build time; the default "/api" is proxied to
// the backend by Vite in dev and by nginx in Docker. URL options:
// ?mock      try the UI with no backend running
// ?floating  show the corner launcher instead of the full-page chat
// `||`, not `??`: the Docker build passes an empty string when unset.
const apiUrl = import.meta.env.VITE_CTX_API_URL || "/api";
const params = new URLSearchParams(window.location.search);
const useMock = params.has("mock");
const floating = params.has("floating");

export default function App() {
  const adapter = useMemo(
    () => (useMock ? mockAdapter() : contextSearchAdapter({ baseUrl: apiUrl, k: 5 })),
    [],
  );
  return (
    <main className="app">
      <ChatWidget
        adapter={adapter}
        title="Context Search"
        variant={floating ? "floating" : "inline"}
        suggestions={[
          "When does the client pay for Project Atlas?",
          "How much parental leave do we get?",
          "Why did checkout go down?",
        ]}
      />
    </main>
  );
}
