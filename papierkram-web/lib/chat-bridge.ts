// Lets canvas widgets (question chips, suggestions) talk to the chat, and paints the canvas speculatively:
// on submit we call /search directly so the right pane fills in < 150 ms; the model's tool call then confirms
// or replaces it (Fable review §3).
import type { AssistantRuntime } from "@assistant-ui/react";
import { api } from "./brain";
import { useCanvas, viewFromSearch } from "./canvas-store";
import { useActivity } from "./activity-store";

let runtimeRef: AssistantRuntime | null = null;
let lastSpeculative = { text: "", at: 0 };

export function setRuntime(rt: AssistantRuntime) {
  runtimeRef = rt;
}

const NOT_A_SEARCH = /^(hi|hallo|hello|danke|thanks|thank you|ok|okay|ja|yes|nein|no)\b[.!?]*$/i;
const NO_SPECULATIVE = /\b(due|deadline|frist|fällig|compare|vergleich|overview|übersicht|dashboard|this month|diesen monat|this file|this letter|diese datei|dieser brief|explain|erklär\w*|mean|bedeutet|what should i|was muss ich|want from me|going on|summar\w*|zusammenfass\w*|related)\b/i;

export function speculativeSearch(text: string) {
  const q = text.trim();
  if (!q || q.length < 3 || NOT_A_SEARCH.test(q) || NO_SPECULATIVE.test(q)) return;
  const now = Date.now();
  if (lastSpeculative.text === q && now - lastSpeculative.at < 1500) return;
  lastSpeculative = { text: q, at: now };
  api.search(q).then(
    (res) => {
      if (res.mode !== "none") useCanvas.getState().show(viewFromSearch(res, "speculative"));
    },
    () => undefined,
  );
}

export function askChat(text: string, opts: { speculative?: boolean } = {}) {
  useActivity.getState().setQuestion(text);
  if (opts.speculative !== false) speculativeSearch(text);
  runtimeRef?.thread.append({ role: "user", content: [{ type: "text", text }] });
}
