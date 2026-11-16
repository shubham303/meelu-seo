import type { Metadata } from "next";
import {
  ArrowRight,
  Bookmark,
  ChartColumn,
  Check,
  CircleCheck,
  Globe,
  Laptop,
  Mail,
  MessageCircle,
  MapPin,
  Megaphone,
  Navigation,
  Phone,
  Play,
  Search,
  SearchCheck,
  Settings,
  Star,
  Store,
  TrendingUp,
  Wallet,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const title = "Meelu Agency | Local SEO and Google Maps for Local Businesses";
const description =
  "Meelu helps local businesses show up on Google Search and Maps. We improve your Google Business Profile, help you collect reviews and watch your competitors. We serve businesses in Sangli, Kolhapur and beyond.";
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

const checkHref = mailto("Free visibility check");

const whatsappNumber = "+91 92844 08873";
const whatsappHref = `https://wa.me/919284408873?text=${encodeURIComponent("Hi Meelu, I would like a free visibility check for my business.")}`;

const promises = [
  "Improve your Google Business Profile",
  "Get more customer reviews",
  "Stand out from local competitors",
  "Get found by more customers in your city",
];

const features: { icon: LucideIcon; title: string; body: string }[] = [
  {
    icon: Store,
    title: "Profile optimisation",
    body: "We keep your business details, services, photos and updates complete and accurate.",
  },
  {
    icon: Star,
    title: "Reviews and reputation",
    body: "We help you get more genuine reviews and reply to customers professionally.",
  },
  {
    icon: ChartColumn,
    title: "Competitor monitoring",
    body: "We watch how nearby businesses perform and find chances for you to get ahead.",
  },
  {
    icon: MapPin,
    title: "Local discovery",
    body: "We help you show up for the searches people make in your city and nearby areas.",
  },
];

const extras: { icon: LucideIcon; label: string }[] = [
  { icon: Globe, label: "A business website that works on phones" },
  { icon: Megaphone, label: "Regular social media posts" },
  { icon: SearchCheck, label: "SEO audits of your website" },
];

const exampleResults = [
  { name: "Profile views", change: "+38%", note: "People who saw your profile on Search and Maps" },
  { name: "Direction requests", change: "+24%", note: "People who asked Google for the way to you" },
  { name: "Calls from Maps", change: "+17%", note: "People who called you from your profile" },
];

const steps: { icon: LucideIcon; title: string; body: string }[] = [
  {
    icon: Laptop,
    title: "Share your business",
    body: "Tell us about your business and give us access to your Google profile.",
  },
  {
    icon: Search,
    title: "We check and plan",
    body: "We look at how visible you are today, your reviews and your competitors.",
  },
  {
    icon: Settings,
    title: "We improve your profile",
    body: "We complete your listing, post updates and help you collect reviews.",
  },
  {
    icon: TrendingUp,
    title: "You get more customers",
    body: "More people find you, call you and visit your business.",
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

const structuredData = {
  "@context": "https://schema.org",
  "@type": "ProfessionalService",
  "@id": `${pageUrl}#agency`,
  name: "Meelu Agency",
  url: pageUrl,
  email: site.email,
  telephone: "+919284408873",
  description,
  areaServed: ["Sangli", "Kolhapur"].map((name) => ({ "@type": "City", name })),
  priceRange: "₹1,999 – ₹4,999 per month",
  makesOffer: plans.map((plan) => ({
    "@type": "Offer",
    name: `${plan.name} plan`,
    price: plan.price.replace(/[^\d]/g, ""),
    priceCurrency: "INR",
  })),
};

const card =
  "rounded-2xl border border-edge bg-panel shadow-[0_12px_28px_-24px_rgba(31,45,61,0.45)] transition duration-300 hover:-translate-y-0.5 hover:border-edge2 hover:shadow-[0_24px_44px_-28px_rgba(31,45,61,0.5)] motion-reduce:transition-none motion-reduce:hover:translate-y-0";
const primaryButton =
  "inline-flex items-center justify-center gap-2 rounded-xl bg-accent px-5 py-3 text-sm font-semibold text-white shadow-[0_10px_24px_-12px_rgba(79,70,229,0.8)] transition-colors hover:bg-accent-hi focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";
const secondaryButton =
  "inline-flex items-center justify-center gap-2 rounded-xl border border-edge2 bg-panel px-5 py-3 text-sm font-medium text-ink transition-colors hover:bg-panel2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";
const darkOutlineButton =
  "inline-flex items-center justify-center gap-2 rounded-xl border border-white/40 px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white";

function Stars({ size = "size-3" }: { size?: string }) {
  return (
    <span className="flex text-[#f59e0b]">
      {[0, 1, 2, 3, 4].map((i) => (
        <Star key={i} className={`${size} fill-current`} />
      ))}
    </span>
  );
}

function Pin({ className }: { className: string }) {
  return (
    <span className={`absolute ${className}`}>
      <MapPin className="size-5 fill-bad text-white drop-shadow" />
    </span>
  );
}

const listings = [
  { name: "Sharma Sweets", rating: "4.8", count: "126", kind: "Sweet shop · Sangli", tint: "from-accent/30 to-accent/10" },
  { name: "Kulkarni Bakers", rating: "4.6", count: "318", kind: "Bakery · Miraj Road", tint: "from-[#f59e0b]/30 to-[#f59e0b]/10" },
  { name: "Annapurna Mithai", rating: "4.5", count: "89", kind: "Sweet shop · Vishrambag", tint: "from-good/30 to-good/10" },
];

function MapsPhone() {
  return (
    <div className="agency-float relative w-[260px] shrink-0 rounded-[2.2rem] border-[6px] border-[#1e293b] bg-panel shadow-[0_40px_80px_-30px_rgba(0,0,0,0.7)]">
      <div className="flex items-center justify-between px-5 pt-3 text-[10px] font-semibold text-ink">
        <span>10:24</span>
        <span className="h-3.5 w-3.5 rounded-full bg-ink" />
        <span className="flex gap-0.5">
          <span className="h-2 w-1 rounded-sm bg-ink" />
          <span className="h-2 w-1 rounded-sm bg-ink" />
          <span className="h-2 w-3 rounded-sm bg-ink" />
        </span>
      </div>
      <div className="mx-3 mt-3 flex items-center gap-2 rounded-full border border-edge px-3 py-2 text-[12px] text-ink shadow-sm">
        <Search className="size-3.5 text-faint" />
        sweets shop in Sangli
      </div>
      <div className="mt-2 flex gap-5 border-b border-edge px-5 text-[11px] text-sub">
        <span className="pb-1.5">All</span>
        <span className="border-b-2 border-accent pb-1.5 font-semibold text-accent">Maps</span>
        <span className="pb-1.5">Nearby</span>
      </div>
      <div className="relative h-32 overflow-hidden bg-[#eef2f7]">
        <div className="absolute inset-0 bg-[linear-gradient(90deg,transparent_47%,#ffffff_47%,#ffffff_53%,transparent_53%),linear-gradient(0deg,transparent_45%,#ffffff_45%,#ffffff_52%,transparent_52%)] bg-[length:90px_70px]" />
        <div className="absolute -right-6 top-6 h-40 w-16 rotate-12 rounded-full bg-[#bfdbfe]/70" />
        <div className="absolute left-4 top-14 h-10 w-16 rounded-lg bg-[#bbf7d0]/70" />
        <Pin className="left-10 top-8" />
        <Pin className="left-24 top-3" />
        <Pin className="right-10 top-10" />
        <span className="absolute left-[4.5rem] top-[3.4rem] rounded-md bg-panel px-1.5 py-0.5 text-[10px] font-semibold text-ink shadow">
          Sharma Sweets
        </span>
        <span className="absolute left-[7.5rem] top-[5.6rem] size-2.5 rounded-full border-2 border-white bg-accent shadow" />
      </div>
      <ul className="divide-y divide-edge pb-3">
        {listings.map((l) => (
          <li key={l.name} className="flex items-center gap-2.5 px-3 py-2">
            <span className={`flex size-10 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br ${l.tint}`}>
              <Store className="size-4 text-ink/60" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-[11px] font-semibold text-ink">{l.name}</span>
              <span className="flex items-center gap-1 text-[10px] text-sub">
                {l.rating} <Star className="size-2.5 fill-[#f59e0b] text-[#f59e0b]" /> ({l.count})
              </span>
              <span className="block truncate text-[10px] text-faint">{l.kind}</span>
            </span>
            <Phone className="size-3.5 text-good" />
            <Navigation className="size-3.5 text-accent" />
          </li>
        ))}
      </ul>
    </div>
  );
}

function ProfileCard() {
  return (
    <div className="agency-float-slow w-[300px] shrink-0 rounded-2xl bg-panel p-3 shadow-[0_40px_80px_-30px_rgba(0,0,0,0.7)]">
      <div className="relative flex h-32 items-center justify-center overflow-hidden rounded-xl bg-[linear-gradient(135deg,#e0e7ff,#fef3c7)]">
        <Store className="size-12 text-accent/70" />
        <span className="absolute bottom-2 right-3 font-display text-sm font-bold text-ink/70">Sharma Sweets</span>
      </div>
      <p className="mt-3 font-display text-xl font-bold text-ink">Sharma Sweets</p>
      <p className="mt-1 flex items-center gap-1.5 text-[12px] text-sub">
        <span className="font-semibold text-ink">4.8</span>
        <Stars />
        (126 reviews)
      </p>
      <p className="mt-0.5 text-[12px] text-sub">Sweet shop · Sangli</p>
      <div className="mt-3 grid grid-cols-3 gap-1.5">
        {[
          { icon: Phone, label: "Call" },
          { icon: Navigation, label: "Directions" },
          { icon: Bookmark, label: "Save" },
        ].map(({ icon: Icon, label }) => (
          <span
            key={label}
            className="flex items-center justify-center gap-1 rounded-full border border-edge py-1.5 text-[11px] font-medium text-accent"
          >
            <Icon className="size-3" /> {label}
          </span>
        ))}
      </div>
      <div className="mt-3 flex justify-between border-b border-edge px-1 text-[11px] text-sub">
        <span className="border-b-2 border-accent pb-1.5 font-semibold text-accent">Overview</span>
        <span>Reviews</span>
        <span>Photos</span>
        <span>Updates</span>
      </div>
      <div className="mt-2.5 grid grid-cols-3 gap-1.5">
        {["from-accent/25 to-accent/5", "from-[#f59e0b]/25 to-[#f59e0b]/5", "from-good/25 to-good/5"].map(
          (tint) => (
            <span key={tint} className={`h-14 rounded-lg bg-gradient-to-br ${tint}`} />
          ),
        )}
      </div>
    </div>
  );
}

function Storefront() {
  return (
    <div aria-hidden className="relative h-40 w-56 shrink-0">
      <MapPin className="agency-float absolute left-1/2 top-0 size-12 -translate-x-1/2 fill-good text-white drop-shadow-lg" />
      <div className="absolute bottom-0 left-4 right-4 h-24 rounded-t-lg bg-white">
        <div className="absolute -top-3 left-[-6px] right-[-6px] h-6 rounded-md bg-[repeating-linear-gradient(90deg,var(--color-accent)_0_16px,#ffffff_16px_32px)] shadow" />
        <div className="absolute bottom-0 left-4 h-14 w-12 rounded-t-md bg-[#bfdbfe]" />
        <div className="absolute bottom-4 right-4 h-10 w-20 rounded-md bg-[#e0e7ff]" />
      </div>
      <span className="absolute bottom-0 left-0 h-12 w-6 rounded-full bg-good/70" />
      <span className="absolute bottom-0 right-0 h-16 w-7 rounded-full bg-good/60" />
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

      <section aria-labelledby="agency-hero" className="relative overflow-hidden rounded-b-[2.5rem] bg-ink">
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(50% 60% at 15% 10%, rgba(79,70,229,0.45), transparent 70%), radial-gradient(40% 50% at 90% 80%, rgba(79,70,229,0.25), transparent 70%)",
          }}
        />
        <div className="relative mx-auto grid w-full max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 sm:py-20 lg:grid-cols-[1fr_1.05fr]">
          <div>
            <span className="inline-flex rounded-full bg-accent-soft px-3 py-1 text-xs font-semibold text-accent-hi">
              For local businesses
            </span>
            <h1
              id="agency-hero"
              className="mt-5 font-display text-4xl font-bold leading-[1.05] tracking-tight text-white text-balance sm:text-5xl lg:text-[3.4rem]"
            >
              Get your business noticed on <span className="text-[#a5b4fc]">Search and Maps</span>
            </h1>
            <p className="mt-5 max-w-xl text-base text-white/80 text-pretty sm:text-lg">
              We help your business show up when customers nearby search for what you offer.
            </p>
            <ul className="mt-6 space-y-2.5">
              {promises.map((p) => (
                <li key={p} className="flex items-center gap-3 text-[15px] text-white/90">
                  <CircleCheck className="size-5 shrink-0 fill-good text-ink" aria-hidden />
                  {p}
                </li>
              ))}
            </ul>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <a href={checkHref} className={primaryButton}>
                Get a free visibility check <ArrowRight className="size-4" aria-hidden />
              </a>
              <a href="#how" className={darkOutlineButton}>
                <Play className="size-4 fill-current" aria-hidden /> See how it works
              </a>
            </div>
            <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-white/70">
              <span className="flex items-center gap-2">
                <CircleCheck className="size-4" aria-hidden /> No technical knowledge needed
              </span>
              <span className="flex items-center gap-2">
                <Wallet className="size-4" aria-hidden /> Plans from ₹1,999 a month
              </span>
              <a
                href={whatsappHref}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 font-medium text-white hover:underline"
              >
                <MessageCircle className="size-4 text-[#25d366]" aria-hidden /> WhatsApp {whatsappNumber}
              </a>
            </div>
          </div>
          <div aria-hidden className="flex select-none items-end justify-center gap-4 lg:justify-start">
            <MapsPhone />
            <div className="hidden sm:block">
              <ProfileCard />
            </div>
          </div>
        </div>
      </section>

      <section aria-labelledby="agency-features" className="mx-auto w-full max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2
            id="agency-features"
            className="font-display text-3xl font-bold leading-tight tracking-tight text-ink text-balance sm:text-4xl"
          >
            Everything you need to grow your local business
          </h2>
          <p className="mt-3 text-base text-sub text-pretty sm:text-lg">
            We take care of your Google presence, so more people in your area can find and choose
            your business.
          </p>
        </div>
        <ul className="mt-12 grid gap-8 sm:grid-cols-2 lg:grid-cols-4 lg:gap-0 lg:divide-x lg:divide-edge">
          {features.map((f) => (
            <li key={f.title} className="lg:px-6 lg:first:pl-0 lg:last:pr-0">
              <span className="inline-flex size-12 items-center justify-center rounded-xl bg-accent-soft text-accent">
                <f.icon className="size-6" aria-hidden />
              </span>
              <h3 className="mt-4 text-lg font-bold text-ink">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-sub">{f.body}</p>
            </li>
          ))}
        </ul>
        <div className="mt-12 flex flex-wrap items-center justify-center gap-3">
          <span className="text-sm font-medium text-ink">Also included in our plans:</span>
          {extras.map((e) => (
            <span
              key={e.label}
              className="inline-flex items-center gap-2 rounded-full border border-edge bg-panel px-3.5 py-1.5 text-sm text-sub"
            >
              <e.icon className="size-4 text-accent" aria-hidden /> {e.label}
            </span>
          ))}
        </div>
      </section>

      <section aria-labelledby="agency-results" className="px-4 sm:px-6">
        <div className="mx-auto grid w-full max-w-6xl items-center gap-8 rounded-3xl bg-accent-soft px-6 py-10 sm:px-10 lg:grid-cols-[0.8fr_2fr]">
          <div>
            <h2
              id="agency-results"
              className="font-display text-3xl font-bold leading-tight tracking-tight text-ink text-balance"
            >
              See your progress every month
            </h2>
            <p className="mt-3 text-base text-sub text-pretty">
              Each month we show you how many people found your business on Search and Maps, and
              what they did next.
            </p>
          </div>
          <div>
            <ul className="grid gap-4 sm:grid-cols-3">
              {exampleResults.map((r) => (
                <li key={r.name} className={`${card} overflow-hidden`}>
                  <div className="flex h-20 items-center justify-center bg-[linear-gradient(135deg,#e0e7ff,#f8fafc)]">
                    <TrendingUp className="size-8 text-accent/60" aria-hidden />
                  </div>
                  <div className="p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-ink">{r.name}</span>
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-good/10 px-2 py-0.5 text-xs font-bold text-good">
                        ↑ {r.change}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-sub">{r.note}</p>
                  </div>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-faint">
              An example of the numbers in a monthly report, not the result of a real client.
            </p>
          </div>
        </div>
      </section>

      <section
        id="how"
        aria-labelledby="agency-how"
        className="mx-auto grid w-full max-w-6xl scroll-mt-16 items-start gap-10 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-[0.8fr_2fr]"
      >
        <div>
          <h2
            id="agency-how"
            className="font-display text-3xl font-bold leading-tight tracking-tight text-ink text-balance"
          >
            Getting started is easy
          </h2>
          <p className="mt-3 text-base text-sub text-pretty">
            We keep it simple, so you can focus on running your business.
          </p>
        </div>
        <ol className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map((s, i) => (
            <li key={s.title} className="relative">
              <div className="flex items-center gap-2.5">
                <span className="flex size-7 items-center justify-center rounded-full bg-accent text-sm font-bold text-white">
                  {i + 1}
                </span>
                <s.icon className="size-6 text-ink" aria-hidden />
              </div>
              {i < steps.length - 1 && (
                <ArrowRight className="absolute -right-6 top-1 hidden size-5 text-faint lg:block" aria-hidden />
              )}
              <h3 className="mt-4 font-bold text-ink">{s.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-sub">{s.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section
        id="pricing"
        aria-labelledby="agency-pricing"
        className="scroll-mt-16 border-y border-edge bg-panel2/50"
      >
        <div className="mx-auto w-full max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
          <div className="mx-auto max-w-2xl text-center">
            <h2
              id="agency-pricing"
              className="font-display text-3xl font-bold leading-tight tracking-tight text-ink text-balance sm:text-4xl"
            >
              Simple pricing. No expensive agency retainers.
            </h2>
            <p className="mt-3 text-base text-sub text-pretty sm:text-lg">
              Affordable monthly plans for businesses that want to grow online.
            </p>
          </div>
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
        </div>
      </section>

      <section id="contact" aria-labelledby="agency-contact" className="scroll-mt-16 px-4 py-16 sm:px-6 sm:py-20">
        <div className="relative mx-auto flex w-full max-w-6xl flex-col items-center gap-8 overflow-hidden rounded-3xl bg-ink px-6 py-10 sm:px-10 lg:flex-row lg:gap-12">
          <div
            aria-hidden
            className="absolute inset-0"
            style={{
              background: "radial-gradient(50% 90% at 20% 100%, rgba(79,70,229,0.4), transparent 70%)",
            }}
          />
          <div className="relative hidden lg:block">
            <Storefront />
          </div>
          <div className="relative flex-1 text-center lg:text-left">
            <h2
              id="agency-contact"
              className="font-display text-3xl font-bold leading-tight tracking-tight text-white text-balance sm:text-4xl"
            >
              Let&apos;s get more local customers to your business
            </h2>
            <p className="mt-3 max-w-xl text-base text-white/75 text-pretty sm:text-lg">
              Get a free visibility check and find out how your business appears on Search and
              Maps, and what you can improve.
            </p>
          </div>
          <div className="relative flex flex-col items-center gap-4 lg:items-end">
            <a href={checkHref} className={`${primaryButton} px-6 py-3.5 text-base`}>
              Get a free visibility check <ArrowRight className="size-4" aria-hidden />
            </a>
            <div className="flex flex-wrap justify-center gap-x-4 gap-y-1.5 text-xs text-white/75">
              {["Quick report", "Clear next steps", "No technical setup"].map((t) => (
                <span key={t} className="flex items-center gap-1.5">
                  <CircleCheck className="size-3.5" aria-hidden /> {t}
                </span>
              ))}
            </div>
            <a
              href={whatsappHref}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#25d366] px-6 py-3 text-sm font-semibold text-[#06301a] transition-colors hover:bg-[#1fbd5a] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              <MessageCircle className="size-4" aria-hidden /> Chat on WhatsApp {whatsappNumber}
            </a>
            <a href={`mailto:${site.email}`} className="text-xs text-white/60 underline-offset-2 hover:underline">
              Or email us at {site.email}
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
