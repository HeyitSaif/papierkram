import * as React from "react";
import { cn } from "@/lib/utils";

export function Badge({ className, tone = "muted", ...props }: React.HTMLAttributes<HTMLSpanElement> & { tone?: "muted" | "accent" | "ok" | "warn" | "outline" }) {
  const tones = {
    muted: "bg-surface-2 text-fg-muted",
    accent: "bg-accent-soft text-accent",
    ok: "bg-surface-2 text-ok",
    warn: "bg-surface-2 text-warn",
    outline: "border border-border text-fg-muted",
  } as const;
  return <span className={cn("inline-flex items-center gap-1 rounded-chip px-2 py-0.5 text-[11px] font-medium leading-4", tones[tone], className)} {...props} />;
}
