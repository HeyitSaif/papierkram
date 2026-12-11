import * as React from "react";
import { cn } from "@/lib/utils";

type Variant = "default" | "ghost" | "outline" | "accent";
type Size = "sm" | "md" | "icon";

const variants: Record<Variant, string> = {
  default: "bg-fg text-surface hover:opacity-90",
  ghost: "bg-transparent text-fg-muted hover:bg-surface-2 hover:text-fg",
  outline: "border border-border bg-surface text-fg hover:bg-surface-2",
  accent: "bg-accent text-accent-fg hover:opacity-90",
};
const sizes: Record<Size, string> = { sm: "h-7 px-2.5 text-xs", md: "h-9 px-3.5 text-sm", icon: "h-8 w-8 p-0" };

export const Button = React.forwardRef<HTMLButtonElement, React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size }>(
  ({ className, variant = "default", size = "md", ...props }, ref) => (
    <button
      ref={ref}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-control font-medium transition-colors disabled:pointer-events-none disabled:opacity-40",
        variants[variant], sizes[size], className,
      )}
      {...props}
    />
  ),
);
Button.displayName = "Button";
