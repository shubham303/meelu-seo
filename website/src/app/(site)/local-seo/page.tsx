import type { Metadata } from "next";
import {
  ArrowLeftRight,
  ClipboardCheck,
  Globe,
  Megaphone,
  MessageSquareReply,
  PenLine,
  PhoneCall,
  QrCode,
  Search,
  Tags,
} from "lucide-react";
import { LocalSeoDemo } from "@/components/feature/demos/local-seo";
import {
  ControlSection,
  FeatureBlocks,
  FeatureFaq,
  FeatureHero,
  FeatureSchema,
  FinalCta,
  HowItWorks,
  MockCard,
  PartOfMeelu,
  ProblemSection,
  Spotlight,
  TrustLine,
  featureMetadata,
} from "@/components/feature/sections";
import { site } from "@/lib/site";

export const metadata: Metadata = featureMetadata("local-seo");

const faqs = [
  {
    q: "What is local SEO?",
    a: "Local SEO helps nearby customers find your business on Google Maps and Google Search. It covers your Google Business Profile, your reviews and your website, and it works best when your details are correct and your profile stays active.",
  },
  {
    q: "What does Meelu check on my profile?",
    a: "Meelu checks how complete your profile is, including your categories, services, opening hours, photos and description. It also makes sure your name, address, phone, hours and services match your website and your social accounts.",
  },
  {
    q: "Can Meelu change my profile?",
    a: "It can, but only after you approve the change. You can edit your name, phone, website, address, hours, categories, services and description in Meelu, and it sends only the fields you changed. Google may review a change before it goes live.",
  },
  {
    q: "Does Meelu post review replies on its own?",
    a: "Only if you turn that on. By default, Meelu drafts each reply and waits for you to approve it. You can switch on automatic replies for a location, and then Meelu answers each new review without asking until you switch it off again.",
  },
  {
    q: "Does Meelu track my rank on a map grid?",
    a: "No. Meelu shows the search terms Google reports for your profile each month, along with calls, direction requests, profile views and website clicks. These are Google's own numbers, not estimates.",
  },
  {
    q: "Does Meelu list my business on other directories?",
    a: "No. Meelu works on your Google Business Profile, your website and your social accounts, and it does not copy your listing to other directories.",
  },
  {
    q: "Which Google account do I connect?",
    a: "Connect the Google account that manages your business, then pick the business that belongs to your website. Each website connects its own account, and the sign-in is handled by Composio, which stores the login.",
  },
];

function AuditVisual() {
  const findings = [
    { area: "Consistency", tone: "bg-[#fffbeb] text-warn", text: "The phone on Google differs from your contact page." },
    { area: "Categories", tone: "bg-accent-soft text-accent-hi", text: "Add “Wedding cake shop” as a secondary category." },
    { area: "Services", tone: "bg-[#fdf2f8] text-[#be185d]", text: "Custom cakes and catering are on your site, not on Google." },
    { area: "Posts", tone: "bg-panel2 text-sub", text: "Your last profile post is four months old." },
  ];
  return (
    <MockCard>
      <div className="mb-4 flex items-center justify-between gap-3">
        <b className="font-display text-lg">Profile suggestions</b>
        <span className="text-xs text-faint">weekly check</span>
      </div>
      <div className="flex flex-col gap-2.5">
        {findings.map((finding, i) => (
          <div
            key={finding.area}
            className={`rounded-xl border px-3.5 py-3 ${i === 0 ? "border-[#fcd34d] bg-[#fffdf5] shadow-[0_0_0_3px_#fef3c7]" : "border-edge bg-bg"}`}
          >
            <span className={`mb-1 inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold ${finding.tone}`}>{finding.area}</span>
            <p className="text-sm text-ink">{finding.text}</p>
            {i === 0 ? (
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-faint">
                <span>Google: 020 555 0142</span>
                <span>/contact: 020 555 0199</span>
              </div>
            ) : null}
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <span className="inline-flex min-h-[42px] items-center rounded-xl bg-accent px-5 font-semibold text-white">Fix now</span>
        <span className="inline-flex min-h-[42px] items-center rounded-xl border border-edge2 px-5 font-semibold">Discard</span>
      </div>
    </MockCard>
  );
}

function WebsiteVisual() {
  const ideas = [
    ["custom cakes near me", "Ideas"],
    ["wedding cake shop pune", "Ideas"],
    ["sourdough bread pune", "You rank #8"],
  ];
  return (
    <MockCard>
      <b className="mb-3 block font-display text-lg">Your site for local search</b>
      <div className="mb-4 flex flex-col gap-2 text-sm">
        <div className="flex items-center gap-2.5 rounded-xl border border-edge bg-bg px-3.5 py-2.5">
          <span className="flex size-[18px] flex-none items-center justify-center rounded-full bg-[#f59e0b] text-[10px] font-extrabold text-white">!</span>
          Local business markup is missing details
        </div>
        <div className="flex items-center gap-2.5 rounded-xl border border-edge bg-bg px-3.5 py-2.5">
          <span className="flex size-[18px] flex-none items-center justify-center rounded-full bg-[#10b981] text-[10px] font-extrabold text-white">✓</span>
          Home page links to a contact page
        </div>
      </div>
      <div className="mb-2 text-xs font-bold uppercase tracking-[.06em] text-faint">Local searches to target</div>
      <div className="flex flex-col gap-2">
        {ideas.map(([term, note]) => (
          <div key={term} className="flex items-center justify-between gap-3 rounded-xl border border-edge px-3.5 py-2.5 text-sm">
            <span className="truncate font-semibold">{term}</span>
            <span className="flex-none text-xs text-faint">{note}</span>
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <span className="inline-flex min-h-[42px] items-center rounded-xl bg-accent px-5 font-semibold text-white">Write a service page</span>
      </div>
    </MockCard>
  );
}

function ReviewListVisual() {
  const reviews = [
    { name: "Priya S.", text: "Fresh bread and kind staff.", state: "Draft ready", tone: "text-accent-hi bg-accent-soft" },
    { name: "Rahul M.", text: "Waited 20 minutes for a cake order.", state: "Draft ready", tone: "text-accent-hi bg-accent-soft" },
    { name: "Anna K.", text: "Best sourdough in town.", state: "Replied", tone: "text-good bg-[#ecfdf5]" },
  ];
  return (
    <MockCard>
      <div className="mb-4 flex items-center justify-between">
        <b className="font-display text-lg">Reviews</b>
        <span className="rounded-full bg-[#fef3c7] px-2.5 py-0.5 text-xs font-bold text-warn">2 need a reply</span>
      </div>
      <div className="flex flex-col gap-3">
        {reviews.map((review, i) => (
          <div key={review.name} className="rounded-xl border border-edge bg-bg p-3.5">
            <div className="mb-1 flex items-center gap-2 text-sm">
              <b>{review.name}</b>
              <span className="text-[#f59e0b]">{i === 1 ? "★★★" : "★★★★★"}</span>
              <span className={`ml-auto rounded-full px-2.5 py-0.5 text-xs font-semibold ${review.tone}`}>{review.state}</span>
            </div>
            <p className="text-sm text-sub">{review.text}</p>
            {i === 1 ? (
              <div className="mt-2.5 rounded-lg border-l-[3px] border-accent bg-white px-3 py-2 text-sm text-ink">
                We are sorry about the wait, Rahul. We now confirm a pickup time for every cake order.
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </MockCard>
  );
}

function QrVisual() {
  const size = 21;
  const cells: [number, number][] = [];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const finder = (x < 7 && y < 7) || (x >= size - 7 && y < 7) || (x < 7 && y >= size - 7);
      if (finder) continue;
      if ((x * 7 + y * 13 + x * y) % 5 < 2) cells.push([x, y]);
    }
  }
  const finders = [
    [0, 0],
    [size - 7, 0],
    [0, size - 7],
  ];
  return (
    <MockCard className="mx-auto max-w-[420px]">
      <div className="flex flex-col items-center text-center">
        <div className="mb-1 font-display text-xl font-bold">Loved your visit?</div>
        <p className="mb-5 text-sm text-sub">Scan to leave us a Google review.</p>
        <svg viewBox={`-1 -1 ${size + 2} ${size + 2}`} width="200" height="200" className="rounded-xl bg-white" aria-hidden>
          {cells.map(([x, y]) => (
            <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1" fill="#0f172a" />
          ))}
          {finders.map(([x, y]) => (
            <g key={`${x}-${y}`}>
              <rect x={x} y={y} width="7" height="7" fill="#0f172a" />
              <rect x={x + 1} y={y + 1} width="5" height="5" fill="#fff" />
              <rect x={x + 2} y={y + 2} width="3" height="3" fill="#4f46e5" />
            </g>
          ))}
        </svg>
        <div className="mt-5 flex gap-2">
          <span className="rounded-xl bg-accent px-4 py-2 text-sm font-semibold text-white">SVG for print</span>
          <span className="rounded-xl border border-edge2 px-4 py-2 text-sm font-semibold">PNG</span>
          <span className="rounded-xl border border-edge2 px-4 py-2 text-sm font-semibold">Copy link</span>
        </div>
      </div>
    </MockCard>
  );
}

export default function LocalSeoPage() {
  return (
    <div className="overflow-hidden bg-white text-ink">
      <FeatureSchema slug="local-seo" faqs={faqs} />
      <FeatureHero
        badge="Local SEO tool for Google Business Profile"
        title={
          <>
            Show up for customers <span className="text-accent">near you.</span>
          </>
        }
        lead={
          <p>
            Meelu checks your Google Business Profile against your website and your social accounts, and it drafts
            your review replies and profile posts. It also helps get your website ready for local search, and nothing goes to
            Google until you approve it.
          </p>
        }
        points={[
          "Your profile, reviews, posts and website in one place",
          "A weekly profile check that shows its proof",
          "You choose what Meelu sends to Google",
        ]}
        demo={<LocalSeoDemo />}
      />
      <TrustLine
        apps={[
          { name: "Business Profile", icon: "googlemaps" },
          { name: "Search Console", icon: "googlesearchconsole" },
          { name: "Google Analytics", icon: "googleanalytics" },
          { name: "X", icon: "x" },
          { name: "LinkedIn", icon: "linkedin" },
        ]}
      />
      <ProblemSection
        title="Local SEO has many small parts, and each one can slip."
        lead="Most customers meet you on Google before they ever walk in, so small gaps in your profile cost you calls and visits."
        problems={[
          {
            title: "Your details drift",
            body: "You update your hours or phone number on your website, but Google and your social accounts still show the old ones.",
          },
          {
            title: "The profile is half done",
            body: "Missing categories, services and photos make you harder to find, and few owners know what Google wants them to fill in.",
          },
          {
            title: "Reviews and posts wait",
            body: "New reviews sit for days without a reply, and the last post on your profile is months old.",
          },
        ]}
      />
      <HowItWorks
        title="Set it up once, then just approve."
        steps={[
          {
            title: "Connect your profile",
            body: "Sign in with the Google account that manages your business, then pick the business that belongs to your website.",
          },
          {
            title: "Meelu checks everything",
            body: "Meelu reads your profile, reviews and numbers and compares them with your website and social accounts. It repeats this check every week.",
          },
          {
            title: "You approve",
            body: "Every finding comes with its proof, so you can edit a fix, a reply or a post before you send it to Google.",
          },
        ]}
      />
      <FeatureBlocks
        title="Everything local SEO needs, in one place."
        items={[
          {
            icon: ClipboardCheck,
            title: "Profile audit",
            body: "Meelu checks how complete your profile is, from categories and services to hours, photos and description, and groups what it finds by area.",
            tone: { bg: "#ecfeff", fg: "#0e7490" },
          },
          {
            icon: Tags,
            title: "The right categories",
            body: "Meelu searches Google's own category list and suggests the main and extra categories that fit your business best.",
          },
          {
            icon: ArrowLeftRight,
            title: "Same details everywhere",
            body: "Meelu compares your name, address, phone, hours and services with your website and social accounts and flags anything that does not match.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: PenLine,
            title: "Edit and save to Google",
            body: "You can change your details, hours, categories and services in Meelu and save them to Google once you approve. Every change is logged, even the ones made on Google.",
          },
          {
            icon: MessageSquareReply,
            title: "Reviews and replies",
            body: "You see every review in one place, and Meelu drafts a reply to each new one. Automatic replies stay off until you turn them on.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Megaphone,
            title: "Google posts",
            body: "Meelu drafts posts for your profile with a button such as Book, Order or Call, and it publishes only the ones you approve.",
            tone: { bg: "#fdf2f8", fg: "#be185d" },
          },
          {
            icon: PhoneCall,
            title: "Calls and directions",
            body: "You can see calls, direction requests, website clicks and profile views, and compare the last 12 weeks with the 12 weeks before.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Search,
            title: "Searches that found you",
            body: "You can see the words people searched each month before they found your profile, and use them on your profile and your site.",
          },
          {
            icon: Globe,
            title: "A website ready for local",
            body: "Meelu checks your local business markup and finds local searches for your city. Then it helps you write a page for each location and service.",
            tone: { bg: "#f1f5f9", fg: "#334155" },
          },
          {
            icon: QrCode,
            title: "Review QR code",
            body: "You can print a code for your counter or receipts, or share the link, and customers land right on your Google review form.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
        ]}
      />
      <Spotlight
        tone="tint"
        eyebrow="Profile audit"
        title="A weekly check of your whole profile."
        lead={
          <p>
            Every week, Meelu checks your profile against your website and your social accounts. Each finding goes to
            your Suggestions with its evidence, and you can fix it with Meelu or discard it.
          </p>
        }
        points={[
          "Categories, services, hours, photos, reviews and posts",
          "Proof taken from your own pages",
          "Nothing changes on Google until you approve it",
        ]}
        visual={<AuditVisual />}
      />
      <Spotlight
        flip
        eyebrow="Review replies"
        title="Reply to every review without writing each one."
        lead={
          <p>
            A reply shows customers that you are listening, so Meelu drafts one for every new review that thanks the
            person and answers what they said.
          </p>
        }
        points={[
          "Edit any draft before it goes out",
          "Ask Meelu to draft replies for older reviews as well",
          "Turn on automatic replies only if you want them",
        ]}
        visual={<ReviewListVisual />}
      />
      <Spotlight
        tone="tint"
        eyebrow="Your website"
        title="Get your website ready for local search."
        lead={
          <p>
            Google reads your website as well as your profile. Meelu checks your local business markup along with the
            rest of your site and finds the local searches that deserve their own page. Then it helps you write those
            location and service pages.
          </p>
        }
        points={[
          "Local business markup checks",
          "Keyword ideas for your city or country",
          "Your local searches from Search Console",
        ]}
        visual={<WebsiteVisual />}
      />
      <Spotlight
        flip
        eyebrow="Review QR code"
        title="Ask for reviews at the counter."
        lead={
          <p>
            Happy customers often forget to leave a review, and a QR code turns it into a single scan. Meelu builds the
            code from your profile&rsquo;s own review link.
          </p>
        }
        points={["Download it as SVG for print or as PNG", "Copy the same link for emails and messages", "Works with any verified profile"]}
        visual={<QrVisual />}
      />
      <ControlSection
        lead="Your profile is public and speaks for your business, so Meelu waits for you before anything changes."
        does={[
          "Checks your profile against your website and social accounts every week",
          "Drafts profile fixes, review replies and posts",
          "Sends changes to Google only after you approve them",
          "Logs every change to your profile",
        ]}
        doesNot={[
          "Post review replies on its own, unless you turn that on",
          "Track your rank on a Maps grid",
          "Watch your local competitors' profiles",
          "Copy your listing to other directories",
        ]}
      />
      <FeatureFaq faqs={faqs} docsHref={`${site.docsUrl}/local-seo`} />
      <PartOfMeelu current="local-seo" />
      <FinalCta
        title="Get your local presence right this week."
        lead="Sign in and connect your Google Business Profile to see what Meelu finds."
      />
    </div>
  );
}
