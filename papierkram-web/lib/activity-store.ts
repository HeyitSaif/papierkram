// What the assistant is doing right now, step by step, for the progress card on the canvas and the working line in
// the chat: "Understanding your question" -> "Searching your files for …" -> "Reading …" -> "Writing the answer".
// Steps come from the tool-call chips (they know each call's status and result) and from the streaming text.
import { create } from "zustand";

export type StepState = "active" | "done" | "error";
export type Step = { key: string; label: string; detail?: string; state: StepState };

type Activity = {
  running: boolean;
  startedAt: number;
  endedAt: number;
  question: string;
  steps: Step[];
  setQuestion: (q: string) => void;
  begin: () => void;
  step: (key: string, label: string, state: StepState, detail?: string) => void;
  writing: () => void;
  end: () => void;
};

const finish = (steps: Step[], except?: string) =>
  steps.map((s) => (s.state === "active" && s.key !== except ? { ...s, state: "done" as const } : s));

export const useActivity = create<Activity>((set, get) => ({
  running: false,
  startedAt: 0,
  endedAt: 0,
  question: "",
  steps: [],
  setQuestion: (question) => set({ question: question.trim().slice(0, 160) }),
  begin: () =>
    set({ running: true, startedAt: Date.now(), endedAt: 0,
      steps: [{ key: "understand", label: "Understanding your question", state: "active" }] }),
  step: (key, label, state, detail) => {
    if (!get().running) return;
    set((s) => {
      const exists = s.steps.some((x) => x.key === key);
      const steps = finish(s.steps, key).filter((x) => x.key !== "write" || key === "write");
      const next = exists ? steps.map((x) => (x.key === key ? { key, label, detail, state } : x)) : [...steps, { key, label, detail, state }];
      return { steps: next };
    });
  },
  writing: () => {
    const s = get();
    if (!s.running || s.steps.some((x) => x.key === "write")) return;
    set({ steps: [...finish(s.steps), { key: "write", label: "Writing the answer", state: "active" }] });
  },
  end: () => set((s) => ({ running: false, endedAt: Date.now(), steps: finish(s.steps) })),
}));
