import type { Metadata } from "next";
import { Activity, ChartLine, Eye, MessageCircle, PenLine, ShieldCheck } from "lucide-react";
import Image from "next/image";
import { SocialDemo } from "@/components/feature/demos/social";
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

export const metadata: Metadata = featureMetadata("social-media");

const faqs = [
  {
    q: "Which platforms does Meelu support?",
    a: "Meelu works with X and LinkedIn. Each website connects its own accounts, and the sign-in is handled by Composio, which stores the login.",
  },
  {
    q: "Does Meelu post for me?",
    a: "Meelu posts only after you approve the exact text. It never posts on its own, and it has no scheduler that posts while you are away.",
  },
  {
    q: "Can I post images or video?",
    a: "Not yet. Posts are text for now, and they can include links to your site.",
  },
  {
    q: "Why does LinkedIn show only reactions?",
    a: "LinkedIn only shares the reaction count for personal posts, and it keeps comments, reposts and impressions for its approved partners.",
  },
  {
    q: "How does Meelu know a post brought visits?",
    a: "Meelu compares the time of each post with the visits Google Analytics recorded from that platform. This shows a link rather than proof, and when two posts go out close together Meelu cannot tell them apart.",
  },
  {
    q: "Does Meelu track posts I made outside Meelu?",
    a: "No. Meelu only tracks the posts you publish from Meelu.",
  },
];

function PostsVisual() {
  const posts = [
    { icon: "x", text: "We cut our invoice time from 2 hours to 10 minutes…", numbers: "1,240 views · 36 likes", visits: "+212%", good: true },
    { icon: "linkedin", text: "Three things I learned billing 40 clients a month…", numbers: "58 reactions", visits: "+64%", good: true },
    { icon: "x", text: "New: send a reminder with one click.", numbers: "410 views · 9 likes", visits: "No change", good: false },
  ];
  return (
    <MockCard>
      <div className="mb-4 flex items-center justify-between gap-3">
        <b className="font-display text-lg">Your posts</b>
        <span className="text-xs text-faint">Visits from Google Analytics</span>
      </div>
      <div className="flex flex-col gap-2.5">
        {posts.map((post) => (
          <div key={post.text} className="flex items-center gap-3 rounded-xl border border-edge bg-bg px-3.5 py-3">
            <span className="flex size-8 flex-none items-center justify-center rounded-lg border border-edge bg-white">
              <Image src={`/brand/${post.icon}.svg`} alt="" width={14} height={14} />
            </span>
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-semibold">{post.text}</div>
              <div className="text-xs text-faint">{post.numbers}</div>
            </div>
            <span
              className={`flex-none rounded-full px-2.5 py-0.5 text-xs font-bold ${post.good ? "bg-[#ecfdf5] text-good" : "bg-panel2 text-faint"}`}
            >
              {post.visits}
            </span>
          </div>
        ))}
      </div>
      <p className="mt-4 rounded-xl bg-accent-soft px-3.5 py-2.5 text-sm text-accent-hi">
        Posts with a how-to link brought more visits than product news, but this rests on only three posts, so
        treat it as a weak signal.
      </p>
    </MockCard>
  );
}

export default function SocialMediaPage() {
  return (
    <div className="overflow-hidden bg-white text-ink">
      <FeatureSchema slug="social-media" faqs={faqs} />
      <FeatureHero
        badge="AI social media agent for X and LinkedIn"
        title={
          <>
            Post on X and LinkedIn, <span className="text-accent">and see what it brings.</span>
          </>
        }
        lead={
          <p>
            Meelu writes posts with you in your own voice and publishes only the exact text you approve. After that, it
            tracks how each post does and compares it with the visits to your website.
          </p>
        }
        points={[
          "Posts go out from your own X and LinkedIn accounts",
          "Nothing is posted without your OK",
          "Visits come from your own Google Analytics",
        ]}
        demo={<SocialDemo />}
      />
      <TrustLine
        apps={[
          { name: "X", icon: "x" },
          { name: "LinkedIn", icon: "linkedin" },
          { name: "Google Analytics", icon: "googleanalytics" },
        ]}
      />
      <ProblemSection
        title="Posting is easy, but knowing if it works is not."
        problems={[
          {
            title: "A blank box every time",
            body: "You know you should post this week, but you are not sure what to say.",
          },
          {
            title: "Likes are not customers",
            body: "A post gets likes, yet you cannot tell whether anyone went on to visit your site.",
          },
          {
            title: "Bots that post for you",
            body: "Some tools post on their own, and one wrong post then speaks for you in public.",
          },
        ]}
      />
      <HowItWorks
        title="Write together, approve, then learn."
        steps={[
          {
            title: "Connect your accounts",
            body: "Connect X and LinkedIn for your website by signing in to each one once in your browser.",
          },
          {
            title: "Write with Meelu",
            body: "Tell Meelu what you want to say or paste a rough draft, and it writes the post in your voice for you to edit.",
          },
          {
            title: "Approve and track",
            body: "When you are happy with the text, post it and confirm. Meelu then tracks the post's numbers and compares them with your visits.",
          },
        ]}
      />
      <FeatureBlocks
        title="Everything that happens after you hit post."
        items={[
          {
            icon: PenLine,
            title: "Drafts in your voice",
            body: "Meelu writes from your idea or your draft and keeps each post within the platform's length limit.",
            tone: { bg: "#fdf2f8", fg: "#be185d" },
          },
          {
            icon: ShieldCheck,
            title: "Only what you approve",
            body: "Meelu publishes the exact text you approved and never posts anything on its own.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Eye,
            title: "Numbers for every post",
            body: "On X you see views, likes, replies, reposts, quotes and bookmarks, and on LinkedIn you see reactions.",
          },
          {
            icon: ChartLine,
            title: "Visits from each platform",
            body: "Meelu reads the visits Google Analytics recorded from X and LinkedIn and shows which posts lined up with more visits.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: Activity,
            title: "Weekly post check",
            body: "When the Analytics desk is on, Meelu checks every week whether your posts bring visits, searches or sign-ups.",
            tone: { bg: "#f1f5f9", fg: "#334155" },
          },
          {
            icon: MessageCircle,
            title: "Ask what worked",
            body: "You can ask Meelu in chat which posts did best and which platform works better for your business.",
          },
        ]}
      />
      <Spotlight
        tone="tint"
        eyebrow="Posts and visits"
        title="Find the posts that bring people to your site."
        lead={
          <p>
            Meelu lines up each post with the visits Google Analytics recorded from that platform. This shows a link
            rather than proof, and Meelu tells you when there is too little data to trust.
          </p>
        }
        points={[
          "Posts sent close together are hard to tell apart",
          "A pattern from only a few posts is weak",
          "Google Analytics needs to be connected",
        ]}
        visual={<PostsVisual />}
      />
      <ControlSection
        lead="Your accounts speak for you, so nothing goes out until you say so."
        does={[
          "Writes posts with you",
          "Publishes the exact text you approved",
          "Tracks every post you publish from Meelu",
          "Compares your posts with your Analytics visits",
        ]}
        doesNot={[
          "Post on its own or on a schedule",
          "Post images or video yet",
          "Watch other people's posts",
          "Find people to follow or contact",
        ]}
      />
      <FeatureFaq faqs={faqs} docsHref={`${site.docsUrl}/social`} />
      <PartOfMeelu current="social-media" />
      <FinalCta
        title="Write your next post with Meelu."
        lead="Sign in, connect X or LinkedIn and draft your first post together."
      />
    </div>
  );
}
