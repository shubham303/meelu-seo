"use client";

import { PageEnter } from "@/components/animate";
import { PageHeader } from "@/components/ui";
import { OwnKeyCard } from "@/features/llm-models/own-key-card";
import { ConnectedAppsSection } from "@/features/connected-apps/connected-apps-section";
import { GoogleConnectionsSection } from "@/features/google-sync/google-sync";

export default function ConnectionsPage() {
  return (
    <PageEnter>
      <PageHeader
        title="Connections"
        description="The hands. Meelu is the memory; each platform you connect here is something the agent can act through. Search Console and Google Analytics feed the Search performance and Traffic screens. Every account here signs in through Composio."
      />

      <OwnKeyCard />

      <GoogleConnectionsSection />
      <ConnectedAppsSection />
    </PageEnter>
  );
}
