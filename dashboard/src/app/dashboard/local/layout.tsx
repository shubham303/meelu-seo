"use client";

import { EmptyState, Spinner } from "@/components/ui";
import { useLocalSeoEnabled } from "@/lib/use-server-features";
import { MapPin } from "lucide-react";
import { LocalShell } from "./local-shell";

export default function LocalLayout({ children }: { children: React.ReactNode }) {
  const enabled = useLocalSeoEnabled();
  if (enabled === null) {
    return (
      <div className="flex justify-center py-14">
        <Spinner />
      </div>
    );
  }
  if (!enabled) {
    return <EmptyState icon={MapPin} title="Local SEO is not available yet" hint="It opens once Google approves Business Profile access." />;
  }
  return <LocalShell>{children}</LocalShell>;
}
