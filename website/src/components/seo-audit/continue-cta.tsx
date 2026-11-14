import { signUpUrlForSite } from "@/components/get-started";

function GoogleMark() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden>
      <path fill="#fff" d="M22.6 12.2c0-.8-.1-1.5-.2-2.2H12v4.2h5.9a5 5 0 0 1-2.2 3.3v2.7h3.6c2.1-1.9 3.3-4.8 3.3-8z" />
      <path fill="#fff" opacity=".85" d="M12 23c3 0 5.5-1 7.3-2.7l-3.6-2.7c-1 .7-2.2 1.1-3.7 1.1-2.9 0-5.3-1.9-6.2-4.5H2.1v2.8A11 11 0 0 0 12 23z" />
      <path fill="#fff" opacity=".7" d="M5.8 14.2a6.6 6.6 0 0 1 0-4.3V7.1H2.1a11 11 0 0 0 0 9.9z" />
      <path fill="#fff" opacity=".85" d="M12 5.4c1.6 0 3.1.6 4.2 1.7l3.2-3.2A11 11 0 0 0 2.1 7.1l3.7 2.8C6.7 7.3 9.1 5.4 12 5.4z" />
    </svg>
  );
}

const extras = [
  ["Your Google data", "connect Search Console to see which searches you are close to winning"],
  ["Every page, again and again", "your whole site re-read every few days, with a note when something breaks"],
  ["AI search", "whether ChatGPT, Claude and Google's AI Overviews mention you"],
  ["Suggestions you decide on", "pages to write, titles to fix, links to ask for, each with its numbers"],
] as const;

export function ContinueWithGoogle({ host }: { host: string }) {
  return (
    <section className="mt-10 flex flex-wrap items-center gap-6 rounded-[18px] border border-edge bg-gradient-to-br from-accent-soft to-white p-6 sm:p-7">
      <div className="min-w-0 flex-[1_1_22rem]">
        <h2 className="font-display text-2xl font-bold tracking-tight text-ink">
          This report is yours to keep. Want Meelu to keep going?
        </h2>
        <p className="mt-2 text-sub">Sign in and Meelu adds what a one-time check cannot:</p>
        <ul className="mt-3 flex flex-col gap-2 text-sm text-ink">
          {extras.map(([title, body]) => (
            <li key={title}>
              <span className="text-good">✓</span> <b>{title}</b> — {body}
            </li>
          ))}
        </ul>
      </div>
      <div className="flex flex-[0_1_18rem] flex-col gap-2.5">
        <a
          href={signUpUrlForSite(host)}
          className="inline-flex min-h-12 w-full items-center justify-center gap-2.5 rounded-xl bg-accent px-5 font-semibold text-white transition-colors hover:bg-accent-hi"
        >
          <GoogleMark />
          Continue with Google
        </a>
        <span className="text-center text-xs text-faint">
          Meelu starts with {host} already filled in. Nothing changes on your site without your approval.
        </span>
      </div>
    </section>
  );
}
