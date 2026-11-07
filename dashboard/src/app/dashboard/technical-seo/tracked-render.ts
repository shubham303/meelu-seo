"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/use-api";
import type { SiteRenderDevice, SiteRenderStatus } from "@/lib/types";

export function useRender(siteId: string | null, device: SiteRenderDevice) {
  const [status, setStatus] = useState<SiteRenderStatus | null>(null);

  const poll = useCallback(async () => {
    if (!siteId) return null;
    try {
      const res = await api<{ status: SiteRenderStatus }>(
        `/api/v1/site/page-renders/status?device=${device}`,
      );
      setStatus(res.status);
      return res.status;
    } catch {
      return null;
    }
  }, [siteId, device]);

  useEffect(() => {
    const id = setTimeout(() => void poll(), 0);
    return () => clearTimeout(id);
  }, [poll]);

  return { status, device, refresh: poll };
}

export type Render = ReturnType<typeof useRender>;
