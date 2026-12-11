"use client";
// The chat, written by hand from assistant-ui primitives (no CLI scaffold): messages, tool chips, composer with
// attach + drop-to-ingest over the whole left pane.
import {
  AttachmentPrimitive,
  ComposerPrimitive,
  MessagePrimitive,
  ThreadPrimitive,
  type TextMessagePartComponent,
} from "@assistant-ui/react";
import { ArrowUp, FileUp, Paperclip, Square, X } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { useEffect, type FormEvent, type KeyboardEvent } from "react";
import { useActivity } from "@/lib/activity-store";
import { RunTrackerMount, WorkingLine } from "@/components/progress";
import { askChat, speculativeSearch } from "@/lib/chat-bridge";
import { toolComponents } from "./tool-ui";
import { IngestToasts } from "./ingest-toasts";

const MarkdownText: TextMessagePartComponent = ({ text }) => {
  const hasText = text.trim().length > 0;
  useEffect(() => { if (hasText) useActivity.getState().writing(); }, [hasText]);
  return (
    <div className="pk-md text-[14.5px] leading-relaxed">
      <ReactMarkdown>{text}</ReactMarkdown>
    </div>
  );
};

function UserMessage() {
  return (
    <MessagePrimitive.Root className="pk-fade flex justify-end py-1.5">
      <div className="max-w-[85%] rounded-card bg-fg px-3.5 py-2 text-[14.5px] text-surface">
        <MessagePrimitive.Attachments>
          {({ attachment }) => (
            <div className="mb-1 flex items-center gap-1 text-xs opacity-80">
              <FileUp className="size-3.5" /> {attachment.name}
            </div>
          )}
        </MessagePrimitive.Attachments>
        <MessagePrimitive.Parts components={{ Text: ({ text }) => <span className="whitespace-pre-wrap">{text}</span> }} />
      </div>
    </MessagePrimitive.Root>
  );
}

function AssistantMessage() {
  return (
    <MessagePrimitive.Root className="pk-fade py-1.5">
      <div className="max-w-[95%] text-fg">
        <MessagePrimitive.Parts components={{ Text: MarkdownText, tools: toolComponents }} />
      </div>
    </MessagePrimitive.Root>
  );
}

const SUGGESTIONS = [
  "What does the Krankenkasse want from me?",
  "What do I have to do before Christmas?",
  "Am I ready for my Blue Card appointment?",
  "What's going on with my flat?",
  "Why is my net pay lower than my salary?",
];

function Welcome() {
  return (
    <div className="pk-welcome flex h-full flex-col justify-end gap-3 pb-6">
      <div>
        <img src="/brand/bird.svg" alt="" width={56} height={41} className="pk-welcome-mark" />
        <h1 className="text-lg font-semibold">Your files, understood, never uploaded.</h1>
        <p className="mt-1 text-sm text-fg-muted">
          Drop letters, PDFs, menus, voice memos or notes here. Ask to find a file, or ask what it means and what to do; the right side shows the file.
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button key={s} type="button" onClick={() => askChat(s)}
            className="pk-suggest rounded-chip border border-border bg-surface px-3 py-1.5 text-xs text-fg-muted hover:border-fg-subtle hover:text-fg">
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}

function Composer() {
  // Speculative search: paint the canvas from /search before the model answers.
  const onSubmit = (e: FormEvent<HTMLFormElement>) => {
    const ta = e.currentTarget.querySelector("textarea");
    if (ta?.value) { useActivity.getState().setQuestion(ta.value); speculativeSearch(ta.value); }
  };
  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && e.currentTarget.value) {
      useActivity.getState().setQuestion(e.currentTarget.value);
      speculativeSearch(e.currentTarget.value);
    }
  };
  return (
    <ComposerPrimitive.Root onSubmit={onSubmit} className="rounded-card border border-border bg-surface p-2 shadow-card focus-within:border-fg-subtle">
      <ComposerPrimitive.Attachments>
        {({ attachment }) => (
          <AttachmentPrimitive.Root className="mb-1.5 mr-1.5 inline-flex items-center gap-1.5 rounded-chip bg-surface-2 px-2.5 py-1 text-xs text-fg-muted">
            <FileUp className="size-3.5" />
            <AttachmentPrimitive.Name />
            <span className="text-fg-subtle">· {attachment.status.type === "complete" ? "added" : "uploading to brain"}</span>
            <AttachmentPrimitive.Remove className="text-fg-subtle hover:text-fg"><X className="size-3" /></AttachmentPrimitive.Remove>
          </AttachmentPrimitive.Root>
        )}
      </ComposerPrimitive.Attachments>
      <div className="flex items-end gap-1.5">
        <ComposerPrimitive.AddAttachment className="inline-flex size-8 shrink-0 items-center justify-center rounded-control text-fg-muted hover:bg-surface-2 hover:text-fg" title="Add files to the brain">
          <Paperclip className="size-4" />
        </ComposerPrimitive.AddAttachment>
        <ComposerPrimitive.Input
          autoFocus
          rows={1}
          onKeyDown={onKeyDown}
          placeholder="Ask about your papers, e.g. what’s due this week?"
          className="max-h-40 min-h-8 flex-1 resize-none bg-transparent px-1 py-1.5 text-[14.5px] outline-none placeholder:text-fg-subtle"
        />
        <ThreadPrimitive.If running={false}>
          <ComposerPrimitive.Send className="inline-flex size-8 shrink-0 items-center justify-center rounded-control bg-fg text-surface disabled:opacity-30" title="Send">
            <ArrowUp className="size-4" />
          </ComposerPrimitive.Send>
        </ThreadPrimitive.If>
        <ThreadPrimitive.If running>
          <ComposerPrimitive.Cancel className="inline-flex size-8 shrink-0 items-center justify-center rounded-control bg-fg text-surface" title="Stop">
            <Square className="size-3.5" />
          </ComposerPrimitive.Cancel>
        </ThreadPrimitive.If>
      </div>
    </ComposerPrimitive.Root>
  );
}

export function Thread() {
  return (
    <ThreadPrimitive.Root className="h-full">
      <ComposerPrimitive.AttachmentDropzone data-chat-drop="" className="group relative flex h-full flex-col bg-bg data-[dragging=true]:bg-accent-soft/40">
        <div className="pointer-events-none absolute inset-3 z-10 hidden items-center justify-center rounded-card border-2 border-dashed border-accent/60 text-sm font-medium text-accent group-data-[dragging=true]:flex">
          Drop to add to your brain
        </div>
        <ThreadPrimitive.Viewport className="flex-1 overflow-y-auto px-5 pt-4">
          <ThreadPrimitive.Empty>
            <Welcome />
          </ThreadPrimitive.Empty>
          <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage }} />
          <WorkingLine />
          <RunTrackerMount />
          <div className="h-4" />
        </ThreadPrimitive.Viewport>
        <div className="px-4 pb-4">
          <IngestToasts />
          <Composer />
          <p className="mt-1.5 text-center text-[11px] text-fg-subtle">Runs on this laptop. Nothing is uploaded anywhere.</p>
        </div>
      </ComposerPrimitive.AttachmentDropzone>
    </ThreadPrimitive.Root>
  );
}
