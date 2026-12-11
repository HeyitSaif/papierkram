"use client";
import { Children, isValidElement, cloneElement, type ReactNode, type ReactElement } from "react";
import ReactMarkdown from "react-markdown";
import type { ItemFull } from "@/lib/brain";

function terms(q?: string) {
  return (q ?? "").split(/\s+/).map((t) => t.replace(/[^\p{L}\p{N}-]/gu, "")).filter((t) => t.length >= 3);
}

function highlight(children: ReactNode, words: string[]): ReactNode {
  if (!words.length) return children;
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return Children.map(children, (c) => {
    if (typeof c === "string") {
      return c.split(re).map((part, i) => (i % 2 === 1 ? <mark key={i} className="pk-hit">{part}</mark> : part));
    }
    if (isValidElement(c)) {
      const el = c as ReactElement<{ children?: ReactNode }>;
      return cloneElement(el, undefined, highlight(el.props.children, words));
    }
    return c;
  });
}

export function TextViewer({ item, query }: { item: ItemFull; query?: string }) {
  const w = terms(query);
  const H = (Tag: "p" | "li" | "h1" | "h2" | "h3" | "td") =>
    function Comp({ children }: { children?: ReactNode }) { return <Tag>{highlight(children, w)}</Tag>; };
  return (
    <div className="h-full overflow-auto p-6">
      <article className="pk-md mx-auto max-w-2xl text-[15px] leading-relaxed">
        <ReactMarkdown components={{ p: H("p"), li: H("li"), h1: H("h1"), h2: H("h2"), h3: H("h3"), td: H("td") }}>
          {item.full_text || "_No text._"}
        </ReactMarkdown>
      </article>
    </div>
  );
}
