import { ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

export const COMPOSIO_NOTE =
  "Meelu connects to your apps through Composio. Composio handles the sign-in, and Meelu never sees your password.";

export function ComposioNote({ className }: { className?: string }) {
  return (
    <p className={cn("flex items-start gap-1.5 text-[13px] text-faint", className)}>
      <ShieldCheck size={14} className="mt-[2px] shrink-0" aria-hidden />
      <span>
        {COMPOSIO_NOTE}{" "}
        <a
          href="https://composio.dev"
          target="_blank"
          rel="noreferrer"
          className="font-semibold text-accent-hi hover:underline"
        >
          About Composio
        </a>
      </span>
    </p>
  );
}
