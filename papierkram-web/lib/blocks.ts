// The whitelisted block catalogue from Papierkram/plan/DESIGN.md "Generative canvas", validated with zod.
// The model passes ids only; the canvas fetches titles, thumbs and verticals itself, so no number is invented.
import { z } from "zod";

const id = z.string().regex(/^f_[a-z0-9]{3,12}$/, "item id like f_ab12c");
const ids = z.array(id).min(1).max(24);

export const VERTICAL_KEYS = [
  "title", "summary", "category", "doc_type", "doc_date", "sender", "people", "orgs", "places", "deadlines", "money",
  "reference_ids", "actions", "decisions", "items", "keywords", "language", "urgency", "sensitivity", "questions",
] as const;

export const BlockSchema = z.discriminatedUnion("type", [
  z.object({ type: z.literal("file_grid"), ids, columns: z.union([z.literal(2), z.literal(3), z.literal(4)]).optional() }),
  z.object({ type: z.literal("file_list"), ids }),
  z.object({ type: z.literal("viewer"), id, start_s: z.number().min(0).optional(), page: z.number().int().min(1).optional() }),
  z.object({
    type: z.literal("timeline"),
    events: z.array(z.object({
      date: z.string(), label: z.string().max(160), id: id.optional(),
      urgency: z.enum(["low", "high", "overdue"]).optional(),
    })).min(1).max(40),
  }),
  z.object({
    type: z.literal("table"),
    columns: z.array(z.string()).min(1).max(8),
    rows: z.array(z.array(z.union([z.string(), z.number()]))).max(50),
    source_ids: z.array(id).optional(),
  }),
  z.object({ type: z.literal("compare"), ids: ids.max(6), fields: z.array(z.string()).min(1).max(6) }),
  z.object({ type: z.literal("facts"), id, keys: z.array(z.string()).optional() }),
  z.object({ type: z.literal("stat"), label: z.string().max(60), value: z.string().max(40), sub: z.string().max(80).optional() }),
  z.object({ type: z.literal("markdown"), text: z.string().max(600) }),
]);

export type Block = z.infer<typeof BlockSchema>;

export const CanvasSpecSchema = z.object({
  title: z.string().max(120),
  layout: z.enum(["stack", "two-col"]).optional(),
  blocks: z.array(z.unknown()).max(8),
});

export type ValidatedCanvas = {
  title: string;
  layout: "stack" | "two-col";
  blocks: Block[];
  rejected: number; // invalid blocks degrade to one small "could not draw this part" note
};

/** Validate block by block: keep the valid ones, count the rest. */
export function validateCanvas(input: unknown): ValidatedCanvas | null {
  const spec = CanvasSpecSchema.safeParse(input);
  if (!spec.success) return null;
  const blocks: Block[] = [];
  let rejected = 0;
  for (const b of spec.data.blocks) {
    const r = BlockSchema.safeParse(b);
    if (r.success) blocks.push(r.data);
    else rejected++;
  }
  return { title: spec.data.title, layout: spec.data.layout ?? "stack", blocks, rejected };
}
