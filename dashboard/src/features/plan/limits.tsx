"use client";

import Link from "next/link";
import { Button, Dialog } from "@/components/ui";
import { CONTACT_EMAIL, PLAN_HREF } from "./plan";
import { onTopPlan, usePlanDetails } from "./plan-api";

const ACTION =
  "inline-flex items-center justify-center rounded-lg bg-accent px-3.5 py-2 text-sm font-medium text-white hover:bg-accent-hi";

export function SiteLimitDialog({
  open,
  message,
  onClose,
}: {
  open: boolean;
  message?: string | null;
  onClose: () => void;
}) {
  const { data: plan } = usePlanDetails();
  const email = plan?.contactEmail || CONTACT_EMAIL;
  const max = plan?.maxSites;
  const top = plan ? onTopPlan(plan) : false;

  const title = top
    ? max
      ? `Need more than ${max} websites? Contact us`
      : "Need more websites? Contact us"
    : "Upgrade for more websites";
  const body =
    message ??
    (top
      ? `Write to us at ${email} and we will set up more websites for you.`
      : max
        ? `Your plan allows ${max} ${max === 1 ? "website" : "websites"}, and a bigger plan lets you add more.`
        : "A bigger plan lets you add more websites.");

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={title}
      actions={
        <>
          <Button variant="ghost" onClick={onClose}>
            Close
          </Button>
          {top ? (
            <a href={`mailto:${email}?subject=${encodeURIComponent("More websites on Meelu")}`} className={ACTION}>
              Email {email}
            </a>
          ) : (
            <Link href={PLAN_HREF} onClick={onClose} className={ACTION}>
              See plans
            </Link>
          )}
        </>
      }
    >
      {body}
    </Dialog>
  );
}

export function UpgradeLink({ className, credits = false }: { className?: string; credits?: boolean }) {
  const { data: plan } = usePlanDetails();
  if (!plan || (!credits && onTopPlan(plan))) return null;
  return (
    <Link href={PLAN_HREF} className={className ?? "font-semibold text-accent-hi hover:underline"}>
      {credits ? "Get more credits" : "Upgrade"}
    </Link>
  );
}
