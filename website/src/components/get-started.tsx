import { ArrowRight } from "lucide-react";
import { site } from "@/lib/site";

export const signUpUrl = `${site.appUrl}/signup`;

export function signUpUrlForSite(domain: string): string {
  return `${signUpUrl}?site=${encodeURIComponent(domain)}`;
}
const signInUrl = `${site.appUrl}/login`;

export function GetStarted() {
  return (
    <div className="flex flex-col items-center">
      <div className="flex flex-col items-center justify-center gap-3 sm:flex-row">
        <a
          href={signUpUrl}
          className="inline-flex h-12 items-center gap-2.5 rounded-lg bg-accent px-6 text-base font-medium text-white transition-colors hover:bg-accent-hi"
        >
          Get started
          <ArrowRight size={18} />
        </a>
      </div>
      <p className="mt-3 text-xs text-faint">
        <a
          href={signInUrl}
          className="text-sub underline decoration-edge underline-offset-4 transition-colors hover:text-ink hover:decoration-accent"
        >
          Sign in
        </a>
      </p>
    </div>
  );
}
