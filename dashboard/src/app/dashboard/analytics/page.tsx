"use client";

import { useEffect, useState } from "react";
import { AnalyticsChatView } from "@/features/analytics/analytics-chat";
import { onNewChat } from "@/features/analytics/chats";

export default function AnalyticsPage() {
  const [fresh, setFresh] = useState(0);

  useEffect(() => onNewChat(() => setFresh((n) => n + 1)), []);

  return <AnalyticsChatView key={fresh} />;
}
