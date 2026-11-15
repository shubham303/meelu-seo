import type { Metadata } from "next";
import { Bot, CalendarClock, Layers, ListChecks, PenLine, Quote, ShieldCheck, Sparkles } from "lucide-react";
import { AiSearchDemo } from "@/components/feature/demos/ai-search";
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

export const metadata: Metadata = featureMetadata("ai-search");

const faqs = [
  {
    q: "What is AEO?",
    a: "AEO stands for answer engine optimization, which means getting AI assistants to use your page when they answer a question. A page that answers the question fully and ranks well in search has the best chance.",
  },
  {
    q: "What is GEO?",
    a: "GEO stands for generative engine optimization. It is another name for the same goal of showing up in the answers that tools like ChatGPT, Claude and Google's AI Overview write.",
  },
  {
    q: "Which AI tools does Meelu check?",
    a: "Meelu asks ChatGPT and Claude your questions and lets them search the web, just as they would for your customers. It also reads the AI Overview that Google shows for each question.",
  },
  {
    q: "Can Meelu promise that AI will cite my page?",
    a: "No. AI answers change from one run to the next, so Meelu shows you where you stand today and what would make your page a better answer.",
  },
  {
    q: "Why does my Google ranking matter for AI answers?",
    a: "AI assistants search the web before they answer, and ChatGPT leans on Bing while Claude leans on Brave. A page that ranks low is rarely found, so Meelu tells you when the ranking, not the content, is holding you back.",
  },
  {
    q: "How many questions can I track?",
    a: "You can track up to 100 questions for each website. It works best to add related questions rather than new wordings of the same one, because one good page already covers all its wordings.",
  },
];

function VerdictVisual() {
  const verdicts = [
    { name: "No page", tone: "bg-[#fef2f2] text-bad", next: "No page on your site answers this yet, so a new page could fill the gap." },
    { name: "Partly answered", tone: "bg-[#fffbeb] text-warn", next: "A page comes close, and Meelu names the points it is missing." },
    { name: "Answered, low rank", tone: "bg-accent-soft text-accent-hi", next: "A page answers in full but sits below page one, so its ranking needs work." },
    { name: "Covered", tone: "bg-[#ecfdf5] text-good", next: "A page answers in full and ranks on page one, so check again later." },
  ];
  return (
    <MockCard>
      <div className="mb-4 rounded-[14px_14px_14px_4px] bg-[#f5f3ff] px-3.5 py-2.5 font-semibold text-[#2e1065]">
        How do I find keyword cannibalization?
      </div>
      <div className="flex flex-col gap-2.5">
        {verdicts.map((verdict, i) => (
          <div
            key={verdict.name}
            className={`rounded-xl border px-3.5 py-3 ${i === 1 ? "border-[#fcd34d] bg-[#fffdf5] shadow-[0_0_0_3px_#fef3c7]" : "border-edge bg-bg"}`}
          >
            <span className={`mb-1 inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold ${verdict.tone}`}>{verdict.name}</span>
            <p className="text-sm text-sub">{verdict.next}</p>
          </div>
        ))}
      </div>
    </MockCard>
  );
}

export default function AiSearchPage() {
  return (
    <div className="overflow-hidden bg-white text-ink">
      <FeatureSchema slug="ai-search" faqs={faqs} />
      <FeatureHero
        badge="AI search optimization for AEO and GEO"
        title={
          <>
            Find out if AI assistants <span className="text-accent">cite your site.</span>
          </>
        }
        lead={
          <>
            <p>
              People now ask ChatGPT, Claude and Google&rsquo;s AI Overview for advice, so Meelu asks them your
              customers&rsquo; questions too. Then it shows you their answers and the pages they cite, along with what
              your own page is missing.
            </p>
            <p className="text-base text-faint">
              AEO (answer engine optimization) and GEO (generative engine optimization) are two names for the same
              goal: getting AI assistants to use your page in their answers.
            </p>
          </>
        }
        points={[
          "Answers from ChatGPT, Claude and Google's AI Overview",
          "Your questions checked again every week",
          "Up to 100 tracked questions for each site",
        ]}
        demo={<AiSearchDemo />}
      />
      <TrustLine
        apps={[
          { name: "ChatGPT", icon: "openai" },
          { name: "Claude", icon: "claude" },
          { name: "Search Console", icon: "googlesearchconsole" },
        ]}
      />
      <ProblemSection
        title="AI answers don't show up in your analytics."
        problems={[
          {
            title: "You can't see what AI says",
            body: "AI assistants answer questions about your topic every day, but you never see those answers or the sources they choose.",
          },
          {
            title: "Ranking is not the same as being cited",
            body: "A page can rank well on Google and still be left out, because the AI picks another page that covers more of the question.",
          },
          {
            title: "Some AI crawlers can't read you",
            body: "Many AI crawlers never run JavaScript, and a strict robots.txt file or firewall can block them, so your pages stay invisible to them.",
          },
        ]}
      />
      <HowItWorks
        title="Track a question and get a clear answer."
        steps={[
          {
            title: "Add your questions",
            body: "Type questions the way people would ask them, or let Meelu suggest some from your site and Search Console. It only adds the ones you approve.",
          },
          {
            title: "Meelu checks answers and pages",
            body: "Meelu asks each AI tool your question and reads the answer and its sources. Then it checks how well your three closest pages cover what a full answer needs.",
          },
          {
            title: "You get a verdict and a next step",
            body: "Each question gets a verdict and a suggestion, and you decide whether to write a new page, improve one or leave it alone.",
          },
        ]}
      />
      <FeatureBlocks
        title="What Meelu checks for each question."
        items={[
          {
            icon: Bot,
            title: "Three AI answers",
            body: "Meelu asks ChatGPT and Claude your question and lets them search the web. It also reads Google's AI Overview, so you can see all three answers in full.",
            tone: { bg: "#f5f3ff", fg: "#6d28d9" },
          },
          {
            icon: Quote,
            title: "Citations of your site",
            body: "You see which pages each answer cites, and Meelu marks your own pages even when the check did not look at them.",
          },
          {
            icon: ListChecks,
            title: "Point-by-point page check",
            body: "Meelu lists what a full answer needs and marks each point on your page as answered, partly answered or missing, with a quote.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Layers,
            title: "What your page adds",
            body: "You see what your page says that the AI answers leave out, which gives you an angle for your next update.",
          },
          {
            icon: ShieldCheck,
            title: "AI crawler access",
            body: "The site check looks at your robots.txt file and your server and flags anything that stops AI search tools from reading your pages.",
            tone: { bg: "#fef2f2", fg: "#b91c1c" },
          },
          {
            icon: CalendarClock,
            title: "Weekly re-checks",
            body: "AI answers change from one run to the next, so Meelu asks your questions again every week and you can see the trend.",
            tone: { bg: "#f1f5f9", fg: "#334155" },
          },
          {
            icon: Sparkles,
            title: "Question ideas",
            body: "Meelu suggests questions based on your site and your Search Console data, and you keep only the ones that matter to you.",
            tone: { bg: "#f5f3ff", fg: "#6d28d9" },
          },
          {
            icon: PenLine,
            title: "From gap to page",
            body: "When no page answers a question, Meelu can write one with you, and you put it on your site when it is ready.",
            tone: { bg: "#fdf2f8", fg: "#be185d" },
          },
        ]}
      />
      <Spotlight
        tone="tint"
        eyebrow="The verdict"
        title="Four verdicts, each with a clear next step."
        lead={
          <p>
            Meelu combines the page check with your position on Google, so you know whether the gap is in your content
            or in your ranking.
          </p>
        }
        points={[
          "Each page Meelu looks at gets its own verdict",
          "Pick your own page for a question and Meelu checks it again",
          "That re-check reuses AI answers from the past week",
        ]}
        visual={<VerdictVisual />}
      />
      <ControlSection
        lead="Meelu shows you where the gap is, and you choose how to close it."
        does={[
          "Asks AI assistants your questions and saves their answers",
          "Checks your pages point by point, with quotes",
          "Suggests a new page, an update, or nothing at all",
          "Flags robots.txt rules that block AI crawlers",
        ]}
        doesNot={[
          "Change your pages",
          "Promise a citation, because AI answers change from run to run",
          "Track your competitors in AI answers",
          "Write spam to sway AI answers",
        ]}
      />
      <FeatureFaq faqs={faqs} docsHref={`${site.docsUrl}/geo`} />
      <PartOfMeelu current="ai-search" />
      <FinalCta
        title="See what AI assistants say about your topic."
        lead="Sign in, add your site and start tracking the questions your customers ask."
      />
    </div>
  );
}
