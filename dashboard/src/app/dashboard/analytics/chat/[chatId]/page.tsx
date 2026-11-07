"use client";

import { useParams } from "next/navigation";
import { AnalyticsChatView } from "@/features/analytics/analytics-chat";

export default function AnalyticsChatPage() {
  const { chatId } = useParams<{ chatId: string }>();
  return <AnalyticsChatView key={chatId} chatId={chatId} />;
}
