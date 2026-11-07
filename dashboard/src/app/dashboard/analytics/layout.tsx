import { ChatsPanel } from "@/features/analytics/chats-panel";

export default function AnalyticsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div data-full-bleed className="-mx-8 -mt-8 -mb-24 flex h-screen overflow-hidden">
      <ChatsPanel />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}
