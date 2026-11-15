import Image from "next/image";
import Link from "next/link";
import type { Metadata } from "next";
import type { LucideIcon } from "lucide-react";
import { ArrowRight } from "lucide-react";
import { signUpUrl } from "@/components/get-started";
import { features, featureUrl, getFeature } from "@/lib/features";
import type { FeatureSlug } from "@/lib/features";
import { site } from "@/lib/site";

const container = "mx-auto w-full max-w-[1200px] px-4 sm:px-6";
const h2 = "font-display text-[32px] font-bold leading-[1.12] tracking-[-0.02em] text-balance sm:text-[40px]";
const card = "rounded-[20px] border border-edge bg-white p-[22px] sm:p-[26px]";
export const signInUrl = `${site.appUrl}/login`;

type Faq = { q: string; a: string };
type App = { name: string; icon: string };

export function featureMetadata(slug: FeatureSlug): Metadata {
  const feature = getFeature(slug);
  const url = featureUrl(slug);
  return {
    title: { absolute: feature.metaTitle },
    description: feature.metaDescription,
    alternates: { canonical: url },
    openGraph: { title: feature.metaTitle, description: feature.metaDescription, url, type: "website", siteName: site.name },
    twitter: { card: "summary_large_image", title: feature.metaTitle, description: feature.metaDescription },
  };
}

export function FeatureSchema({ slug, faqs }: { slug: FeatureSlug; faqs: Faq[] }) {
  const feature = getFeature(slug);
  const url = featureUrl(slug);
  const schema = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "SoftwareApplication",
        "@id": `${url}#software`,
        name: `${site.name} ${feature.name}`,
        description: feature.metaDescription,
        url,
        applicationCategory: "BusinessApplication",
        operatingSystem: "Web browser",
        featureList: feature.featureList,
        isPartOf: { "@type": "SoftwareApplication", name: site.name, url: site.url },
        publisher: { "@type": "Organization", name: site.name, url: site.url },
      },
      {
        "@type": "FAQPage",
        "@id": `${url}#faq`,
        mainEntity: faqs.map((f) => ({
          "@type": "Question",
          name: f.q,
          acceptedAnswer: { "@type": "Answer", text: f.a },
        })),
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: site.name, item: site.url },
          { "@type": "ListItem", position: 2, name: feature.name, item: url },
        ],
      },
    ],
  };
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }} />;
}

export function Eyebrow({ children, className = "text-accent" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mb-2.5 text-[13px] font-bold uppercase tracking-[.08em] ${className}`}>{children}</div>;
}

function Check({ className = "text-accent" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.5" className={`mt-[3px] flex-none ${className}`} aria-hidden>
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

export function CtaButtons({ dark = false }: { dark?: boolean }) {
  return (
    <div className="flex flex-wrap gap-3">
      <a
        href={signUpUrl}
        className={`inline-flex min-h-12 items-center gap-2 rounded-xl px-6 text-base font-semibold transition-colors ${
          dark ? "bg-white text-accent-hi hover:bg-accent-soft" : "bg-accent text-white hover:bg-accent-hi"
        }`}
      >
        Get started
        <ArrowRight size={18} aria-hidden />
      </a>
      <a
        href={signInUrl}
        className={`inline-flex min-h-12 items-center rounded-xl border px-6 text-base font-semibold transition-colors ${
          dark ? "border-white/40 text-white hover:bg-white/10" : "border-edge2 bg-white text-ink hover:bg-panel2"
        }`}
      >
        Sign in
      </a>
    </div>
  );
}

export function FeatureHero({
  badge,
  title,
  lead,
  points,
  demo,
  note,
}: {
  badge: string;
  title: React.ReactNode;
  lead: React.ReactNode;
  points: string[];
  demo: React.ReactNode;
  note?: React.ReactNode;
}) {
  return (
    <section style={{ background: "radial-gradient(1200px 500px at 70% 0%, #eef2ff, #fff 70%)" }}>
      <div className={`${container} grid items-center gap-x-12 gap-y-8 pb-20 pt-8 sm:gap-y-12 sm:pt-16 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr]`}>
        <div className="min-w-0 lg:col-start-1 lg:row-start-1 lg:self-end">
          <span className="mb-5 inline-flex items-center gap-2 rounded-full bg-accent-soft px-3.5 py-1 text-[13px] font-semibold text-accent-hi sm:mb-6 lg:text-[15px]">
            <span className="ft-pulse size-2 rounded-full bg-accent" />
            {badge}
          </span>
          <h1 className="mb-5 font-display text-[38px] font-extrabold leading-[1.04] tracking-[-0.025em] text-balance sm:mb-6 sm:text-[54px] lg:text-[60px]">
            {title}
          </h1>
          <div className="mb-7 max-w-[600px] space-y-3 text-[17px] text-sub sm:mb-8 sm:text-[19px] lg:leading-[1.55]">{lead}</div>
          <CtaButtons />
        </div>
        <div className="flex min-w-0 justify-center lg:col-start-2 lg:row-span-2 lg:row-start-1">{demo}</div>
        <div className="min-w-0 lg:col-start-1 lg:row-start-2 lg:self-start">
          <ul className="flex flex-col gap-2 text-[15px] text-sub">
            {points.map((point) => (
              <li key={point} className="flex gap-2">
                <Check className="text-good" />
                {point}
              </li>
            ))}
          </ul>
          {note ? <p className="mt-5 text-sm text-faint">{note}</p> : null}
        </div>
      </div>
    </section>
  );
}

const promises = ["Uses Google's official APIs", "Nothing changes without your OK", "Every suggestion shows its proof"];

export function TrustLine({ apps }: { apps: App[] }) {
  return (
    <section className="border-y border-panel2 bg-white py-6" aria-label="Works with">
      <div className={`${container} flex flex-wrap items-center justify-between gap-x-10 gap-y-5`}>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 text-[15px] font-semibold text-sub">
          <span className="text-[13px] font-bold uppercase tracking-[.08em] text-faint">Works with</span>
          {apps.map((app) => (
            <span key={app.name} className="inline-flex items-center gap-2">
              <Image src={`/brand/${app.icon}.svg`} alt="" width={20} height={20} />
              {app.name}
            </span>
          ))}
        </div>
        <ul className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-sub">
          {promises.map((promise) => (
            <li key={promise} className="flex gap-1.5">
              <Check />
              {promise}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function SectionHead({
  eyebrow,
  title,
  lead,
  center = false,
}: {
  eyebrow: string;
  title: React.ReactNode;
  lead?: React.ReactNode;
  center?: boolean;
}) {
  return (
    <div className={`mb-10 max-w-[720px] ${center ? "mx-auto text-center" : ""}`}>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 className={`mb-3 ${h2}`}>{title}</h2>
      {lead ? <p className="text-lg text-sub">{lead}</p> : null}
    </div>
  );
}

export function ProblemSection({
  title,
  lead,
  problems,
}: {
  title: React.ReactNode;
  lead?: React.ReactNode;
  problems: { title: string; body: string }[];
}) {
  return (
    <section className="py-20 sm:py-24">
      <div className={container}>
        <SectionHead eyebrow="The problem" title={title} lead={lead} />
        <div className="grid grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-4">
          {problems.map((problem) => (
            <div key={problem.title} className="rounded-[20px] border border-[#fecaca] bg-[#fffafa] p-[22px] sm:p-[26px]">
              <div className="mb-4 flex size-10 items-center justify-center rounded-xl bg-[#fee2e2] text-bad">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden>
                  <path d="M12 8v5M12 16.5v.5" />
                  <circle cx="12" cy="12" r="9" />
                </svg>
              </div>
              <h3 className="mb-2 font-display text-[20px] font-bold leading-snug">{problem.title}</h3>
              <p className="text-[15px] leading-relaxed text-sub">{problem.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function HowItWorks({
  title,
  lead,
  steps,
}: {
  title: React.ReactNode;
  lead?: React.ReactNode;
  steps: { title: string; body: string }[];
}) {
  return (
    <section id="how" className="scroll-mt-16 bg-bg py-20 sm:py-24">
      <div className={container}>
        <SectionHead eyebrow="How it works" title={title} lead={lead} center />
        <ol className="grid grid-cols-[repeat(auto-fit,minmax(min(280px,100%),1fr))] gap-5">
          {steps.map((step, i) => (
            <li key={step.title} className={`${card} relative`}>
              <div className="mb-4 flex size-10 items-center justify-center rounded-xl bg-accent font-display text-base font-extrabold text-white">
                {i + 1}
              </div>
              <h3 className="mb-2 font-display text-[21px] font-bold leading-snug">{step.title}</h3>
              <p className="text-[15px] leading-relaxed text-sub">{step.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

export function FeatureBlocks({
  eyebrow = "What you get",
  title,
  lead,
  items,
}: {
  eyebrow?: string;
  title: React.ReactNode;
  lead?: React.ReactNode;
  items: { icon: LucideIcon; title: string; body: string; tone?: { bg: string; fg: string } }[];
}) {
  return (
    <section className="py-20 sm:py-24">
      <div className={container}>
        <SectionHead eyebrow={eyebrow} title={title} lead={lead} />
        <div className="grid grid-cols-[repeat(auto-fill,minmax(min(330px,100%),1fr))] gap-4">
          {items.map(({ icon: Icon, title: itemTitle, body, tone }) => (
            <article
              key={itemTitle}
              className={`${card} transition duration-200 hover:-translate-y-1 hover:shadow-[0_16px_40px_rgba(79,70,229,0.12)] motion-reduce:hover:translate-y-0`}
            >
              <div
                className="mb-4 flex size-11 items-center justify-center rounded-xl"
                style={{ background: tone?.bg ?? "#eef2ff", color: tone?.fg ?? "#4f46e5" }}
              >
                <Icon size={21} aria-hidden />
              </div>
              <h3 className="mb-2 font-display text-[19px] font-bold leading-snug">{itemTitle}</h3>
              <p className="text-[15px] leading-relaxed text-sub">{body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Spotlight({
  eyebrow,
  title,
  lead,
  points,
  visual,
  flip = false,
  tone = "white",
}: {
  eyebrow: string;
  title: React.ReactNode;
  lead: React.ReactNode;
  points?: string[];
  visual: React.ReactNode;
  flip?: boolean;
  tone?: "white" | "tint";
}) {
  return (
    <section className={`py-20 sm:py-24 ${tone === "tint" ? "bg-bg" : "bg-white"}`}>
      <div className={`${container} flex flex-wrap items-center gap-x-14 gap-y-10`}>
        <div className={`min-w-0 flex-[1_1_400px] ${flip ? "lg:order-2" : ""}`}>
          <Eyebrow>{eyebrow}</Eyebrow>
          <h2 className={`mb-3.5 ${h2}`}>{title}</h2>
          <div className="mb-5 space-y-3 text-lg text-sub">{lead}</div>
          {points ? (
            <ul className="flex flex-col gap-2.5 text-base">
              {points.map((point) => (
                <li key={point} className="flex gap-2">
                  <Check />
                  {point}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
        <div className={`min-w-0 flex-[1_1_440px] ${flip ? "lg:order-1" : ""}`}>{visual}</div>
      </div>
    </section>
  );
}

export function ControlSection({
  title = "Meelu suggests, and you decide.",
  lead,
  does,
  doesNot,
}: {
  title?: React.ReactNode;
  lead?: React.ReactNode;
  does: string[];
  doesNot: string[];
}) {
  return (
    <section className="bg-[#13112e] py-20 text-white sm:py-24">
      <div className={container}>
        <div className="mb-10 max-w-[720px]">
          <Eyebrow className="text-[#a5b4fc]">You stay in charge</Eyebrow>
          <h2 className={`mb-3 ${h2}`}>{title}</h2>
          {lead ? <p className="text-lg text-[#c7d2fe]">{lead}</p> : null}
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-[20px] border border-white/[.12] bg-white/[.06] p-[22px] sm:p-[26px]">
            <h3 className="mb-4 font-display text-[19px] font-bold">What Meelu does</h3>
            <ul className="flex flex-col gap-3 text-[15px] text-[#e0e7ff]">
              {does.map((item) => (
                <li key={item} className="flex gap-2.5">
                  <Check className="text-[#34d399]" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-[20px] border border-white/[.12] bg-white/[.06] p-[22px] sm:p-[26px]">
            <h3 className="mb-4 font-display text-[19px] font-bold">What Meelu does not do</h3>
            <ul className="flex flex-col gap-3 text-[15px] text-[#e0e7ff]">
              {doesNot.map((item) => (
                <li key={item} className="flex gap-2.5">
                  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.5" className="mt-[3px] flex-none text-[#fca5a5]" aria-hidden>
                    <path d="M6 6l12 12M18 6L6 18" />
                  </svg>
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

export function FeatureFaq({ faqs, docsHref }: { faqs: Faq[]; docsHref?: string }) {
  return (
    <section id="faq" className="scroll-mt-16 py-20 sm:py-24">
      <div className={`${container} grid gap-10 lg:grid-cols-[360px_1fr] lg:gap-16`}>
        <div>
          <Eyebrow>Questions</Eyebrow>
          <h2 className={`mb-3 ${h2}`}>Before you start.</h2>
          {docsHref ? (
            <p className="text-lg text-sub">
              Want the details?{" "}
              <a href={docsHref} className="font-semibold text-accent-hi hover:text-[#312e81]">
                Read the docs
              </a>
              .
            </p>
          ) : null}
        </div>
        <div className="border-b border-edge">
          {faqs.map((faq, i) => (
            <details key={faq.q} open={i === 0} className="group border-t border-edge py-5">
              <summary className="flex cursor-pointer list-none justify-between gap-4 text-lg font-semibold [&::-webkit-details-marker]:hidden">
                <span>{faq.q}</span>
                <span className="text-accent group-open:hidden">+</span>
                <span className="hidden text-accent group-open:inline">−</span>
              </summary>
              <p className="mt-2.5 text-sub">{faq.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

export function PartOfMeelu({ current }: { current: FeatureSlug }) {
  const others = features.filter((f) => f.slug !== current);
  return (
    <section className="bg-bg py-16">
      <div className={container}>
        <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <Eyebrow>Part of Meelu</Eyebrow>
            <h2 className="font-display text-[26px] font-bold tracking-[-0.02em] sm:text-[30px]">One growth team for your whole site.</h2>
          </div>
          <Link href="/" className="inline-flex items-center gap-1.5 font-semibold text-accent-hi hover:text-[#312e81]">
            See everything Meelu does <ArrowRight size={16} aria-hidden />
          </Link>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          {others.map((feature) => (
            <Link
              key={feature.slug}
              href={`/${feature.slug}`}
              className="group rounded-2xl border border-edge bg-white p-4 transition hover:border-[#a5b4fc] hover:shadow-[0_10px_30px_rgba(79,70,229,0.1)]"
            >
              <div className="mb-1 flex items-center justify-between font-display text-[17px] font-bold">
                {feature.name}
                <ArrowRight size={16} className="text-faint transition group-hover:translate-x-0.5 group-hover:text-accent" aria-hidden />
              </div>
              <p className="text-sm text-sub">{feature.blurb}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

export function FinalCta({ title, lead }: { title: React.ReactNode; lead: React.ReactNode }) {
  return (
    <section className="py-20 sm:py-24">
      <div className={container}>
        <div
          className="grid items-center gap-8 rounded-[28px] bg-accent px-6 py-12 text-white sm:px-12 lg:grid-cols-[1fr_auto] lg:gap-16"
          style={{ backgroundImage: "radial-gradient(600px 300px at 80% 0%, #6366f1, transparent)" }}
        >
          <div>
            <h2 className="mb-3 font-display text-[32px] font-bold leading-[1.15] tracking-[-0.02em] text-balance sm:text-[40px]">{title}</h2>
            <p className="text-lg text-[#e0e7ff]">{lead}</p>
          </div>
          <div>
            <CtaButtons dark />
            <p className="mt-3 text-sm text-[#c7d2fe]">Sign in with Google or email.</p>
          </div>
        </div>
      </div>
    </section>
  );
}

export function MockCard({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-[20px] border border-edge bg-white p-5 shadow-[0_24px_60px_rgba(15,23,42,0.08)] sm:p-6 ${className}`}>
      {children}
    </div>
  );
}
