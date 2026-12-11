"use client";
import { fileUrl, type ItemFull } from "@/lib/brain";

// Zero-dependency PDF viewer: the browser's own, jumped to the hit page.
export function PdfViewer({ item, page }: { item: ItemFull; page?: number }) {
  return <iframe key={`${item.id}-${page ?? 1}`} title={item.title} src={`${fileUrl(item.id)}#page=${page ?? 1}`} className="h-full w-full border-0 bg-surface-2" />;
}
