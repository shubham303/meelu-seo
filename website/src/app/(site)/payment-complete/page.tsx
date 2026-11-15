import type { Metadata } from "next";
import { CircleCheck, CircleX } from "lucide-react";

export const metadata: Metadata = {
  title: "You're subscribed",
  robots: { index: false, follow: false },
};

export default async function PaymentCompletePage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string }>;
}) {
  const { status } = await searchParams;
  const failed = status === "failed" || status === "cancelled";

  return (
    <section className="mx-auto flex w-full max-w-xl flex-col items-center px-6 py-24 text-center">
      {failed ? (
        <CircleX size={40} className="text-bad" />
      ) : (
        <CircleCheck size={40} className="text-accent" />
      )}
      <h1 className="mt-6 font-display text-3xl tracking-tight text-ink">
        {failed ? "The payment did not go through" : "You're subscribed"}
      </h1>
      <p className="mt-4 text-base text-sub text-pretty">
        {failed
          ? "You were not charged. Go back to Meelu and try again from the Plan page in Settings."
          : "Payment received, and your plan is on. You can close this tab and go back to Meelu, where your new plan shows up in a few seconds."}
      </p>
    </section>
  );
}
