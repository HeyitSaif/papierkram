"use client";
import { useCallback, useEffect, useState } from "react";
import { api, type DueSoon, type ItemCard } from "@/lib/brain";
import { useIngest } from "@/lib/ingest-store";

export type Stats = {
  files: number;
  by_category: Record<string, number>;
  by_kind: Record<string, number>;
  by_status: Record<string, number>;
  queue: number;
  models: { chat?: string; extract?: string; embed?: string };
  embed_ok: boolean;
};

export type Section<T> = { state: "loading" | "ok" | "offline"; data: T };

export const pad = (n: number) => String(n).padStart(2, "0");
export const isoDate = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);

export function daysUntil(date: string, today: Date) {
  const [y, m, d] = date.slice(0, 10).split("-").map(Number);
  return Math.round((new Date(y, m - 1, d).getTime() - new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime()) / 86400000);
}

function init<T>(data: T): Section<T> {
  return { state: "loading", data };
}

export function useBrain() {
  const [stats, setStats] = useState<Section<Stats | null>>(init(null));
  const [recent, setRecent] = useState<Section<ItemCard[]>>(init([]));
  const [due, setDue] = useState<Section<DueSoon | null>>(init(null));
  const version = useIngest((s) => s.version);

  const load = useCallback(() => {
    api.stats().then((d) => setStats({ state: "ok", data: d as unknown as Stats }), () => setStats({ state: "offline", data: null }));
    api.recent(60).then((d) => setRecent({ state: "ok", data: d.items }), () => setRecent({ state: "offline", data: [] }));
    // /due-soon, not /deadlines: grouped by the API, overdue kept, done ones hidden, amounts on payments
    api.dueSoon(31, 30).then((d) => setDue({ state: "ok", data: d }), () => setDue({ state: "offline", data: null }));
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 20000);
    return () => clearInterval(t);
  }, [load]);

  useEffect(() => {
    if (version > 0) load();
  }, [version, load]);

  return { stats, recent, due };
}
