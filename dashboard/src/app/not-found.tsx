import { Recovery } from "@/components/recovery";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-1 bg-bg px-4">
      <Recovery title="This page doesn't exist." hint="Someone moved or removed it, so go back or go home." />
    </main>
  );
}
