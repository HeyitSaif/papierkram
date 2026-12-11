"use client";
import { AssistantRuntimeProvider } from "@assistant-ui/react";
import { AssistantChatTransport, useChatRuntime } from "@assistant-ui/react-ai-sdk";
import { ArrowLeft } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Canvas } from "@/components/canvas/canvas";
import { DropZone } from "@/components/drop-zone";
import { Thread } from "@/components/chat/thread";
import { ingestAttachmentAdapter } from "@/components/chat/ingest-adapter";
import { askChat, setRuntime } from "@/lib/chat-bridge";
import { useCanvas } from "@/lib/canvas-store";
import { startIngestEvents } from "@/lib/ingest-store";
import { Bird } from "./bird";
import { Overview } from "./overview";

let sentQ: string | null = null;

export function DashboardShell() {
  const q = useSearchParams().get("q");
  const [transport] = useState(() => new AssistantChatTransport({
    api: "/api/chat",
    body: () => {
      const v = useCanvas.getState().current();
      return v.type === "viewer" ? { open: { id: v.id } } : {};
    },
  }));
  const runtime = useChatRuntime({ transport, adapters: { attachments: ingestAttachmentAdapter } });
  useEffect(() => {
    if (/Electron/.test(navigator.userAgent)) document.documentElement.classList.add("dk-glass");
  }, []);
  useEffect(() => {
    setRuntime(runtime);
    startIngestEvents();
  }, [runtime]);

  useEffect(() => {
    const text = q?.trim();
    if (!text || sentQ === text) return;
    sentQ = text;
    const t = setTimeout(() => askChat(text), 150);
    return () => clearTimeout(t);
  }, [q, runtime]);

  const view = useCanvas((s) => s.history[s.index]);
  const showCanvas = view.type !== "home";

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <div className="dk-root">
        <div className="dk-bg" aria-hidden="true" />
        <DropZone />
        <aside className="dk-chat">
          <div className="dk-chat-head">
            <Bird size={22} />
            <span>Ask your papers</span>
          </div>
          <div className="dk-chat-body"><Thread /></div>
        </aside>
        <main className="dk-main">
          {showCanvas ? (
            <div className="dk-canvas">
              <div className="dk-canvas-bar">
                <button type="button" className="dk-back" onClick={() => useCanvas.getState().show({ type: "home" })}>
                  <ArrowLeft size={14} strokeWidth={2} /> Back to overview
                </button>
                <span className="dk-mono dk-dim">On this Mac</span>
              </div>
              <div className="dk-canvas-body"><Canvas /></div>
            </div>
          ) : (
            <Overview />
          )}
        </main>
      </div>
    </AssistantRuntimeProvider>
  );
}
