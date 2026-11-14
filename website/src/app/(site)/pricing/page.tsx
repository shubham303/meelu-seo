import type { Metadata } from "next";
import { signUpUrl } from "@/components/get-started";
import { site } from "@/lib/site";
import { softwareApplicationJson } from "@/lib/software-schema";

const title = "Meelu pricing: about $15 a month for one website, plus what you use";
const description =
  "One plan, no subscription. 1 credit is 1 US dollar. One website costs $0.50 a day, 2 to 10 cost $0.30 a day each, 11 or more $0.20 a day each, and the SEO data platform and AI models are charged per use.";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: `${site.url}/pricing` },
  openGraph: { title, description, url: `${site.url}/pricing`, type: "website" },
};

const byoKeySteps = [
  {
    title: "Create a key.",
    body: "Sign in to the Anthropic Console, open Settings, then API keys, and create a new key. Add a payment method or credits to your Anthropic account.",
  },
  {
    title: "Open Settings.",
    body: "In Meelu, go to Settings, then AI model, find the Your own model key card and choose Anthropic as the LLM provider.",
  },
  {
    title: "Save it.",
    body: "Paste the key and choose Save key. Meelu checks it with Anthropic before saving.",
  },
  {
    title: "Pick one of its models.",
    body: "Choose a model on your key under Settings, AI model. Your background agents and new chats run on it until you pick another.",
  },
];

const tiers = [
  { sites: "1 website", price: "$0.50" },
  { sites: "2–10 websites", price: "$0.30" },
  { sites: "11+ websites", price: "$0.20" },
];

const examples = [
  { sites: "1 website", day: "$0.50/day", month: "~$15/month" },
  { sites: "3 websites", day: "$0.90/day", month: "~$27/month" },
  { sites: "10 websites", day: "$3.00/day", month: "~$90/month" },
  { sites: "20 websites", day: "$4.00/day", month: "~$120/month" },
];

const usageServices = [
  { name: "SEO data platform", what: "Keyword data, search results and backlinks" },
  { name: "AI model (LLM) APIs", what: "The model behind the agent, unless you use your own key" },
];

const faqs = [
  {
    q: "Is there a monthly plan or a free tier?",
    a: "No. There is one way to pay: credits. You never pick a plan, a tier or a seat count.",
  },
  {
    q: "Is there a free trial?",
    a: "Yes. The first website you add is free for the first day of your account. External data and AI services still need credits, or you can run the agent on your own LLM key, set up in Settings under AI model.",
  },
  {
    q: "When are my websites charged?",
    a: "Once a day, in one charge for all your websites together, at the time you added your first website. A website you add later in the day costs only the difference for the rest of that day, and you need the credits to cover it. Deleting a website stops its price from the next day; the day already paid is not refunded.",
  },
  {
    q: "How do I know what a service call cost?",
    a: "Every charge shows in the credit history under Settings in the app, with what it was for and the amount.",
  },
  {
    q: "What happens when my credits run out?",
    a: "If your balance can't cover the next day, or usage takes it below zero, all your websites pause together. You can still open and read everything: pages, issues, Search Console data and drafts. Crawls, Google syncs, the agent and paid services stop. Add credits and every website is back on at once. Nothing is deleted while they are paused, however long that lasts.",
  },
  {
    q: "Can I pause a single website?",
    a: "No. Pausing is for the whole account and only happens when credits run out. To stop paying for one website, delete it.",
  },
];

export default function PricingPage() {
  return (
    <div>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: softwareApplicationJson }} />
      <section className="relative overflow-hidden border-b border-edge">
        <div aria-hidden className="grain absolute inset-0" />
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(55% 45% at 50% 0%, var(--color-accent-soft), transparent 72%)",
          }}
        />
        <div className="relative mx-auto w-full max-w-4xl px-6 py-16 text-center sm:py-20">
          <h1 className="font-display text-4xl leading-[1.1] tracking-tight text-ink sm:text-5xl">
            Pricing
          </h1>
          <h2 className="mt-4 font-display text-2xl tracking-tight text-ink text-balance sm:text-3xl">
            One plan. Pay for what you use.
          </h2>
          <p className="mx-auto mt-5 max-w-2xl text-base text-sub text-pretty sm:text-lg">
            Meelu runs on credits, where <span className="font-semibold text-ink">1 credit = $1 USD</span>.
          </p>
          <p className="mx-auto mt-3 max-w-2xl text-base text-sub text-pretty sm:text-lg">
            You pay a small daily platform fee for each active website. Additional credits are deducted
            based on your usage of external services.
          </p>
          <p className="mx-auto mt-3 max-w-2xl text-base text-ink text-pretty sm:text-lg">
            No subscriptions. No multiple plans. Just simple, transparent, usage-based pricing.
          </p>
        </div>
      </section>

      <section className="mx-auto w-full max-w-4xl px-6 py-16">
        <h2 className="font-display text-2xl tracking-tight text-ink sm:text-3xl">Daily platform fee</h2>
        <div className="mt-6 overflow-hidden rounded-2xl border border-edge bg-panel text-sm">
          <div className="grid grid-cols-2 gap-4 border-b border-edge px-6 py-3 font-mono text-[11px] uppercase tracking-widest text-faint">
            <span>Active websites</span>
            <span className="text-right">Price per website/day</span>
          </div>
          {tiers.map((tier) => (
            <div
              key={tier.sites}
              className="grid grid-cols-2 items-center gap-4 border-b border-edge px-6 py-4 last:border-b-0"
            >
              <span className="text-ink">{tier.sites}</span>
              <span className="text-right font-display text-2xl font-semibold tracking-tight text-ink">
                {tier.price}
              </span>
            </div>
          ))}
        </div>

        <h3 className="mt-10 text-base font-semibold text-ink">Examples:</h3>
        <ul className="mt-3 space-y-2 text-sub">
          {examples.map((row) => (
            <li key={row.sites} className="flex gap-2">
              <span aria-hidden className="text-faint">
                •
              </span>
              <span>
                <span className="text-ink">{row.sites}:</span> {row.day} ({row.month})
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-sub text-pretty">
          The platform fee is charged once daily as a combined charge for all active websites.
        </p>
      </section>

      <section className="border-t border-edge">
        <div className="mx-auto w-full max-w-4xl px-6 py-16">
          <h2 className="font-display text-2xl tracking-tight text-ink sm:text-3xl">Usage-based charges</h2>
          <p className="mt-4 text-sub text-pretty">
            External services consume additional credits based on actual usage. These are the only ones:
          </p>
          <dl className="mt-6 divide-y divide-edge rounded-2xl border border-edge bg-panel text-sm">
            {usageServices.map((service) => (
              <div key={service.name} className="flex flex-col gap-1 px-6 py-4 sm:flex-row sm:gap-6">
                <dt className="shrink-0 font-medium text-ink sm:w-52">{service.name}</dt>
                <dd className="text-sub">{service.what}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-6 font-semibold text-ink">Only pay when they&apos;re used. No usage, no charge.</p>
          <p className="mt-2 text-sm text-sub text-pretty">
            Connecting your own apps, such as your CMS, email or CRM, costs nothing extra.
          </p>
        </div>
      </section>

      <section className="border-t border-edge">
        <div className="mx-auto w-full max-w-4xl px-6 py-16">
          <p className="font-mono text-[11px] uppercase tracking-widest text-faint">
            Your own key
          </p>
          <h2 className="mt-3 font-display text-2xl tracking-tight text-ink">
            Bring your own Anthropic key
          </h2>
          <p className="mt-4 text-sm text-sub text-pretty">
            The agent can run on your own Anthropic API key. Its model calls are then billed to
            your Anthropic account, not to your Meelu credits.
          </p>
          <ol className="mt-6 space-y-4 rounded-2xl border border-edge bg-panel p-6 text-sm text-sub">
            {byoKeySteps.map((step, i) => (
              <li key={step.title} className="flex gap-4">
                <span className="shrink-0 font-mono text-ink">{i + 1}</span>
                <span className="text-pretty">
                  <span className="text-ink">{step.title}</span> {step.body}
                </span>
              </li>
            ))}
          </ol>
          <ul className="mt-6 space-y-2 text-sm text-sub text-pretty">
            <li>
              Meelu stores the key encrypted and uses it only for your own tasks. Remove it at any
              time and it is deleted.
            </li>
            <li>
              You can still pick a Meelu model for a single task in the chat. That task is
              charged to your credits.
            </li>
            <li>
              SEO data and page classification still use credits, because they run on
              Meelu&apos;s servers.
            </li>
            <li>
              On a Claude Max or Team plan? You can{" "}
              <a
                href="https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-and-team-plans"
                target="_blank"
                rel="noreferrer"
                className="text-ink underline underline-offset-4 hover:text-accent"
              >
                claim monthly API credits
              </a>{" "}
              for your key.
            </li>
          </ul>
        </div>
      </section>


      <section className="border-t border-edge">
        <div className="mx-auto w-full max-w-4xl px-6 py-16">
          <p className="font-mono text-[11px] uppercase tracking-widest text-faint">
            Questions
          </p>
          <dl className="mt-6 space-y-6">
            {faqs.map((f) => (
              <div key={f.q}>
                <dt className="text-base text-ink">{f.q}</dt>
                <dd className="mt-2 text-sm text-sub text-pretty">{f.a}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-12 text-center">
            <a
              href={signUpUrl}
              className="inline-block rounded-lg bg-accent px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-accent-hi"
            >
              Get started
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
