import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  Cpu,
  Gauge,
  Layers,
  ScanText,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import { AiContentDetector } from "@/components/ai-detect/detector-tool";
import { MAX_WORDS, MIN_WORDS_TO_JUDGE } from "@/lib/ai-detect/constants";
import {
  Card,
  CardPair,
  FeatureGrid,
  ItemList,
  SplitSection,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/ai-content-detector`;

const title = "Free AI Content Detector — No Sign-Up, Nothing Uploaded";
const description =
  "Paste a draft or a URL to get an AI score for each paragraph and see which passages look machine-made. You need no account, and your text stays in your browser.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "ai content detector",
    "ai content detector tool",
    "ai content detector tools",
    "free ai content detector",
    "ai content detector free",
    "ai content detector online free",
    "free online ai content detector no registration",
    "best ai content detector",
    "best ai content detector 2026",
    "best ai content detector tools 2024",
    "most accurate ai content detector",
    "gptzero ai content detector",
    "zerogpt ai content detector",
    "quillbot ai content detector",
    "writer ai content detector",
    "writers ai content detector tool",
    "writer.com ai content detector",
    "writer.com ai content detector free",
    "sapling ai content detector",
    "smodin ai content detector",
    "ai checker",
    "ai detector url",
    "check a web page for ai content",
    "chatgpt detector",
    "ai writing detector",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const highlights = [
  {
    icon: Cpu,
    title: "Judges the writing, not em dashes",
    body: "It does not count dashes or hunt for banned words. Instead, it compares the whole passage with a large set of human and machine writing.",
  },
  {
    icon: ShieldCheck,
    title: "Your text is never uploaded",
    body: "The model runs inside your browser tab, so pasted text goes nowhere and we store and train on nothing. If you give a URL, we fetch that public page for you because a browser cannot, but the scoring still runs on your computer.",
  },
  {
    icon: Layers,
    title: "Tells you which parts look off",
    body: "It scores each chunk of a few hundred words on its own, so a draft that is half human and half AI shows up as mixed instead of hiding behind one average number.",
  },
  {
    icon: ScanText,
    title: "Points at the actual sentences",
    body: "It shows the highest-scoring paragraphs in full, and you can open any scored part to read its text. Each signal also lists the sentences that set it off, and you can highlight them in place.",
  },
  {
    icon: Gauge,
    title: "Tells you when it is unsure",
    body: "Short text and paragraphs that disagree with each other both lower the confidence shown next to the score, so you know when the answer is shaky.",
  },
  {
    icon: TriangleAlert,
    title: "Tells you when to read twice",
    body: "Every detector gets formal writing, academic writing and English by non-native speakers wrong more often. This one warns you next to the result, so you know which scores to check by reading the text yourself.",
  },
];

const steps = [
  {
    name: "Paste your text, or a URL",
    text: `Paste up to ${MAX_WORDS.toLocaleString()} words of an article, essay, landing page or product copy. You can also paste a web address, and the tool fetches the page and keeps only the readable text. Give it at least ${MIN_WORDS_TO_JUDGE} words, because below that no detector can tell you anything useful.`,
  },
  {
    name: "Press check",
    text: "The first check takes a moment while your browser sets up the model. After that, every check is instant and even works offline.",
  },
  {
    name: "Read the passages, not just the number",
    text: "You get an overall score, a plain-English verdict and a confidence level, plus a score for each paragraph that you can open to read. Each signal points to the sentences that set it off, and those passages are the most useful part of the result.",
  },
];

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "How do AI content detectors work?",
    a: "An AI content detector is a model trained on lots of human and machine text, and it scores how closely a passage matches each kind. It looks at how easy each next word is to guess, how much sentence length varies and how often certain phrases appear. Most detectors rely on the fact that machine text is usually smoother and more predictable than human writing. The result is a probability, not a verdict.",
  },
  {
    q: "How accurate are AI content detectors?",
    a: "Accuracy varies a lot, and no detector is good enough to accuse someone on its own. Published tests usually report between 60% and 90% accuracy, depending on the text, its length and the model that wrote it. Detectors go wrong most often on short passages, technical writing and text by non-native English speakers. A high score is a reason to look closer, but it is never proof.",
  },
  {
    q: "Can AI detectors be wrong?",
    a: "Yes, and in both directions. Detectors sometimes flag real human writing as AI, most often when it is formal, formulaic or plain, and studies show they flag non-native English writers more often. They also miss AI text when someone edits it, paraphrases it or asks for an unusual voice. A detector score is evidence rather than a finding, and on one short paragraph it is weak evidence.",
  },
  {
    q: "Can ChatGPT text be detected?",
    a: "Often, but not always. Unedited ChatGPT text has clear habits, such as an even sentence rhythm, predictable word choice and a liking for balanced structures, and detectors catch these fairly well in longer passages. Light editing, paraphrasing or a prompt that asks for a specific voice makes detection much worse. Most people who want to avoid detection can, so detection alone is a weak basis for a policy.",
  },
  {
    q: "Does Google penalise AI-generated content?",
    a: "No. Google says it rewards helpful, original content however it was made, and it penalises content made mainly to game rankings. The problem is mass-produced pages with little value, not the tool that wrote them, so AI text that is accurate and useful ranks like any other text.",
  },
  {
    q: "What percentage of AI content is acceptable?",
    a: "There is no universal number, because it depends on whose rules you follow. Many universities and publishers ask you to disclose AI use without setting a limit, while others allow AI for drafts and research but not for the final text. A quoted percentage is usually a detector score, and those are too noisy for a fair, exact cut-off. Check the policy that applies to you instead of aiming at a number.",
  },
  {
    q: "How do teachers check for AI-written work?",
    a: "Most teachers combine a detector score with context. They compare the work with the student's earlier writing, check the document's version history and talk with the student about how they did it. Most people agree detectors alone are not enough, and several schools turned them off after false alarms. Drafts and version history usually say more than any score, so a flag is normally the start of a conversation.",
  },
  {
    q: "Is there a free AI content detector?",
    a: "Yes, there are several, and this one runs a trained model in your browser without an account. Free detectors are usually as accurate as paid ones, because they use similar methods and the limits come from the method rather than the price. Whatever you use, check more than one passage and read the writing yourself before you decide.",
  },
];

export default function AiContentDetectorPage() {
  return (
    <div>
      <ToolHero
        crumb="AI content detector"
        title="Free AI content detector"
        intro={
          <>
            <p>
              Does this draft read like ChatGPT wrote it? Paste it in and the tool shows
              which paragraphs look machine-made, quoting them so you can judge for
              yourself. You can also paste a web address and it will read the page for you.
              You need no account, and pasted text never leaves your browser.
            </p>
            <p>
              It is built for editors, content managers and SEO teams who want to check
              drafts and paid articles privately and for free, with the evidence shown
              next to every score.
            </p>
          </>
        }
        badges={[
          "No account",
          "Text or page URL",
          "Pasted text stays local",
          "Per-paragraph scores",
          `${MIN_WORDS_TO_JUDGE}+ words`,
          "Works offline after first run",
        ]}
      >
        <AiContentDetector />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What this AI content detector tool does">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to check if text was written by AI">
        <Steps steps={steps} />
      </ToolSection>

      <ToolSection
        tone="tint"
        eyebrow="Compared"
        title="Compared with GPTZero, ZeroGPT, Originality and the rest"
        lead={
          <p>
            Use this one when you want to check a draft privately and see which passages
            look machine-made. Use a paid tool when you need a plagiarism database or bulk
            scans. Here is how they differ.
          </p>
        }
      >
        <CardPair>
          <Card title="What this does that they do not">
            <ul className="space-y-3">
              <li>
                <strong>Never sees your text.</strong>{" "}
                GPTZero, ZeroGPT, Sapling, Smodin, Writer and Quillbot all make you
                upload your text, but this tool checks it in your own browser.
              </li>
              <li>
                <strong>Free with no registration.</strong>{" "}
                You need no account, email or credits, because the check runs on your
                computer and we have no server bill to cover.
              </li>
              <li>
                <strong>Shows its working.</strong> You
                can open each paragraph score to read its text, and the flagged passages
                are quoted in full. Each signal points to the sentences that set it off,
                so you can see whether it reacted to the writer or just to a formal
                paragraph.
              </li>
              <li>
                <strong>Says how sure it is.</strong>{" "}
                Every result shows a confidence level and names the kinds of writing
                where detectors go wrong, instead of making a big accuracy claim.
              </li>
            </ul>
          </Card>
          <Card title="What they do that this does not">
            <ul className="space-y-3">
              <li>
                <strong>Plagiarism databases.</strong>{" "}
                Originality.ai and Turnitin compare text with a store of existing work,
                but this tool has no database and never will.
              </li>
              <li>
                <strong>Bulk and API.</strong> The paid
                plans at Originality and GPTZero can scan a thousand URLs and plug
                detection into a CMS.
              </li>
              <li>
                <strong>Team accounts and audit trails.</strong> They keep saved reports,
                shared seats and a history for each writer, and a school that buys
                Turnitin is paying for that record-keeping.
              </li>
              <li>
                <strong>Extras around the edges.</strong>{" "}
                The Writer.com AI content detector sits inside a full writing platform,
                and the Quillbot AI content detector sits next to a paraphraser. Sapling
                and Smodin add grammar and summary tools.
              </li>
            </ul>
          </Card>
        </CardPair>
        <p className="mt-6 text-lg leading-relaxed text-sub">
          Use this tool to check a draft without giving it to anyone else. Use one of
          them for a plagiarism database or bulk scans.
        </p>
      </ToolSection>

      <SplitSection
        eyebrow="Limits"
        title="When to use something else"
        lead={
          <p>
            It checks one draft at a time and shows its evidence, but some jobs need a
            different tool or a second look.
          </p>
        }
      >
        <ItemList>
          <li>
            <strong>Decisions about a person.</strong> No
            detector can show who wrote something, and this one cannot either. Use the
            flagged passages to choose what to read closely, and base your decision on the
            writing and its history.
          </li>
          <li>
            <strong>It does not catch edited AI text.</strong>{" "}
            Paraphrased, humanised or half-rewritten text slips through, and that is
            exactly the text most people want to catch.
          </li>
          <li>
            <strong>It does not name the model.</strong> No tool
            can reliably tell whether ChatGPT, Claude or Gemini wrote a passage, whatever
            the marketing says.
          </li>
          <li>
            <strong>It does not check plagiarism.</strong> It has
            no database of existing work, so to compare two of your own documents, use the{" "}
            <Link href="/tools/similarity-checker">similarity checker</Link>.
          </li>
          <li>
            <strong>It does not do bulk.</strong> It checks one
            text of up to {MAX_WORDS.toLocaleString()} words at a time, and it cannot crawl
            a site, take a CSV or queue jobs.
          </li>
          <li>
            <strong>It does not store results.</strong> It saves
            nothing, so there is no history or report to share, and the result is gone when
            you reload the page.
          </li>
        </ItemList>
      </SplitSection>

      <ToolFaq tone="tint" faqs={faqs} />

      <ToolNextStep title="The rest of the free tools">
        <p>
          Checking content you paid for? Also use the{" "}
          <Link href="/tools/similarity-checker">similarity checker</Link>, which finds
          the passages two documents share and catches copy-paste that this detector
          cannot. The <Link href="/tools/seo-audit">SEO audit</Link> and the{" "}
          <Link href="/tools/broken-link-checker">broken link checker</Link> check a whole
          site for technical problems, which usually cost you more traffic than any of
          this.
        </p>
        <p>
          All of them are pieces of <Link href="/">Meelu</Link>, a web app whose AI agent
          suggests what to do with your site while you make the decisions.{" "}
          <a href={signUpUrl}>Get started</a>.
        </p>
      </ToolNextStep>

      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify([
            {
              "@context": "https://schema.org",
              "@type": "WebApplication",
              name: "Meelu Free AI Content Detector",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                "Scores in the browser — pasted text is never uploaded",
                "Checks a pasted page URL by fetching and stripping the page for you",
                "An overall AI score with a plain-English verdict",
                "A paragraph-by-paragraph breakdown of the same text",
                "The most suspect passages quoted back in full",
                "Every scored window opens to show the text behind its score",
                "Surface signals traced to the exact sentences that triggered them",
                "Tells you when the text is too short or too mixed to be confident",
                "States where it misfires, including academic and non-native English writing",
                `Up to ${MAX_WORDS.toLocaleString()} words per check, no registration`,
              ],
              publisher: { "@type": "Organization", name: site.name, url: site.url },
            },
            {
              "@context": "https://schema.org",
              "@type": "FAQPage",
              mainEntity: faqs.map((faq) => ({
                "@type": "Question",
                name: faq.q,
                acceptedAnswer: { "@type": "Answer", text: faq.a },
              })),
            },
            {
              "@context": "https://schema.org",
              "@type": "HowTo",
              name: "How to check if text was written by AI",
              description:
                "Paste the text or a page URL and the tool scores each paragraph in your browser. Then read the flagged passages, not just the headline percentage.",
              step: steps.map((step, i) => ({
                "@type": "HowToStep",
                position: i + 1,
                name: step.name,
                text: step.text,
              })),
            },
            {
              "@context": "https://schema.org",
              "@type": "BreadcrumbList",
              itemListElement: [
                {
                  "@type": "ListItem",
                  position: 1,
                  name: "Free tools",
                  item: `${site.url}/tools`,
                },
                {
                  "@type": "ListItem",
                  position: 2,
                  name: "AI content detector",
                  item: url,
                },
              ],
            },
          ]),
        }}
      />
    </div>
  );
}
