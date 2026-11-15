"use client";

import { useState } from "react";
import { api, useApi } from "@/lib/use-api";
import { PickerShell, PropertyOption } from "./google-sync";

interface AnalyticsProperty {
  property: string;
  propertyId: string;
  name: string;
  kind: string | null;
}

interface AnalyticsAccount {
  account: string;
  name: string;
  properties: AnalyticsProperty[];
}

export function AnalyticsPropertyPicker({
  current,
  onCancel,
  onPicked,
}: {
  current: string | null;
  onCancel?: () => void;
  onPicked: () => Promise<void> | void;
}) {
  const { data, error } = useApi<{ accounts: AnalyticsAccount[] }>(
    "/api/v1/site/google/analytics/properties",
  );
  const [busy, setBusy] = useState(false);
  const [pickError, setPickError] = useState<string | null>(null);
  const accounts = data?.accounts ?? [];
  return (
    <PickerShell
      title="Which Analytics property measures this site?"
      hint="Google Analytics does not say which property belongs to which website, so pick the one for this site. Meelu imports nothing until you do."
      loading={!data && !error}
      error={pickError ?? error}
      onCancel={onCancel}
    >
      {accounts.flatMap((account) =>
        account.properties.map((p) => (
          <PropertyOption
            key={p.property}
            label={p.name || p.property}
            detail={p.property === current ? `${account.name} · current` : account.name}
            badge={p.propertyId}
            disabled={busy}
            onPick={async () => {
              setBusy(true);
              setPickError(null);
              try {
                await api("/api/v1/site/traffic/property", {
                  method: "PUT",
                  body: { property: p.property },
                });
                await api("/api/v1/site/traffic/sync-jobs", {
                  method: "POST",
                  body: { trigger: "user" },
                }).catch(() => undefined);
                await onPicked();
              } catch (e) {
                setPickError(e instanceof Error ? e.message : "Could not save the property");
              } finally {
                setBusy(false);
              }
            }}
          />
        )),
      )}
      {data && accounts.every((a) => a.properties.length === 0) && (
        <p className="text-sm text-sub">
          This Google account has no Analytics properties. Connect an account that can read the property
          for this site.
        </p>
      )}
    </PickerShell>
  );
}
