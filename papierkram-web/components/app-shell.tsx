"use client";
import { AssistantRuntimeProvider } from "@assistant-ui/react";
import { AssistantChatTransport, useChatRuntime } from "@assistant-ui/react-ai-sdk";
import { useEffect, useState } from "react";
import { Group, Panel, Separator } from "react-resizable-panels";
import { Canvas } from "@/components/canvas/canvas";
import { Thread } from "@/components/chat/thread";
import { ingestAttachmentAdapter } from "@/components/chat/ingest-adapter";
import { DropZone } from "@/components/drop-zone";
import { TopBar } from "@/components/top-bar";
import { setRuntime } from "@/lib/chat-bridge";
import { useCanvas } from "@/lib/canvas-store";
import { startIngestEvents } from "@/lib/ingest-store";

export function AppShell() {
  const [transport] = useState(() => new AssistantChatTransport({
    api: "/api/chat",
    // the file open on the right, so "this letter" / "dieser Brief" refers to it
    body: () => {
      const v = useCanvas.getState().current();
      return v.type === "viewer" ? { open: { id: v.id } } : {};
    },
  }));
  const runtime = useChatRuntime({ transport, adapters: { attachments: ingestAttachmentAdapter } });
  useEffect(() => {
    setRuntime(runtime);
    startIngestEvents();
  }, [runtime]);

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <div className="flex h-dvh flex-col">
        <DropZone />
        <TopBar />
        <Group orientation="horizontal" className="min-h-0 flex-1">
          <Panel defaultSize="40%" minSize={380} className="min-w-0">
            <Thread />
          </Panel>
          <Separator className="w-px bg-border transition-colors hover:bg-fg-subtle data-[separator=active]:bg-fg" />
          <Panel defaultSize="60%" minSize="30%" className="pk-karo min-w-0">
            <Canvas />
          </Panel>
        </Group>
      </div>
    </AssistantRuntimeProvider>
  );
}
