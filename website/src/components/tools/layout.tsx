import Link from "next/link";
import { CheckCircle2 } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export const toolContainer = "mx-auto w-full max-w-[1200px] px-4 sm:px-6";

const linkStyle =
  "[&_a]:font-semibold [&_a]:text-accent-hi [&_a]:transition-colors [&_a:hover]:text-[#312e81]";

const h2Style = "font-display text-[32px] font-bold leading-[1.15] tracking-[-0.02em] text-ink text-balance sm:text-[40px]";

type Tone = "white" | "tint";

const toneStyle: Record<Tone, string> = { white: "bg-white", tint: "bg-bg" };

export function Eyebrow({ children }: { children: React.ReactNode }) {
  return <div className="mb-2.5 text-[13px] font-bold uppercase tracking-[.08em] text-accent">{children}</div>;
}

export function ToolHero({
  crumb,
  title,
  intro,
  badges,
  children,
}: {
  crumb: string;
  title: React.ReactNode;
  intro: React.ReactNode;
  badges: string[];
  children?: React.ReactNode;
}) {
  return (
    <section
      className="border-b border-edge"
      style={{ background: "radial-gradient(1200px 500px at 70% 0%, #eef2ff, #fff 70%)" }}
    >
      <div className={`${toolContainer} pb-16 pt-10 sm:pb-20 sm:pt-14`}>
        <nav aria-label="Breadcrumb" className="text-sm text-faint">
          <Link href="/tools" className="transition-colors hover:text-accent">
            Free tools
          </Link>
          <span className="px-1.5">/</span>
          <span className="text-sub">{crumb}</span>
        </nav>
        <div className="mt-6 grid gap-x-16 gap-y-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr]">
          <h1 className="font-display text-[40px] font-extrabold leading-[1.04] tracking-[-0.025em] text-ink text-balance sm:text-[52px] lg:text-[60px]">
            {title}
          </h1>
          <div className="space-y-3 text-[17px] leading-relaxed text-sub text-pretty lg:col-start-2 lg:row-span-2 lg:row-start-1">
            {intro}
          </div>
          <ul className="flex flex-wrap content-start gap-x-5 gap-y-2.5 text-[15px] font-medium text-sub lg:col-start-1 lg:row-start-2">
            {badges.map((badge) => (
              <li key={badge} className="flex items-center gap-1.5">
                <CheckCircle2 size={16} className="text-good" />
                {badge}
              </li>
            ))}
          </ul>
        </div>
        {children ? <div className="mt-10 sm:mt-12">{children}</div> : null}
      </div>
    </section>
  );
}

function SectionHead({
  eyebrow,
  title,
  lead,
}: {
  eyebrow: string;
  title: React.ReactNode;
  lead?: React.ReactNode;
}) {
  return (
    <>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 className={h2Style}>{title}</h2>
      {lead ? <div className={`mt-3 space-y-3 text-lg leading-relaxed text-sub ${linkStyle}`}>{lead}</div> : null}
    </>
  );
}

export function ToolSection({
  id,
  tone = "white",
  eyebrow,
  title,
  lead,
  children,
}: {
  id?: string;
  tone?: Tone;
  eyebrow: string;
  title: React.ReactNode;
  lead?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <section id={id} className={`scroll-mt-16 py-20 sm:py-24 ${toneStyle[tone]}`}>
      <div className={toolContainer}>
        <div className="max-w-[760px]">
          <SectionHead eyebrow={eyebrow} title={title} lead={lead} />
        </div>
        {children ? <div className="mt-10">{children}</div> : null}
      </div>
    </section>
  );
}

export function SplitSection({
  id,
  tone = "white",
  eyebrow,
  title,
  lead,
  children,
}: {
  id?: string;
  tone?: Tone;
  eyebrow: string;
  title: React.ReactNode;
  lead?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section id={id} className={`scroll-mt-16 py-20 sm:py-24 ${toneStyle[tone]}`}>
      <div className={`${toolContainer} grid gap-10 lg:grid-cols-[400px_minmax(0,1fr)] lg:gap-16`}>
        <div className="lg:sticky lg:top-24 lg:self-start">
          <SectionHead eyebrow={eyebrow} title={title} lead={lead} />
        </div>
        <div className="min-w-0">{children}</div>
      </div>
    </section>
  );
}

const cardStyle = "rounded-[20px] border border-edge bg-white p-[22px] sm:p-[26px]";

export function FeatureGrid({
  items,
}: {
  items: Array<{ icon: LucideIcon; title: string; body: string }>;
}) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {items.map(({ icon: Icon, title, body }) => (
        <article key={title} className={cardStyle}>
          <div className="flex size-11 items-center justify-center rounded-xl bg-accent-soft text-accent">
            <Icon size={20} />
          </div>
          <h3 className="mt-4 font-display text-[19px] font-bold leading-snug text-ink">{title}</h3>
          <p className="mt-2 text-[15px] leading-relaxed text-sub">{body}</p>
        </article>
      ))}
    </div>
  );
}

export function Steps({ steps }: { steps: Array<{ name: string; text: string }> }) {
  return (
    <ol className="grid grid-cols-[repeat(auto-fit,minmax(min(250px,100%),1fr))] gap-4">
      {steps.map((step, i) => (
        <li key={step.name} className={cardStyle}>
          <div className="mb-3.5 font-display text-[15px] font-extrabold text-accent">
            {String(i + 1).padStart(2, "0")}
          </div>
          <h3 className="font-display text-[19px] font-bold leading-snug text-ink">{step.name}</h3>
          <p className="mt-2 text-[15px] leading-relaxed text-sub">{step.text}</p>
        </li>
      ))}
    </ol>
  );
}

export function Card({ title, children }: { title: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className={cardStyle}>
      <h3 className="font-display text-[19px] font-bold leading-snug text-ink">{title}</h3>
      <div
        className={`mt-3 space-y-3 text-[15px] leading-relaxed text-sub [&_strong]:font-semibold [&_strong]:text-ink ${linkStyle}`}
      >
        {children}
      </div>
    </div>
  );
}

export function CardPair({ children }: { children: React.ReactNode }) {
  return <div className="grid gap-4 md:grid-cols-2">{children}</div>;
}

export function ItemList({ children }: { children: React.ReactNode }) {
  return (
    <ul
      className={`border-b border-edge text-base leading-relaxed text-sub [&>li]:border-t [&>li]:border-edge [&>li]:py-5 [&_strong]:font-semibold [&_strong]:text-ink ${linkStyle}`}
    >
      {children}
    </ul>
  );
}

export function Definitions({ rows }: { rows: Array<{ term: string; tone: string; body: string }> }) {
  return (
    <dl className="border-b border-edge">
      {rows.map((row) => (
        <div key={row.term} className="border-t border-edge py-5">
          <dt className={`text-lg font-semibold ${row.tone}`}>{row.term}</dt>
          <dd className="mt-1.5 text-base leading-relaxed text-sub">{row.body}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Prose({ children }: { children: React.ReactNode }) {
  return <div className={`space-y-4 text-base leading-relaxed text-sub ${linkStyle}`}>{children}</div>;
}

export function Limits({
  tone = "white",
  lead,
  children,
}: {
  tone?: Tone;
  lead?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <SplitSection tone={tone} eyebrow="Limits" title="What it does not do" lead={lead}>
      <ItemList>{children}</ItemList>
    </SplitSection>
  );
}

export function ToolFaq({
  tone = "white",
  faqs,
}: {
  tone?: Tone;
  faqs: Array<{ q: string; a: string }>;
}) {
  return (
    <SplitSection id="faq" tone={tone} eyebrow="Questions" title="Frequently asked questions">
      <div className="border-b border-edge">
        {faqs.map((faq, i) => (
          <details key={faq.q} open={i === 0} className="group border-t border-edge py-5">
            <summary className="flex cursor-pointer list-none justify-between gap-4 text-lg font-semibold text-ink [&::-webkit-details-marker]:hidden">
              <span>{faq.q}</span>
              <span className="text-accent group-open:hidden">+</span>
              <span className="hidden text-accent group-open:inline">−</span>
            </summary>
            <p className="mt-2.5 text-base leading-relaxed text-sub">{faq.a}</p>
          </details>
        ))}
      </div>
    </SplitSection>
  );
}

export function ToolNextStep({
  tone = "white",
  title,
  children,
}: {
  tone?: Tone;
  title: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className={`py-20 sm:py-24 ${toneStyle[tone]}`}>
      <div className={toolContainer}>
        <div
          className="grid gap-6 rounded-[28px] bg-accent px-6 py-12 text-white sm:px-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)] lg:gap-16"
          style={{ backgroundImage: "radial-gradient(600px 300px at 80% 0%, #6366f1, transparent)" }}
        >
          <h2 className="font-display text-[32px] font-bold leading-[1.15] tracking-[-0.02em] text-balance sm:text-[40px]">
            {title}
          </h2>
          <div className="space-y-4 text-lg leading-relaxed text-[#e0e7ff] [&_a]:font-semibold [&_a]:text-white [&_a]:underline [&_a]:decoration-white/40 [&_a]:underline-offset-4 [&_a:hover]:decoration-white">
            {children}
          </div>
        </div>
      </div>
    </section>
  );
}
