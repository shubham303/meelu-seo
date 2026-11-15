import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  Download,
  Lock,
  MessageSquareWarning,
  Scale,
  Sparkles,
  Zap,
} from "lucide-react";
import { ReviewSentimentAnalyzer } from "@/components/sentiment/analyzer-tool";
import {
  FeatureGrid,
  Limits,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/review-sentiment-analyzer`;

const title = "Free Review Sentiment Analysis — What Customers Hate";
const description =
  "Upload a CSV or paste a reviews page URL to see each review marked positive, negative or neutral, along with your top complaints. It is free and needs no sign-up.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "sentiment analysis tool",
    "free sentiment analysis tool",
    "review sentiment analysis",
    "customer review sentiment analysis",
    "sentiment analysis of customer reviews",
    "product review sentiment analysis",
    "csv sentiment analysis",
    "bulk sentiment analysis",
    "sentiment analysis online",
    "sentiment analyzer",
    "text sentiment analysis",
    "analyse customer feedback",
    "amazon review sentiment analysis",
    "google review sentiment analysis",
    "survey response sentiment analysis",
    "nps comment analysis",
    "analyse reviews from a url",
    "sentiment analysis from a web page",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is sentiment analysis?",
    a: "Sentiment analysis is a computer sorting text into positive, negative or neutral. People use it on reviews, survey answers, support tickets and social posts, because it turns thousands of comments into numbers you can track. Most tools also give each comment a score, often between -1 and +1, which lets you rank the strongest complaints and the strongest praise.",
  },
  {
    q: "How does sentiment analysis work?",
    a: "There are two main ways. The first uses a word list in which each word has a positive or negative score, adjusts for words like “not” and “very” and for punctuation, and then adds the scores up. The second uses a machine learning model that has learned from thousands of labelled examples and reads the whole sentence at once. Word lists are fast and easy to check, while models handle subtle meaning better but are harder to explain.",
  },
  {
    q: "How accurate is sentiment analysis?",
    a: "On short product reviews, tools usually agree with people 80-85% of the time, and large language models reach the low 90s on clean English text. People only agree with each other 80-90% of the time, so that is roughly the limit. Accuracy drops on sarcasm, on mixed reviews that praise one thing and criticise another, on industry jargon and on comparisons like “better than the last one”. Trust the overall trend, and treat each single row as a suggestion.",
  },
  {
    q: "What is a good sentiment score?",
    a: "For customer reviews, 70-80% positive is normal and healthy, because most people who write reviews are either happy or furious. Below 60% positive usually means a real problem with the product or the delivery. The trend matters more than the number, so a ten-point drop in a month tells you more than the score itself. Comparing your own product groups with each other also tells you more than any industry average.",
  },
  {
    q: "What is the difference between sentiment analysis and NPS?",
    a: "With NPS the customer gives you the score, while sentiment analysis works out a score from what they wrote. NPS asks how likely someone is to recommend you on a scale from 0 to 10 and sorts people into promoters, passives and detractors. Sentiment analysis reads the written comment, which is where the reason lives. The two work well together, because the score shows how bad things are and the comments show why, so run sentiment analysis on your NPS comments to connect them.",
  },
  {
    q: "How do you analyse customer reviews at scale?",
    a: "Export the reviews with one comment per row, score each one, and then group them by something you can act on, such as product, month, channel or star rating. Look at the differences between groups rather than the overall average. The words that show up far more often in negative reviews are your themes. Then read the best and worst reviews yourself, because the scores only show you where to look and the fix almost always comes from the actual words. The tool on this page does the first step for you.",
  },
  {
    q: "Can sentiment analysis detect sarcasm?",
    a: "Mostly not. “Great, another broken zip” uses only positive words, so word-list tools score it positive, and trained models get it wrong more often than not too. Tests show much lower accuracy on sarcasm than on normal reviews. The practical answer is to read the best and worst reviews yourself and compare the score with the star rating when you have one. A few wrong labels will not change a total built from thousands of reviews.",
  },
  {
    q: "What is the difference between sentiment analysis and emotion detection?",
    a: "Sentiment analysis puts text on one scale from negative to positive, while emotion detection names a feeling such as anger, joy, sadness, fear, surprise or disgust. Two reviews can be equally negative, and emotion detection can tell you that one writer is furious while the other is disappointed. Emotion models are less accurate, though, because the feelings overlap and people label them differently. Start with sentiment, and add emotion only if the difference would change what you do.",
  },
];

const highlights = [
  {
    icon: Scale,
    title: "Neutral is allowed to be neutral",
    body: "A review that just says when the parcel arrived is neither praise nor a complaint, so the tool marks it neutral instead of forcing it onto one side to make the chart look tidy.",
  },
  {
    icon: Zap,
    title: "The whole file, instantly",
    body: "There is no queue and no charge per review, and the tool usually finishes the file by the time you let go of the mouse.",
  },
  {
    icon: Lock,
    title: "Your file never leaves the tab",
    body: "The tool reads and scores your file in your browser. Customer comments are often personal data, so they stay on your machine and never pass through someone else's server.",
  },
  {
    icon: Sparkles,
    title: "You can see why it decided that",
    body: "Each review shows the words that made it positive or negative, so you can check the reasoning and disagree when it gets one wrong.",
  },
  {
    icon: MessageSquareWarning,
    title: "Finds the five-star complaints",
    body: "When your file has star ratings, the tool finds the reviews where the stars and the words do not match. That list is often the most useful part of the file.",
  },
  {
    icon: Download,
    title: "Export to CSV without signing up",
    body: "You can download every row with its label and score, plus a summary of the counts and key words, and open it in Excel, Sheets or Numbers.",
  },
];

const steps = [
  {
    name: "Export your reviews to CSV",
    text: "Export them from Shopify, Trustpilot, Google Business, Zendesk, a survey tool or your own database, with the review text in one column. A star rating column helps, but you do not need one.",
  },
  {
    name: "Drop the file on the box",
    text: "The tool finds the review column on its own and scores every row here in your browser, without uploading anything. If it picks the wrong column, change it and the results update right away. If you paste a URL into the review box, the tool notices and offers to fetch the page instead.",
  },
  {
    name: "Or skip the export and paste the URL",
    text: "Give it the address of a reviews page and we fetch it once, remove the menus and scripts, and score each passage as its own review, because a page of reviews holds many opinions rather than one. The tool lists every passage with its score, so you can see exactly what it read.",
  },
  {
    name: "Work from the negatives and the mismatches",
    text: "Filter to the negative reviews and read the most common complaint words, then check the rows where the stars and the words disagree. When you are done, download the CSV and send it to whoever owns the fix.",
  },
];

export default function ReviewSentimentPage() {
  return (
    <div>
      <ToolHero
        crumb="Review sentiment analysis"
        title="Free review sentiment analysis"
        intro={
          <p>
            When you have hundreds of reviews and nobody has time to read them,
            upload a CSV with the review text in one column, paste a single review or
            enter the address of a reviews page. The tool marks each review positive,
            negative or neutral and ranks the complaints by how often they come up,
            and you get a CSV to send to whoever owns the fix. The scoring runs in your
            browser, so your file never leaves your machine. Our server only fetches a
            URL you give it, because a browser cannot read another site&rsquo;s page
            on its own.
          </p>
        }
        badges={[
          "No account",
          "Nothing uploaded",
          "Free",
          "Shows its working",
          "CSV export",
        ]}
      >
        <ReviewSentimentAnalyzer />
      </ToolHero>

      <ToolSection
        tone="tint"
        eyebrow="What you get"
        title="What the sentiment analyzer gives you"
      >
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to run sentiment analysis on customer reviews">
        <Steps steps={steps} />
      </ToolSection>

      <Limits tone="tint">
        <li>
          <strong>It cannot read sarcasm.</strong> &ldquo;Brilliant, another
          week without my order&rdquo; scores positive. No sentiment tool reads
          sarcasm well, and one that claims to is measuring something else.
        </li>
        <li>
          <strong>It only reads English.</strong> Reviews in
          other languages get a score that looks confident but means nothing, and
          you get no error, so remove other languages from mixed files first.
        </li>
        <li>
          <strong>It does not split a review into topics.</strong>{" "}
          It judges each review as a whole, so it will not tell you someone was
          &ldquo;happy about delivery, cross about the price&rdquo;. The most common
          words still get you most of the way.
        </li>
        <li>
          <strong>It does not know your product&rsquo;s own words.</strong>{" "}
          Some words mean trouble in your field but are ordinary English, so the tool
          reads them as neutral. Skim the word lists and you will spot them quickly.
        </li>
        <li>
          <strong>It does not store or monitor anything.</strong> The tool
          saves nothing, so there is no history, dashboard or alert when sentiment
          drops. Download the CSV if you want to keep the result.
        </li>
      </Limits>

      <ToolFaq faqs={faqs} />

      <ToolNextStep tone="tint" title="Reviews are one input">
        <p>
          Once you know what customers complain about, check what your site says to
          the people who search for you with the{" "}
          <Link href="/tools/seo-audit">free SEO audit tool</Link> and the{" "}
          <Link href="/tools/broken-link-checker">broken link checker</Link>.
        </p>
        <p>
          All of them are pieces of <Link href="/">Meelu</Link>, a web app whose AI
          agent suggests what to do with your site while you make the decisions.{" "}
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
              name: "Meelu Free Review Sentiment Analysis Tool",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                "Labels every review in a CSV positive, negative or neutral",
                "Finds the review and rating columns for you",
                "Shows the words behind every score",
                "Ranks the complaints and the praise by how often they come up",
                "Flags reviews where the star rating and the wording disagree",
                "Runs entirely in the browser — no upload",
                "CSV export of every row and of the summary",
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
              name: "How to run sentiment analysis on a CSV of customer reviews",
              description:
                "Export your reviews to CSV and drop the file in the browser, then read each review marked positive, negative or neutral.",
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
                  name: "Review sentiment analysis",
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
