// Drop-to-ingest: a file attached in the composer (paperclip or drag onto the chat) is uploaded to the brain
// right away, so it is searchable within a second; the message only carries a short note with the new id.
import type { AttachmentAdapter, CompleteAttachment, PendingAttachment } from "@assistant-ui/react";
import { api } from "@/lib/brain";
import { useIngest } from "@/lib/ingest-store";

const uploads = new Map<string, Promise<{ id: string; status: string; title: string; duplicate?: boolean }>>();

export const ingestAttachmentAdapter: AttachmentAdapter = {
  accept: "image/*,application/pdf,audio/*,video/*,text/*,.md,.txt,.eml,.m4a,.wav,.mp3",
  async add({ file }): Promise<PendingAttachment> {
    const id = `att_${Math.random().toString(36).slice(2, 10)}`;
    const p = api.ingest([file]).then((r) => {
      const res = r[0];
      useIngest.getState().upsert({ id: res.id, status: res.duplicate ? "ready" : res.status, title: res.title, kind: res.kind, duplicate: res.duplicate });
      return res;
    });
    uploads.set(id, p);
    return {
      id,
      type: file.type.startsWith("image/") ? "image" : "document",
      name: file.name,
      contentType: file.type,
      file,
      status: { type: "requires-action", reason: "composer-send" },
    };
  },
  async send(att): Promise<CompleteAttachment> {
    let note = `[The user added the file "${att.name}" to the brain.]`;
    try {
      const res = await uploads.get(att.id);
      if (res) note = `[The user added the file "${att.name}" to the brain as ${res.id}${res.duplicate ? " (already known)" : "; it is being read now"}.]`;
    } catch {
      note = `[Upload of "${att.name}" failed.]`;
    }
    return { ...att, status: { type: "complete" }, content: [{ type: "text", text: note }] };
  },
  async remove(att) {
    uploads.delete(att.id);
  },
};
