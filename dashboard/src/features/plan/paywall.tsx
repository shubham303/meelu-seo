"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Check, Sparkles } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Page } from "@/components/page";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { Button, Dialog } from "@/components/ui";
import { DESK_DOES } from "@/features/desks/desk-info";
import { PLAN_HREF, usePlan } from "./plan";
import { usePlanDetails } from "./plan-api";
import { onPaywall } from "./paywall-signal";

interface PaidRoute {
  prefix: string;
  desks: string[];
  title: string;
  subtitle: string;
  does: string;
}

function deskSentence(desk: DeskId): string {
  const does = DESK_DOES[desk];
  return `The ${DESK_LABEL[desk]} desk ${does.charAt(0).toLowerCase()}${does.slice(1)}`;
}

const PAID_ROUTES: PaidRoute[] = [
  {
    prefix: "/dashboard/suggestions",
    desks: ["seo", "technical-seo", "internal-links", "backlinks", "local-seo"],
    title: "Suggestions",
    subtitle: "Your agents find things to fix and improve, and nothing changes on your site until you say yes.",
    does: "Your agents look at your site every day and bring you the changes worth making, each with the data behind it.",
  },
  {
    prefix: "/dashboard/insights",
    desks: ["analytics"],
    title: "Insights",
    subtitle: "Meelu's analysts look at your data and note what they find, with the evidence for each insight.",
    does: deskSentence("analytics"),
  },
  {
    prefix: "/dashboard/search",
    desks: ["seo"],
    title: "Search",
    subtitle: "See how people find your site on Google. Meelu updates this every day from Search Console.",
    does: deskSentence("seo"),
  },
  {
    prefix: "/dashboard/competitors",
    desks: ["seo"],
    title: "Competitors",
    subtitle: "See the sites you compete with on Google, where they beat you, and which of their pages win.",
    does: "Meelu finds the sites that rank for the same searches as you and shows where they are ahead.",
  },
  {
    prefix: "/dashboard/traffic",
    desks: ["analytics"],
    title: "Traffic",
    subtitle: "See who visits your site, where they come from and what changed, using data from Google Analytics.",
    does: deskSentence("analytics"),
  },
  {
    prefix: "/dashboard/report",
    desks: ["seo", "analytics"],
    title: "Progress report",
    subtitle: "See how your site grew since you started with Meelu.",
    does: "The progress report shows how your clicks from Google and your visits changed over time, and what caused it.",
  },
  {
    prefix: "/dashboard/backlinks",
    desks: ["backlinks"],
    title: "Backlinks",
    subtitle: "See the websites that link to you and the ones that could, because links from trusted sites help you rank.",
    does: deskSentence("backlinks"),
  },
  {
    prefix: "/dashboard/content",
    desks: ["content"],
    title: "Content",
    subtitle: "Write the pages for your website here, and publish them yourself.",
    does: "The Content desk helps you plan, write and check the pages for your website.",
  },
  {
    prefix: "/dashboard/ai-search",
    desks: ["geo"],
    title: "AI search",
    subtitle: "Do ChatGPT, Claude and Google's AI answers recommend you? Meelu asks them your buyers' questions.",
    does: deskSentence("geo"),
  },
  {
    prefix: "/dashboard/local",
    desks: ["local-seo"],
    title: "Local",
    subtitle: "This is the Google Business Profile people see on Google Maps.",
    does: deskSentence("local-seo"),
  },
  {
    prefix: "/dashboard/social",
    desks: ["social"],
    title: "Social",
    subtitle: "See your X and LinkedIn posts in one place and write new ones with Meelu.",
    does: deskSentence("social"),
  },
];

function paidRouteOf(pathname: string): PaidRoute | undefined {
  return PAID_ROUTES.find((r) => pathname === r.prefix || pathname.startsWith(`${r.prefix}/`));
}

const PRIMARY =
  "inline-flex min-h-10 items-center justify-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi";

function PlanPerks() {
  const { data: plan } = usePlanDetails();
  const paid = (plan?.plans ?? []).filter((p) => p.key !== "free");
  const maxSites = Math.max(0, ...paid.map((p) => p.maxSites));
  const maxPages = Math.max(0, ...paid.map((p) => p.pagesPerSite));
  const perks = [
    "Credits every month for writing with Meelu, chatting with it and looking up search data.",
    "Every desk and all of its agents, which check your site on their own and report back.",
    maxSites > 0 && maxPages > 0
      ? `Up to ${maxSites} websites, with up to ${maxPages.toLocaleString("en-US")} pages checked on each.`
      : "More websites, and more pages checked on each one.",
  ];
  return (
    <ul className="flex flex-col gap-2">
      {perks.map((perk) => (
        <li key={perk} className="flex items-start gap-2 text-sm text-sub">
          <Check size={16} className="mt-0.5 shrink-0 text-accent" aria-hidden />
          <span>{perk}</span>
        </li>
      ))}
    </ul>
  );
}

function PaywallPanel({ route }: { route: PaidRoute }) {
  return (
    <section className="flex flex-col items-start gap-4 rounded-[18px] border border-accent/20 bg-gradient-to-br from-accent-soft to-panel p-6 sm:p-8">
      <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-panel text-accent shadow-sm">
        <Sparkles size={20} aria-hidden />
      </span>
      <div className="max-w-xl">
        <h2 className="font-display text-xl font-bold text-ink">{route.title} comes with a paid plan</h2>
        <p className="mt-2 text-[15px] text-sub">
          {route.does} Pick a plan and Meelu starts on it for your website right away.
        </p>
      </div>
      <PlanPerks />
      <Link href={PLAN_HREF} className={PRIMARY}>
        See plans
      </Link>
    </section>
  );
}

export function PlanGate({ children }: { children: ReactNode }) {
  const { hasDesk } = usePlan();
  const pathname = usePathname();
  const route = paidRouteOf(pathname);
  if (!route || route.desks.some(hasDesk)) return <>{children}</>;
  return (
    <PageEnter>
      <Page title={route.title} subtitle={route.subtitle}>
        <PaywallPanel route={route} />
      </Page>
    </PageEnter>
  );
}

export function PaywallDialog() {
  const { ai } = usePlan();
  const [open, setOpen] = useState(false);

  useEffect(
    () =>
      onPaywall(() => {
        if (!ai) setOpen(true);
      }),
    [ai],
  );

  const close = () => setOpen(false);

  return (
    <Dialog
      open={open}
      onClose={close}
      title="Available on paid plans"
      actions={
        <>
          <Button variant="ghost" onClick={close}>
            Not now
          </Button>
          <Link href={PLAN_HREF} onClick={close} className={PRIMARY}>
            See plans
          </Link>
        </>
      }
    >
      <div className="flex flex-col gap-4">
        <p>This is part of the paid plans, and Meelu can do it for you as soon as you pick one.</p>
        <PlanPerks />
      </div>
    </Dialog>
  );
}
