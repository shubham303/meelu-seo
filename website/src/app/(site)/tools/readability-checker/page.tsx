import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  BookOpen,
  Clipboard,
  Gauge,
  Highlighter,
  Link2,
  Lock,
  Sigma,
} from "lucide-react";
import { ReadabilityChecker } from "@/components/readability/checker-tool";
import { MAX_WORDS } from "@/lib/readability/analyse";
import { FLESCH_BANDS } from "@/lib/readability/scores";
import {
  FeatureGrid,
  ItemList,
  Limits,
  Prose,
  SplitSection,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/readability-checker`;

const title = "Free Readability Checker — Paste Text or Check a URL";
const description =
  "Paste text or a URL to get a Flesch Reading Ease score, a grade level and a list of the hard sentences. It is free with no sign-up, and your text stays in your browser.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "readability checker",
    "free readability checker",
    "readability checker free",
    "best readability checker",
    "hemingway readability checker",
    "readability checker grade level",
    "color readability checker",
    "text readability checker",
    "readability checker online",
    "readability checker url",
    "check readability of a web page",
    "website readability checker",
    "readability checker accurate",
    "flesch reading ease calculator",
    "flesch kincaid grade level",
    "gunning fog index calculator",
    "smog index",
    "coleman liau index",
    "passive voice checker",
    "reading level checker",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is readability?",
    a: "Readability is how easy a text is to read and understand. Readability formulas measure it by looking at sentence length and word length, which predict understanding so well that plain-language rules for government, health and legal writing rely on them. Readability does not judge your ideas, only how hard the reader has to work to get them.",
  },
  {
    q: "How do you calculate readability?",
    a: "Every common readability formula mixes average sentence length with word difficulty. Flesch Reading Ease is 206.835 minus 1.015 times words per sentence minus 84.6 times syllables per word. Flesch-Kincaid grade level is 0.39 times words per sentence plus 11.8 times syllables per word minus 15.59. Gunning Fog uses the share of words with three or more syllables instead. Coleman-Liau and ARI use characters per word, so they do not count syllables at all.",
  },
  {
    q: "What is a good Flesch reading ease score?",
    a: "Aim for 60 to 70 for a general audience, because that band counts as plain English and most US adults read it with ease. Above 80 is very easy, like a tabloid or a children's book, while 50 to 60 is fairly hard and suits expert or trade readers. Below 30 is the level of academic papers, contracts and insurance policies, where most readers have to reread sentences to follow them.",
  },
  {
    q: "What reading level should you write for?",
    a: "Write at grade 8 to 9 for the general public, since that is the average adult reading level in the US and UK. Health, government and plain-language standards usually ask for grade 8 or lower, and public health information often aims for grade 6. Technical and trade writing sits higher, which is fine if it matches the real readers. Writing below your readers' level costs nothing, but writing above it loses them.",
  },
  {
    q: "What is the Flesch-Kincaid grade level?",
    a: "Flesch-Kincaid grade level turns a text's difficulty into a US school year, so a score of 8 means an average eighth-grader of about thirteen can read it once and follow it. It uses the same two inputs as Flesch Reading Ease, words per sentence and syllables per word, but it gives a school year instead of a 0 to 100 score. The US Navy created it in 1975 to grade training manuals, and most style guides and word processors report it.",
  },
  {
    q: "What is the Gunning Fog index?",
    a: "The Gunning Fog index estimates how many years of school a reader needs to understand a passage on the first read. You add the average sentence length to the percentage of complex words and multiply the total by 0.4. A complex word has three or more syllables, but names, familiar compound words and endings such as -ed and -es do not count. A Fog score of 8 is easy for most people, business writing often scores 11 to 14, and anything above 17 reads as academic.",
  },
  {
    q: "How do you improve readability?",
    a: "Cut the long sentences first, because sentence length weighs most in every formula and splitting a 40-word sentence in two helps more than swapping words. Then swap long words for short ones, so utilise becomes use, facilitate becomes help and in order to becomes to. Put the main point first and use active verbs. Drop any adverb that adds nothing. Aim for 15 to 20 words per sentence on average, with real variety.",
  },
  {
    q: "Does readability affect SEO?",
    a: "Not directly. Google has said many times that it has no readability score in its rankings. But readability affects whether people finish the page, come back and link to it, and search engines can measure those things. It matters even more now that AI answer engines quote pages, because a model can quote a short, plain sentence much more easily than a long, tangled one.",
  },
];

const highlights = [
  {
    icon: Gauge,
    title: "Flesch Reading Ease, on a banded gauge",
    body: "You get the 0 to 100 score on a gauge that shows Flesch's own bands to scale, so you can see whether you are writing plain English or three bands above it.",
  },
  {
    icon: BookOpen,
    title: "Grade level with a real audience",
    body: "Each grade comes with the people who read at that level, not just a number. For example, 8th grade means most US adults read it with ease.",
  },
  {
    icon: Sigma,
    title: "The scores your style guide asks for",
    body: "You get Flesch Reading Ease, Flesch-Kincaid, ARI, Gunning Fog, SMOG and Coleman-Liau, so you have the number whenever a client or a standard names a target.",
  },
  {
    icon: Highlighter,
    title: "The sentences causing the score",
    body: "It lists long sentences, sentences full of long words, passive voice and adverbs, and you can click any item to see it in its paragraph.",
  },
  {
    icon: Lock,
    title: "Pasted text never leaves the browser",
    body: "The check runs in your browser tab, so pasted text goes nowhere and an unpublished draft stays private. If you give a URL, our server only fetches that page and returns its text, and your tab still does the scoring. We store nothing either way.",
  },
  {
    icon: Link2,
    title: "Score a live page by URL",
    body: "Give it an address and we fetch the page once, removing the menus, headers, footers and scripts. Then it scores the whole page, along with each paragraph, heading and list item, hardest first.",
  },
  {
    icon: Clipboard,
    title: "Copy the report or export it",
    body: "You can copy a plain-text report, download a CSV of sentences to sort by word count, or download a CSV of every formula with its working.",
  },
];

const steps = [
  {
    name: "Paste the text, or give it a URL",
    text: `Paste an article, landing page, email or product description of up to ${MAX_WORDS.toLocaleString()} words, and it scores the text as you type without uploading anything. You can also use the URL box, and we will fetch the page once, remove the menus, header, footer and scripts, and score the article that is left.`,
  },
  {
    name: "Read the grade, then the passages",
    text: "The main number shows where the page sits, and below it each sentence shows what is wrong with it. For a URL, each paragraph, heading and list item gets its own score, hardest first, so you can see which passages drag the page down.",
  },
  {
    name: "Edit in place and watch it move",
    text: "Split a long sentence or swap a long word, and the score for pasted text updates as you type. After you publish the page, check the URL again to confirm the fix.",
  },
];

export default function ReadabilityCheckerPage() {
  return (
    <div>
      <ToolHero
        crumb="Readability checker"
        title="Free readability checker"
        intro={
          <p>
            Your writing makes sense to you, but does it make sense to others on the
            first read? Paste your text or a page address to get a reading score, a
            school grade level and the sentences that are hard to read. A URL also gets
            a score for each paragraph, hardest first. Pasted text never leaves your
            browser, you need no account, and we store nothing.
          </p>
        }
        badges={[
          "No account",
          "Text or URL",
          "Passage by passage",
          "Six formulas",
          `${MAX_WORDS.toLocaleString()} words`,
          "Copy or export",
        ]}
      >
        <ReadabilityChecker />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What the text readability checker measures">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to check the readability of your writing">
        <Steps steps={steps} />
      </ToolSection>

      <ToolSection
        tone="tint"
        eyebrow="Grade levels"
        title="What the readability checker grade level means"
        lead={
          <p>
            A grade level is a US school year, and every band below is Flesch&rsquo;s
            own. The average US adult reads at about eighth or ninth grade, and a quarter
            read below sixth grade. Writing at grade 14 does not make you sound expert,
            but it does make three readers in four work harder than they want to.
          </p>
        }
      >
        <div className="overflow-x-auto rounded-[20px] border border-edge bg-white">
          <table className="w-full min-w-[40rem] text-left text-[15px]">
            <thead>
              <tr className="border-b border-edge text-[13px] font-bold uppercase tracking-[.08em] text-faint">
                <th className="px-6 py-4">Flesch score</th>
                <th className="px-6 py-4">Reads like</th>
                <th className="px-6 py-4">Grade level</th>
                <th className="px-6 py-4">Who that is</th>
              </tr>
            </thead>
            <tbody>
              {FLESCH_BANDS.map((band, i) => (
                <tr key={band.label} className="border-b border-edge/60 align-top last:border-b-0">
                  <td className="whitespace-nowrap px-6 py-4 font-mono text-sm text-ink">
                    {i === 0
                      ? "90 to 100"
                      : band.min === Number.NEGATIVE_INFINITY
                        ? "Below 10"
                        : `${band.min} to ${FLESCH_BANDS[i - 1].min}`}
                  </td>
                  <td className="px-6 py-4 font-medium text-ink">{band.label}</td>
                  <td className="px-6 py-4 text-sub">{band.school}</td>
                  <td className="px-6 py-4 leading-relaxed text-sub">{band.audience}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-sm leading-relaxed text-faint">
          The bottom band has no lower limit, because Flesch scores can go below zero,
          and insurance policies often do.
        </p>
      </ToolSection>

      <SplitSection eyebrow="Accuracy" title="How accurate is a readability checker, really">
        <Prose>
          <p>
            It is accurate enough to act on, but it helps to know where it stops. A
            readability score looks only at sentence length and word length. Those two
            predict how hard a text is to read, which is why plain-language rules for
            government, health and legal writing use them.
          </p>
          <p>
            It cannot tell whether the writing is good, whether an argument holds
            together, or whether a short sentence is nonsense, and a page of random
            three-word sentences would score top marks. Use the score to catch sentences
            that got too long, not as a grade for the writing.
          </p>
        </Prose>
      </SplitSection>

      <SplitSection
        tone="tint"
        eyebrow="Colour contrast"
        title="Looking for a colour readability checker?"
        lead={
          <p>
            Then you probably want a different tool. People who search for a color
            readability checker usually mean colour contrast, such as whether grey text
            on a cream background is easy to see. That has nothing to do with sentence
            grade, because a WCAG contrast ratio between two colours measures it and
            syllables play no part.
          </p>
        }
      >
        <ItemList>
          <li>
            <strong>The numbers to hit.</strong> WCAG 2.2
            level AA asks for 4.5:1 for body text and 3:1 for large text, which means
            18px bold or 24px regular and above. Level AAA asks for 7:1 and 4.5:1.
          </li>
          <li>
            <strong>Where to check it.</strong> Use the WebAIM
            contrast checker for two hex values, the Chrome or Firefox element inspector
            for a live page, or the accessibility panel in Figma. All of them are free
            and take seconds.
          </li>
          <li>
            <strong>Both matter, separately.</strong> A page
            can read at sixth-grade level and still be unreadable in 12px light grey.
            Contrast is a display problem, while this tool checks the writing.
          </li>
        </ItemList>
      </SplitSection>

      <SplitSection eyebrow="Compared" title="Compared with the Hemingway readability checker">
        <Prose>
          <p>
            Most people mean Hemingway when they search for a readability checker, and it
            is good at what it does. It highlights problems as you draft, grades each
            sentence in place and gives you one grade number to aim at. If you write
            inside its editor, keep doing that.
          </p>
          <p>
            Know the differences before you pick. Hemingway gives one grade, while this
            tool gives all six scores a client or style guide might ask for and also
            accepts a URL. Hemingway sells a desktop app, and this tool is free online
            with no upsell. Many people should draft in Hemingway and then measure here.
          </p>
          <p>
            This tool also does something most editor checkers do not: it scores pasted
            text in your own browser and never sends it anywhere. That matters for an
            unpublished announcement, a client draft or anything under embargo.
          </p>
        </Prose>
      </SplitSection>

      <Limits tone="tint">
        <li>
          <strong>English only.</strong> Every formula
          here was built for English, and so were the syllable rules, the passive
          patterns and the adverb test. Text in other languages gets a number that
          means nothing.
        </li>
        <li>
          <strong>It measures structure, not clarity.</strong>{" "}
          It only looks at sentence length and word length, so confused thinking in
          short sentences still scores well. That is a limit of the method, not a bug.
        </li>
        <li>
          <strong>Passive detection is a pattern match.</strong>{" "}
          It looks for a form of to be followed by a past participle. That catches
          most passives, but it also catches phrases like was tired and is interested,
          which are not passive, so read each flagged phrase before you change it.
        </li>
        <li>
          <strong>No grammar or spelling check.</strong>{" "}
          It has no tone score, sentiment analysis or AI rewriting either, because it
          only measures how hard your writing is to read.
        </li>
        <li>
          <strong>It saves nothing.</strong> There is no
          account, history or link to share, so copy or download the report if you
          want to keep it.
        </li>
      </Limits>

      <ToolFaq faqs={faqs} />

      <ToolNextStep tone="tint" title="Readable is one of several things a page has to be">
        <p>
          Search engines also have to find and list it, and it should not send readers
          to dead links. The{" "}
          <Link href="/tools/seo-audit">free SEO audit tool</Link> checks titles,
          canonical tags, redirects, schema and AI crawler access across your site. The{" "}
          <Link href="/tools/broken-link-checker">broken link checker</Link> finds the
          dead links readers hit halfway down your page.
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
              name: "Meelu Free Readability Checker",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                "Flesch Reading Ease score on a banded 0-100 gauge",
                "Flesch-Kincaid grade level with the audience it corresponds to",
                "Automated Readability Index, Gunning Fog, SMOG and Coleman-Liau",
                "Scores a live page by URL, paragraph by paragraph, hardest first",
                "Word, sentence, paragraph, syllable and character counts",
                "Long sentences, complex words, passive voice and adverbs listed by sentence",
                "Recommendations linked to the sentences that caused them",
                "Scores in the browser and never uploads pasted text",
                "Copy report, text export and CSV export",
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
              name: "How to check the readability of a piece of writing",
              description:
                "Paste text into a readability checker and read the Flesch score and grade level, then edit the sentences behind them.",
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
                  name: "Readability checker",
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
