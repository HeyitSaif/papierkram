"use client";
import { useEffect, useState } from "react";
import { api, type ItemFull } from "./brain";
import { useIngest } from "./ingest-store";

const cache = new Map<string, ItemFull>();

/** Fetch an item (cached); refetch when the ingest stream reports a change for it. */
export function useItem(id: string | undefined) {
  const [item, setItem] = useState<ItemFull | null>(id ? cache.get(id) ?? null : null);
  const [error, setError] = useState<string | null>(null);
  const status = useIngest((s) => (id ? s.items[id]?.status : undefined));
  useEffect(() => {
    if (!id) return;
    let alive = true;
    setItem(cache.get(id) ?? null);
    api.item(id).then(
      (r) => { cache.set(id, r); if (alive) { setItem(r); setError(null); } },
      (e) => alive && setError(String(e)),
    );
    return () => { alive = false; };
  }, [id, status]);
  return { item, error };
}
