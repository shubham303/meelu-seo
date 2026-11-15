import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  ArrowLeftRight,
  Download,
  Fingerprint,
  Quote,
  ShieldCheck,
  SplitSquareHorizontal,
} from "lucide-react";
import { SimilarityChecker } from "@/components/similarity/checker-tool";
import { MAX_WORDS } from "@/lib/similarity/compare";
import {
  Card,
  CardPair,
  Definitions,
  FeatureGrid,
  ItemList,
  Limits,
  SplitSection,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/similarity-checker`;

const cap = MAX_WORDS.toLocaleString();

const title = "Free Similarity Checker — Compare Two Texts or URLs";
const description =
  "Paste two texts or two URLs to see how much they share, with a percentage, the matching sentences and the passages copied word for word. It runs in your browser and needs no sign-up.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "similarity checker",
    "free similarity checker",
    "similarity checker free",
    "online similarity checker",
    "text similarity checker",
    "document similarity checker",
    "similarity checker between two texts",
    "ai similarity checker",
    "ai similarity checker free",
    "free ai similarity checker",
    "turnitin similarity checker",
    "turnitin similarity checker free",
    "similarity checker turnitin",
    "essay similarity checker",
    "paper similarity checker",
    "word similarity checker",
    "wgu similarity checker",
    "code similarity checker",
    "face similarity checker",
    "face similarity checker online free",
    "duplicate content checker",
    "plagiarism checker",
    "compare two documents",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is text similarity?",
    a: "Text similarity measures how much two pieces of writing have in common, usually as a percentage. Lexical similarity counts shared words and phrases, so it catches copying. Semantic similarity compares meaning, so it catches the same idea told in different words. Most checkers report the lexical figure because you can point at the shared words and check it yourself.",
  },
  {
    q: "What is duplicate content?",
    a: "Duplicate content is the same or nearly the same text at more than one address, either on one site or across several. It usually happens by accident, through printer-friendly pages, URL parameters and filtered category lists. Product descriptions copied from a supplier and one article published at two addresses are other common causes. It is a housekeeping problem rather than a moral one, but it still costs you traffic.",
  },
  {
    q: "How much similarity is acceptable?",
    a: "There is no universal figure, and any tool that gives you one is guessing. Universities usually accept 10% to 25% once quotes and references are counted, but each one sets its own limit. For two pages on the same website, anything above about 60% is too much, so merge them or mark one as the main version. Always read the matched passages as well as the headline number, because 40% of properly cited quotes is fine while 10% from one copied paragraph is not.",
  },
  {
    q: "What is semantic similarity?",
    a: "Semantic similarity measures whether two texts mean the same thing, whatever words they use. \"Cut costs\" and \"reduced expenditure\" share no words, but they make the same claim, so a semantic check scores them as a match. It usually works by having a language model turn each text into a list of numbers and then measuring the angle between those lists. Word-based methods cannot do this, which is why heavy paraphrasing slips past them.",
  },
  {
    q: "How is text similarity calculated?",
    a: "The usual method breaks both texts into overlapping runs of words, called shingles, and counts the runs they share. A second pass pairs each sentence with its closest match on the other side and scores each pair on the words they share. That pass usually uses TF-IDF weighting and cosine similarity, so common words count for less. The first number measures exact copying, while the second measures copying that has been lightly reworded.",
  },
  {
    q: "Can paraphrasing be detected?",
    a: "Light paraphrasing can be. When someone swaps a few words or changes the tense, enough shared words remain for the sentence to still match. A real rewrite in different words is another story, because no method that only compares words has anything left to compare. Catching that needs a semantic model, and even then the result is a judgement rather than proof.",
  },
  {
    q: "What is the difference between plagiarism and duplicate content?",
    a: "Plagiarism means using someone else's work without giving them credit, which makes it an academic and ethical question. Duplicate content means the same text at two addresses, which makes it a technical and SEO question. Reusing your own text is common and is not plagiarism. A checker can measure the overlap, but only a person can decide whether it was dishonest.",
  },
  {
    q: "Does duplicate content hurt SEO?",
    a: "Not as a penalty, because search engines filter duplicates rather than punish them. When two pages say the same thing, Google shows one and drops the other, so the duplicate quietly stops earning traffic. Search engines also waste time crawling pages that will never rank, and your links get split between two URLs that should be one. You can fix it with a canonical tag, a redirect or a merge.",
  },
];

const highlights = [
  {
    icon: ArrowLeftRight,
    title: "Both directions, not one average",
    body: "How much of A is in B is not the same as how much of B is in A. When one text is much longer, that gap tells the whole story, so you get both numbers in plain words.",
  },
  {
    icon: SplitSquareHorizontal,
    title: "Shows you the sentences that match",
    body: "Each sentence is paired with its closest match on the other side, so you can read the overlap yourself instead of trusting a percentage.",
  },
  {
    icon: Quote,
    title: "Longest shared passages",
    body: "It lists the longest runs of identical words the two texts share, each with its word count. Forty identical words in a row is stronger evidence than any percentage.",
  },
  {
    icon: Fingerprint,
    title: "What is only in yours",
    body: "It lists the sentences that have no close match on the other side, so you can see which part of your text is truly your own.",
  },
  {
    icon: ShieldCheck,
    title: "Pasted text never leaves the browser",
    body: "The comparison runs on your own computer, and we upload and store nothing, so your text never ends up in anyone's archive.",
  },
  {
    icon: Download,
    title: "Export to CSV without signing up",
    body: "You can export every matched pair with its score and open it in Excel, Sheets or Numbers, so an editor can work through the list without the tool.",
  },
];

const steps = [
  {
    name: "Put a text in each box",
    text: "Paste the text itself, or paste a URL and we will fetch the page and keep its readable text. One side can be text while the other is a URL.",
  },
  {
    name: "Press compare",
    text: "Your own computer runs the comparison in under a second, and we upload and keep nothing.",
  },
  {
    name: "Read the matches, not just the number",
    text: "In the side-by-side view, click a shaded sentence to jump to its match. Work through the matched pairs, then export the list to CSV if you need it.",
  },
];

export default function SimilarityCheckerPage() {
  return (
    <div>
      <ToolHero
        crumb="Similarity checker"
        title="Free similarity checker"
        intro={
          <p>
            Paste two pieces of writing, or two web addresses, to see how much of one is
            in the other. We fetch any pages for you, then show a percentage and the
            sentences and passages the two texts share. Nothing is uploaded, and you don&rsquo;t need
            to sign up.
          </p>
        }
        badges={[
          "No account",
          "Nothing uploaded",
          "Both directions, not an average",
          "Matched sentences listed",
          "CSV export",
        ]}
      >
        <SimilarityChecker />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What this document similarity checker reports">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to check similarity between two texts">
        <Steps steps={steps} />
      </ToolSection>

      <SplitSection
        tone="tint"
        eyebrow="Reading the report"
        title="What each number means"
        lead={
          <p>
            Most free similarity checkers give you a single percentage that you have no way
            to check. This one reports five figures, and here is what each of them measures.
          </p>
        }
      >
        <Definitions
          rows={[
            {
              term: "Overall similarity",
              tone: "text-ink",
              body: "This is the higher of the two directions below. Under 30% means the texts are original to each other, and 30–60% means they partly overlap, so read them through. Over 60% means one document is mostly the other.",
            },
            {
              term: "How much of A appears in B",
              tone: "text-accent",
              body: "This measures one direction only. When it is high and the other direction is low, someone probably copied a short text into a long one, which a single average would hide.",
            },
            {
              term: "Word-for-word overlap",
              tone: "text-bad",
              body: "This shows how much of one text appears unchanged in the other, so it is the number to quote when you are asking whether someone copied.",
            },
            {
              term: "Matched-sentence coverage",
              tone: "text-warn",
              body: "This shows how much of the text has a closely matching sentence on the other side. It comes out higher than word-for-word overlap when someone has lightly edited the copy.",
            },
            {
              term: "Longest shared passage",
              tone: "text-good",
              body: "This is the longest unbroken run of identical words the texts share. It ignores short runs, because a few shared words are just normal English.",
            },
          ]}
        />
      </SplitSection>

      <ToolSection
        eyebrow="Two problems"
        title="Duplicate content and plagiarism are not the same problem"
        lead={
          <p>
            People come to a similarity checker with two different questions, and the same
            percentage means something different depending on which one you are asking.
          </p>
        }
      >
        <CardPair>
          <Card title="Duplicate content is an SEO problem">
            <p>
              Here two of your own pages say the same thing. Nobody did anything wrong, but
              the pages compete, so Google picks one and drops the other from the results.
              The duplicate quietly stops earning traffic. You fix it with a canonical tag, a
              redirect or a merge rather than a rewrite, because templates and URL parameters
              cause most of it, not writers.
            </p>
          </Card>
          <Card title="Plagiarism is an authorship problem">
            <p>
              Here someone presents another person&rsquo;s words as their own, and the
              passages matter much more than the percentage. One uncited paragraph is serious
              even at 4% overall, while a page of properly quoted sources is fine at 40%. So
              read the matched sentences and the longest shared runs rather than the headline
              number.
            </p>
          </Card>
        </CardPair>
        <p className="mt-6 text-lg leading-relaxed text-sub">
          This tool measures the overlap, and you decide which problem you have, which in
          turn decides what you do next.
        </p>
      </ToolSection>

      <SplitSection
        tone="tint"
        eyebrow="Turnitin"
        title="If you came here looking for Turnitin"
        lead={
          <p>
            Many people search for a Turnitin similarity checker, or a free Turnitin similarity
            checker, because they want the Turnitin similarity report without paying for
            Turnitin. No free tool can give you that, and sites that promise it are either
            selling something else or keeping your paper. Here is the honest answer.
          </p>
        }
      >
        <ItemList>
          <li>
            <strong>Turnitin&rsquo;s number comes from its archive.</strong>{" "}
            Turnitin compares your paper with tens of millions of student papers, along with
            licensed publisher content and a web crawl. That archive is the product, and since
            nobody else has it, nobody else can produce the same number.
          </li>
          <li>
            <strong>This compares two documents you supply.</strong> If
            you know the source you worked from, such as lecture notes, a shared draft, an
            earlier version of your work or a classmate&rsquo;s essay from the same outline,
            this tool shows how much of it is in your draft, sentence by sentence.
          </li>
          <li>
            <strong>When that is enough, and when it is not.</strong>{" "}
            It is enough to check that your rewrite reads as a rewrite, or to settle an argument
            about two documents you have. It cannot predict a submission score or find a passage
            somewhere on the internet. For that you need a service with its own index, and you
            should expect to pay for it.
          </li>
          <li>
            <strong>Your institution already has the report.</strong>{" "}
            Most universities let you see the similarity report on a draft before the final
            submission, and that free report is the only one that counts. If you want a
            similarity checker Turnitin agrees with, use that draft submission, because no other
            tool can predict the score, including this one.
          </li>
        </ItemList>
      </SplitSection>

      <SplitSection
        eyebrow="AI"
        title="If you came here looking for an AI similarity checker"
        lead={
          <p>
            People search &ldquo;AI similarity checker&rdquo; for two different things, and free AI
            similarity checker results rarely say which one they mean. This checker uses no AI
            model at all, so here is what each meaning gets you.
          </p>
        }
      >
        <ItemList>
          <li>
            <strong>If you mean a checker that uses AI:</strong> this
            one does not, on purpose, because older methods work better for measuring shared
            text. The same texts always give the same number, and the check runs at once on
            your own computer without any company seeing your draft. The one thing you lose is
            the ability to spot a passage rewritten in different words, and we tell you that
            plainly.
          </li>
          <li>
            <strong>If you mean a checker for AI-written text:</strong>{" "}
            that is a different question, because it asks whether a model wrote the text rather
            than how similar two texts are. Use the{" "}
            <Link href="/tools/ai-content-detector">free AI content detector</Link>{" "}
            for that. It cannot find duplicate content and this tool cannot detect a model, so
            use both if you need both answers.
          </li>
        </ItemList>
      </SplitSection>

      <Limits tone="tint">
        <li>
          <strong>There is no database or web search.</strong> It only
          compares the two documents you give it, so it cannot tell you whether a sentence
          appears anywhere else.
        </li>
        <li>
          <strong>It compares wording, not meaning.</strong> A passage
          rewritten in different words scores near zero, so a careful rewrite can slip past,
          and no word-based checker can honestly claim otherwise.
        </li>
        <li>
          <strong>It is not a code similarity checker.</strong> It finds
          identical runs in source files, but a copy with everything renamed slips past, so use
          a tool built for code.
        </li>
        <li>
          <strong>It is not a face similarity checker.</strong> This
          tool compares writing and does not look at photos, so if you want a free face
          similarity checker online, you need an image tool.
        </li>
        <li>
          <strong>There is no file upload.</strong> Copy the text out of
          Word documents, PDFs and Google Docs instead, since the tool reads no files and keeps
          nothing.
        </li>
        <li>
          <strong>It is built for English.</strong> Other languages that
          use the same alphabet mostly work, but languages without spaces between words give
          wrong numbers.
        </li>
        <li>
          <strong>{cap} words a side.</strong>{" "}
          Longer texts are cut, and the report tells you when that happens. Compare long texts
          in sections rather than trusting a score from a cut-off text.
        </li>
      </Limits>

      <ToolFaq faqs={faqs} />

      <ToolNextStep tone="tint" title="Duplication is rarely the only thing wrong">
        <p>
          When two of your own pages are very similar, the next questions are which one Google
          picked, whether your canonical tags agree and how many other pages have the same
          problem. The <Link href="/tools/seo-audit">free SEO audit tool</Link> reads your site
          to answer those, and it also finds duplicate titles and descriptions on every page it
          reads. The <Link href="/tools/broken-link-checker">broken link checker</Link>{" "}
          covers the other half of a content clean-up by finding links that stopped working
          when nobody was looking.
        </p>
        <p>
          All three are pieces of <Link href="/">Meelu</Link>, a web app whose AI agent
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
              name: "Meelu Free Similarity Checker",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                "Compares two pasted texts or two URLs for duplicate content",
                "Overall similarity score with plain guidance on what the number means",
                "Reported in both directions, not a single average",
                "Word-for-word overlap, so you can say whether something was copied",
                "Every matching sentence paired up and listed",
                "The longest passages the two share word for word",
                "The sentences that are only in one of them",
                "Side-by-side view with matched passages highlighted and scroll-synced",
                "CSV export of every matched sentence pair",
                "Runs in the browser: pasted text is never uploaded",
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
              name: "How to check the similarity between two texts",
              description: `Paste two texts or two URLs and compare them. Read the matched sentences and shared passages, not only the percentage.`,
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
                  name: "Similarity checker",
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
