import type { Metadata } from "next";
import {
  ArrowRight,
  BadgeCheck,
  Bot,
  ChartLine,
  Check,
  ChevronDown,
  Globe,
  Heart,
  IndianRupee,
  Mail,
  MapPin,
  MessageCircle,
  Megaphone,
  Search,
  SearchCheck,
  Star,
  Store,
  UserCheck,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const title = "Meelu Agency | Affordable SEO & Digital Marketing Services";
const description =
  "Meelu helps businesses get online with affordable websites, local SEO, Google Business Profile management and social media services. We serve businesses in Sangli, Kolhapur and beyond.";
const pageUrl = `${site.url}/agency`;

export const metadata: Metadata = {
  title: { absolute: title },
  description,
  alternates: { canonical: pageUrl },
  openGraph: pageOpenGraph({ title, description, url: pageUrl, type: "website" }),
  twitter: { card: "summary_large_image", title, description },
};

const mailto = (subject: string) =>
  `mailto:${site.email}?subject=${encodeURIComponent(subject)}`;

const problems = [
  {
    icon: Globe,
    title: "No professional website",
    body: "Without a website, customers have no easy way to learn about your business and what you offer.",
  },
  {
    icon: Search,
    title: "Poor Google visibility",
    body: "Customers search Google for what you sell, but your business may not show up in the results.",
  },
  {
    icon: Megaphone,
    title: "Inconsistent social media",
    body: "Your accounts are rarely updated, so your business looks less professional online than it really is.",
  },
  {
    icon: Star,
    title: "No review strategy",
    body: "Without a plan for reviews, you miss the chance to build trust through what real customers say.",
  },
];

const services: { icon: LucideIcon; title: string; points: string[] }[] = [
  {
    icon: Globe,
    title: "Business Website",
    points: [
      "A professional website that works well on phones.",
      "A clear explanation of each of your services.",
      "Contact forms and WhatsApp, if you need them.",
      "Basic technical and on-page SEO.",
    ],
  },
  {
    icon: Store,
    title: "Google Business Profile",
    points: [
      "We set up your profile and improve it.",
      "We add your business details, categories, services and photos.",
      "We post regular updates to your profile.",
      "We watch how your profile performs.",
    ],
  },
  {
    icon: MapPin,
    title: "Local SEO",
    points: [
      "We research what people search for locally.",
      "We improve your website for the right searches.",
      "We suggest pages for your locations and services.",
      "We check how visible your competitors are.",
      "We track how you do in local search.",
    ],
  },
  {
    icon: Megaphone,
    title: "Social Media Management",
    points: [
      "We plan what to post.",
      "We create and publish the posts.",
      "We share regular updates about your business.",
      "We show you each month which posts did well.",
    ],
  },
  {
    icon: Star,
    title: "Review Management",
    points: [
      "Links and QR codes that make reviews easy to leave.",
      "We help customers leave genuine reviews.",
      "We keep an eye on new reviews.",
      "We help you write professional replies.",
    ],
  },
  {
    icon: SearchCheck,
    title: "SEO Audits and Monitoring",
    points: [
      "We run technical audits of your website.",
      "We find the SEO problems on your site.",
      "We sort the fixes by what matters most.",
      "We keep monitoring your site and report back.",
    ],
  },
];

const reasons = [
  {
    icon: Bot,
    title: "AI-powered workflows",
    body: "Our own AI handles the repetitive marketing tasks, which lets us work much faster.",
  },
  {
    icon: IndianRupee,
    title: "Affordable pricing",
    body: "Our technology keeps our costs low, so even small businesses can afford our services.",
  },
  {
    icon: UserCheck,
    title: "Human expertise",
    body: "Our team checks every piece of work, so the quality stays high while you grow online.",
  },
];

const steps = [
  {
    title: "Tell us about your business",
    body: "We start by learning about your business, what you offer and what you want to achieve.",
  },
  {
    title: "We audit your online presence",
    body: "We look for gaps in your website, your Google profile and your marketing.",
  },
  {
    title: "We build your presence",
    body: "We build what your business is missing and improve what is already there.",
  },
  {
    title: "We manage and improve",
    body: "We keep working to help people find you online, and we share our progress with you.",
  },
];

const plans = [
  {
    name: "Starter",
    price: "₹1,999",
    lead: null,
    features: [
      "Google Business Profile management.",
      "Google profile optimization.",
      "Review collection link and QR code.",
      "4 social media posts per month.",
      "2 Google Business Profile updates per month.",
      "Basic local SEO recommendations.",
      "Monthly activity summary.",
    ],
    extra: null,
    popular: false,
  },
  {
    name: "Growth",
    price: "₹2,999",
    lead: "Everything in Starter, plus:",
    features: [
      "Professional website of up to 5 pages.",
      "Website hosting and maintenance.",
      "8 social media posts per month.",
      "Local keyword research.",
      "Website SEO optimization.",
      "Competitor presence analysis.",
      "Monthly SEO and performance report.",
    ],
    extra: "One-time website setup fee: ₹2,999.",
    popular: true,
  },
  {
    name: "Business",
    price: "₹4,999",
    lead: "Everything in Growth, plus:",
    features: [
      "Website of up to 10 pages.",
      "Dedicated product and service landing pages.",
      "12 social media posts per month.",
      "Advanced local SEO.",
      "Product and service keyword targeting.",
      "Lead generation forms.",
      "WhatsApp integration.",
      "Monthly strategy meeting.",
    ],
    extra: "One-time onboarding included.",
    popular: false,
  },
];

const faqs = [
  {
    q: "Why should I choose Meelu?",
    a: "Meelu combines AI with a skilled team, so you get professional digital marketing at a price a small business can afford.",
  },
  {
    q: "I already have a website. Can you still help?",
    a: "Yes. We can audit your website and improve its SEO, and we can also help manage your Google Business Profile and social media.",
  },
  {
    q: "Can you manage my Google Business Profile?",
    a: "Yes. We improve your profile, publish updates and watch how it performs, and we also help you collect real reviews from your customers.",
  },
  {
    q: "Can you guarantee first-page Google rankings?",
    a: "No. Rankings depend on many things, such as your competition, your location and how Google ranks pages. We make steady improvements and report honestly, but we don't make promises no one can keep.",
  },
  {
    q: "Which locations do you serve?",
    a: "We are starting with Sangli and Kolhapur, but we also work with businesses in other places.",
  },
  {
    q: "How long does SEO take to show results?",
    a: "SEO takes time, and how long it takes depends on your website, your competition and where you stand online today. We track your progress and send you regular updates.",
  },
  {
    q: "Will I own my website and business accounts?",
    a: "Yes. You own and control your website, domain and business accounts.",
  },
];

const structuredData = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "ProfessionalService",
      "@id": `${pageUrl}#agency`,
      name: "Meelu Agency",
      url: pageUrl,
      email: site.email,
      description,
      areaServed: ["Sangli", "Kolhapur"].map((name) => ({ "@type": "City", name })),
      priceRange: "₹1,999 – ₹4,999 per month",
      makesOffer: plans.map((plan) => ({
        "@type": "Offer",
        name: `${plan.name} plan`,
        price: plan.price.replace(/[^\d]/g, ""),
        priceCurrency: "INR",
      })),
    },
    {
      "@type": "FAQPage",
      mainEntity: faqs.map((faq) => ({
        "@type": "Question",
        name: faq.q,
        acceptedAnswer: { "@type": "Answer", text: faq.a },
      })),
    },
  ],
};

const card =
  "rounded-2xl border border-edge bg-panel shadow-[0_12px_28px_-24px_rgba(31,45,61,0.45)] transition duration-300 hover:-translate-y-0.5 hover:border-edge2 hover:shadow-[0_24px_44px_-28px_rgba(31,45,61,0.5)] motion-reduce:transition-none motion-reduce:hover:translate-y-0";
const primaryButton =
  "inline-flex items-center justify-center gap-2 rounded-xl bg-accent px-5 py-3 text-sm font-medium text-white shadow-[0_10px_24px_-12px_rgba(37,99,235,0.7)] transition-colors hover:bg-accent-hi focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";
const secondaryButton =
  "inline-flex items-center justify-center gap-2 rounded-xl border border-edge2 bg-panel px-5 py-3 text-sm font-medium text-ink transition-colors hover:bg-panel2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";

function Eyebrow({ children }: { children: React.ReactNode }) {
  return (
    <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-accent">{children}</p>
  );
}

function SectionHeading({
  id,
  eyebrow,
  title,
  children,
}: {
  id: string;
  eyebrow: string;
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="mx-auto max-w-2xl text-center">
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2
        id={id}
        className="mt-3 font-display text-3xl leading-tight tracking-tight text-ink text-balance sm:text-4xl"
      >
        {title}
      </h2>
      {children && <p className="mt-4 text-base text-sub text-pretty sm:text-lg">{children}</p>}
    </div>
  );
}

function IconBadge({ icon: Icon }: { icon: LucideIcon }) {
  return (
    <span className="inline-flex size-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
      <Icon className="size-5" aria-hidden />
    </span>
  );
}

function PresenceIllustration() {
  return (
    <div aria-hidden className="relative mx-auto w-full max-w-md select-none lg:max-w-none">
      <div className="absolute -inset-6 rounded-[2rem] bg-[radial-gradient(60%_60%_at_50%_40%,var(--color-accent-soft),transparent_75%)]" />
      <div className="agency-float relative overflow-hidden rounded-2xl border border-edge bg-panel shadow-[0_32px_64px_-36px_rgba(31,45,61,0.45)]">
        <div className="flex items-center gap-1.5 border-b border-edge bg-panel2 px-3 py-2">
          <span className="size-2 rounded-full bg-edge2" />
          <span className="size-2 rounded-full bg-edge2" />
          <span className="size-2 rounded-full bg-edge2" />
          <span className="ml-2 truncate rounded-md bg-panel px-2 py-0.5 font-mono text-[10px] text-faint">
            sharmasweets.in
          </span>
        </div>
        <div className="space-y-3 p-4">
          <div className="h-16 rounded-xl bg-[linear-gradient(120deg,#2563eb22,#15803d1f)] p-3">
            <div className="h-2.5 w-28 rounded bg-ink/70" />
            <div className="mt-2 h-2 w-40 rounded bg-sub/40" />
          </div>
          <div className="grid grid-cols-3 gap-2">
            {[0, 1, 2].map((i) => (
              <div key={i} className="rounded-lg border border-edge p-2">
                <div className="h-8 rounded bg-panel2" />
                <div className="mt-1.5 h-1.5 w-10 rounded bg-sub/40" />
              </div>
            ))}
          </div>
          <div className="flex items-center gap-2 rounded-lg bg-[#25d366]/10 px-2.5 py-1.5 text-[11px] font-medium text-good">
            <MessageCircle className="size-3.5" />
            Chat on WhatsApp
          </div>
        </div>
      </div>

      <div className="agency-float-slow absolute -left-4 top-[58%] w-60 rounded-2xl border border-edge bg-panel p-3 shadow-[0_24px_48px_-28px_rgba(31,45,61,0.5)] sm:-left-10">
        <div className="flex items-center gap-2 rounded-full border border-edge px-3 py-1.5 text-[11px] text-sub">
          <Search className="size-3.5 text-faint" />
          sweets shop near me
        </div>
        <div className="mt-2.5 flex items-start gap-2">
          <MapPin className="mt-0.5 size-4 shrink-0 text-bad" />
          <div className="min-w-0">
            <p className="truncate text-[12px] font-semibold text-ink">Sharma Sweets · Sangli</p>
            <p className="flex items-center gap-1 text-[11px] text-sub">
              4.8
              <span className="flex text-warn">
                {[0, 1, 2, 3, 4].map((i) => (
                  <Star key={i} className="size-3 fill-current" />
                ))}
              </span>
              (126)
            </p>
          </div>
        </div>
      </div>

      <div className="agency-float absolute -right-3 -top-5 w-48 rounded-2xl border border-edge bg-panel p-3 shadow-[0_24px_48px_-28px_rgba(31,45,61,0.5)] sm:-right-8">
        <div className="flex items-center gap-1 text-warn">
          {[0, 1, 2, 3, 4].map((i) => (
            <Star key={i} className="size-3.5 fill-current" />
          ))}
        </div>
        <p className="mt-1.5 text-[11px] leading-snug text-sub">
          &ldquo;Fresh every morning. Best modak in town!&rdquo;
        </p>
        <p className="mt-1 flex items-center gap-1 text-[10px] text-faint">
          <BadgeCheck className="size-3 text-accent" /> Google review
        </p>
      </div>

      <div className="agency-float-slow absolute -bottom-6 right-2 w-44 rounded-2xl border border-edge bg-panel p-3 shadow-[0_24px_48px_-28px_rgba(31,45,61,0.5)] sm:-right-6">
        <div className="flex items-center gap-2">
          <span className="size-6 rounded-full bg-[linear-gradient(135deg,#f97316,#db2777)]" />
          <div className="h-1.5 w-16 rounded bg-sub/40" />
        </div>
        <div className="mt-2 h-14 rounded-lg bg-[linear-gradient(135deg,#fde68a,#fca5a5)]" />
        <div className="mt-2 flex items-center gap-3 text-[10px] text-sub">
          <span className="flex items-center gap-1">
            <Heart className="size-3 fill-bad text-bad" /> 248
          </span>
          <span className="flex items-center gap-1">
            <ChartLine className="size-3 text-good" /> +32%
          </span>
        </div>
      </div>
    </div>
  );
}

export default function AgencyPage() {
  return (
    <div className="overflow-x-clip">
      <style>{`
        @keyframes agency-float { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-6px) } }
        .agency-float { animation: agency-float 6s ease-in-out infinite }
        .agency-float-slow { animation: agency-float 8s ease-in-out -2s infinite }
        @media (prefers-reduced-motion: reduce) { .agency-float, .agency-float-slow { animation: none } }
      `}</style>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData) }}
      />

      <section aria-labelledby="agency-hero" className="relative overflow-hidden border-b border-edge">
        <div aria-hidden className="grain absolute inset-0" />
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(55% 50% at 20% 0%, var(--color-accent-soft), transparent 72%)",
          }}
        />
        <div className="relative mx-auto grid w-full max-w-6xl items-center gap-16 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-[1.1fr_1fr]">
          <div>
            <Eyebrow>AI-powered digital growth for businesses</Eyebrow>
            <h1
              id="agency-hero"
              className="mt-4 font-display text-4xl leading-[1.08] tracking-tight text-ink text-balance sm:text-5xl lg:text-6xl"
            >
              Your business deserves to be found online.
            </h1>
            <p className="mt-6 max-w-xl text-base text-sub text-pretty sm:text-lg">
              We help your business look professional online and show up when customers search on
              Google. We also help you collect real reviews and keep your social media active.
            </p>
            <p className="mt-3 max-w-xl text-base text-sub text-pretty sm:text-lg">
              Meelu combines AI with a skilled team, which makes professional digital marketing
              easier to get and cheaper.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <a href="#contact" className={primaryButton}>
                Get in Touch <ArrowRight className="size-4" aria-hidden />
              </a>
              <a href="#services" className={secondaryButton}>
                Explore Our Services
              </a>
            </div>
          </div>
          <PresenceIllustration />
        </div>
      </section>

      <section aria-labelledby="agency-problem" className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
        <SectionHeading
          id="agency-problem"
          eyebrow="The problem"
          title="Good businesses shouldn't stay hidden online."
        />
        <ul className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {problems.map((problem) => (
            <li key={problem.title} className={`${card} p-6`}>
              <span className="inline-flex size-10 items-center justify-center rounded-xl bg-bad/10 text-bad">
                <problem.icon className="size-5" aria-hidden />
              </span>
              <h3 className="mt-4 font-semibold text-ink">{problem.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-sub">{problem.body}</p>
            </li>
          ))}
        </ul>
        <p className="mx-auto mt-12 max-w-2xl text-center font-display text-xl text-ink text-balance sm:text-2xl">
          You don&apos;t need an expensive marketing team to grow online.
        </p>
      </section>

      <section
        id="services"
        aria-labelledby="agency-services"
        className="scroll-mt-16 border-y border-edge bg-panel2/50"
      >
        <div className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
          <SectionHeading id="agency-services" eyebrow="Services" title="Everything you need to grow online." />
          <ul className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {services.map((service) => (
              <li key={service.title} className={`${card} group p-6`}>
                <div className="flex items-center gap-3">
                  <IconBadge icon={service.icon} />
                  <h3 className="font-semibold text-ink">{service.title}</h3>
                </div>
                <ul className="mt-5 space-y-2.5">
                  {service.points.map((point) => (
                    <li key={point} className="flex gap-2.5 text-sm leading-relaxed text-sub">
                      <Check className="mt-0.5 size-4 shrink-0 text-good" aria-hidden />
                      {point}
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section aria-labelledby="agency-why" className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
        <SectionHeading
          id="agency-why"
          eyebrow="Why Meelu?"
          title="Professional digital marketing shouldn't be expensive."
        />
        <ul className="mt-12 grid gap-4 md:grid-cols-3">
          {reasons.map((reason) => (
            <li key={reason.title} className={`${card} p-7`}>
              <IconBadge icon={reason.icon} />
              <h3 className="mt-5 text-lg font-semibold text-ink">{reason.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-sub">{reason.body}</p>
            </li>
          ))}
        </ul>
        <p className="mx-auto mt-12 max-w-2xl text-center font-display text-xl text-ink text-balance sm:text-2xl">
          Technology makes our work fast, and our team gives your business the attention it
          deserves.
        </p>
      </section>

      <section aria-labelledby="agency-how" className="border-y border-edge bg-panel2/50">
        <div className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
          <SectionHeading
            id="agency-how"
            eyebrow="How it works"
            title="A simple way to grow your online presence."
          />
          <ol className="relative mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((step, index) => (
              <li key={step.title} className={`${card} p-6`}>
                <span className="font-mono text-xs text-accent">
                  Step {String(index + 1).padStart(2, "0")}
                </span>
                <h3 className="mt-3 font-semibold text-ink">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-sub">{step.body}</p>
              </li>
            ))}
          </ol>
          <div className="mt-10 flex justify-center">
            <a href="#contact" className={primaryButton}>
              Get in Touch <ArrowRight className="size-4" aria-hidden />
            </a>
          </div>
        </div>
      </section>

      <section
        id="pricing"
        aria-labelledby="agency-pricing"
        className="mx-auto w-full max-w-6xl scroll-mt-16 px-4 py-20 sm:px-6 sm:py-24"
      >
        <SectionHeading
          id="agency-pricing"
          eyebrow="Pricing"
          title="Simple pricing. No expensive agency retainers."
        >
          Affordable monthly plans for businesses that want to grow online.
        </SectionHeading>
        <ul className="mt-12 grid items-stretch gap-5 lg:grid-cols-3">
          {plans.map((plan) => (
            <li
              key={plan.name}
              className={`${card} relative flex flex-col p-7 ${plan.popular ? "border-accent ring-1 ring-accent hover:border-accent lg:-translate-y-2 lg:hover:-translate-y-2.5" : ""}`}
            >
              {plan.popular && (
                <span className="absolute -top-3 left-7 rounded-full bg-accent px-3 py-1 text-[11px] font-medium text-white">
                  Most Popular
                </span>
              )}
              <h3 className="text-lg font-semibold text-ink">{plan.name}</h3>
              <p className="mt-3 flex items-baseline gap-1">
                <span className="font-display text-4xl font-semibold tracking-tight text-ink">
                  {plan.price}
                </span>
                <span className="text-sm text-sub">/month</span>
              </p>
              {plan.lead && <p className="mt-5 text-sm font-medium text-ink">{plan.lead}</p>}
              <ul className={`${plan.lead ? "mt-3" : "mt-5"} flex-1 space-y-2.5`}>
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-2.5 text-sm leading-relaxed text-sub">
                    <Check className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden />
                    {feature}
                  </li>
                ))}
              </ul>
              {plan.extra && (
                <p className="mt-5 rounded-lg bg-panel2 px-3 py-2 text-xs text-sub">{plan.extra}</p>
              )}
              <a
                href={mailto(`Meelu Agency: ${plan.name} plan`)}
                className={`mt-6 w-full ${plan.popular ? primaryButton : secondaryButton}`}
                aria-label={`Email us about the ${plan.name} plan`}
              >
                <Mail className="size-4" aria-hidden /> Choose {plan.name}
              </a>
            </li>
          ))}
        </ul>
        <p className="mx-auto mt-10 max-w-3xl text-center text-sm text-sub text-pretty">
          Domain names, ad budgets, professional photos and video, and large custom builds are
          charged separately. Prices don&apos;t include GST, which is added where it applies.
        </p>
      </section>

      <section aria-labelledby="agency-faq" className="border-y border-edge bg-panel2/50">
        <div className="mx-auto w-full max-w-3xl px-4 py-20 sm:px-6 sm:py-24">
          <SectionHeading id="agency-faq" eyebrow="FAQs" title="Questions businesses ask us." />
          <div className="mt-10 divide-y divide-edge overflow-hidden rounded-2xl border border-edge bg-panel">
            {faqs.map((faq) => (
              <details key={faq.q} className="group">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-6 py-5 text-left font-medium text-ink transition-colors hover:bg-panel2/60 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-accent [&::-webkit-details-marker]:hidden">
                  <h3>{faq.q}</h3>
                  <ChevronDown
                    className="size-4 shrink-0 text-faint transition-transform duration-200 group-open:rotate-180"
                    aria-hidden
                  />
                </summary>
                <p className="px-6 pb-5 text-sm leading-relaxed text-sub">{faq.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section id="contact" aria-labelledby="agency-contact" className="scroll-mt-16 px-4 py-20 sm:px-6 sm:py-24">
        <div className="relative mx-auto w-full max-w-5xl overflow-hidden rounded-3xl bg-ink px-6 py-16 text-center sm:px-12">
          <div
            aria-hidden
            className="absolute inset-0"
            style={{
              background:
                "radial-gradient(60% 80% at 50% 0%, rgba(37,99,235,0.45), transparent 70%)",
            }}
          />
          <div className="relative">
            <h2
              id="agency-contact"
              className="font-display text-3xl leading-tight tracking-tight text-white text-balance sm:text-5xl"
            >
              Let&apos;s get your business noticed.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-base text-white/75 text-pretty sm:text-lg">
              Grow online with affordable digital marketing from Meelu, where our AI and our team
              do the work together.
            </p>
            <a
              href={`mailto:${site.email}`}
              className="mt-8 inline-flex items-center justify-center gap-2 rounded-xl bg-white px-6 py-3.5 text-sm font-medium text-ink transition hover:bg-white/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              <Mail className="size-4" aria-hidden /> Email Us at {site.email}
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
