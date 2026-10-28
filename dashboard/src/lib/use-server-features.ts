"use client";

import { useApi } from "@/lib/use-api";

interface ServerFeatures {
  localSeoEnabled: boolean;
}

export function useLocalSeoEnabled(): boolean | null {
  const { data } = useApi<ServerFeatures>("/api/v1/server");
  return data ? data.localSeoEnabled === true : null;
}
