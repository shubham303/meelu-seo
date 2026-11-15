import type { Metadata } from "next";
import Link from "next/link";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";
import {
  LegalEmail,
  LegalList,
  LegalPage,
  LegalSection,
  legalJsonLd,
  legalLinkClass,
} from "@/components/legal-page";

const title = "Terms of Service";
const path = "/terms";
const description =
  "The terms for using the Meelu web app, your Meelu account and plan, the meelu.tech website and its free tools.";

const EFFECTIVE = "2026-11-15";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: `${site.url}${path}` },
  openGraph: pageOpenGraph({ title, description, url: `${site.url}${path}`, type: "website" }),
};

const sections = [
  { id: "agreement", label: "1. Agreement" },
  { id: "service", label: "2. The service" },
  { id: "account", label: "3. Your account" },
  { id: "plan", label: "4. Plans and payments" },
  { id: "your-data", label: "5. Your data" },
  { id: "connections", label: "6. Connected services" },
  { id: "ai-output", label: "7. AI output and suggestions" },
  { id: "acceptable-use", label: "8. Acceptable use" },
  { id: "ip", label: "9. Our property" },
  { id: "termination", label: "10. Ending your use" },
  { id: "disclaimer", label: "11. Disclaimer" },
  { id: "liability", label: "12. Limitation of liability" },
  { id: "law", label: "13. Governing law" },
  { id: "changes", label: "14. Changes" },
  { id: "contact", label: "15. Contact" },
] as const;

export default function TermsPage() {
  return (
    <LegalPage
      title={title}
      intro="These terms cover the Meelu web app, your Meelu account and plan, and the meelu.tech website with its free tools. They are short and in plain English."
      effective={EFFECTIVE}
      sections={sections}
      jsonLd={legalJsonLd({ title, path, description, effective: EFFECTIVE })}
    >
      <LegalSection id="agreement" heading="1. Agreement">
        <p>
          Meelu is run by {site.author.name} as a sole proprietor, based in India
          (&ldquo;Meelu&rdquo;, &ldquo;we&rdquo;, &ldquo;us&rdquo;). By creating an account,
          using the app or using this website, you agree to these terms and to our{" "}
          <Link href="/privacy" className={legalLinkClass}>
            Privacy Policy
          </Link>
          . If you do not agree, do not use Meelu. If you use Meelu for a company, you confirm
          you may accept these terms for it.
        </p>
      </LegalSection>

      <LegalSection id="service" heading="2. The service">
        <p>
          Meelu is a web app with an AI assistant for digital marketing. It crawls your
          website, reads the Google Search Console and Google Analytics data you connect, tracks
          keywords, drafts web pages and suggests improvements. This website also offers free
          marketing tools that need no account.
        </p>
        <p>
          Meelu is in early access. Features may change, and we may add, change or remove parts
          of the service at any time.
        </p>
      </LegalSection>

      <LegalSection id="account" heading="3. Your account">
        <LegalList>
          <li>You must be at least 18 years old to create an account.</li>
          <li>Give a real email address and keep your password secure.</li>
          <li>You are responsible for everything done with your account.</li>
          <li>Tell us at once if you think someone else has used it.</li>
        </LegalList>
      </LegalSection>

      <LegalSection id="plan" heading="4. Plans and payments">
        <LegalList>
          <li>
            Meelu has a Free plan and paid plans, billed monthly or yearly. Each plan sets how many
            websites you can add, how many pages Meelu keeps and tracks for each website, and how
            many credits you get each month. Current plans and prices are on
            the{" "}
            <Link href="/pricing" className={legalLinkClass}>
              pricing page
            </Link>
            .
          </li>
          <li>
            The Free plan needs no card. Paid plans include every desk, and anything outside your
            plan is hidden in the app.
          </li>
          <li>
            Your plan price pays for the platform, and each plan adds credits to your balance every
            billing month, including on yearly plans. Credits pay only for outside services Meelu
            uses for you, such as AI models, web search and SEO data, and they have no cash value.
            Unused plan credits carry over, up to three months&apos; worth. Credits you buy never
            expire, and we spend your plan credits first. When your balance reaches zero, work that
            uses outside services pauses until your plan adds more credits, you buy more or you
            upgrade.
          </li>
          <li>
            An upgrade applies right away, and we charge the prorated difference for the rest of the
            current period. A downgrade applies at your next renewal. When you cancel, your plan
            stays on until the end of the period you paid for, and then your account moves to the
            Free plan. We do not refund the rest of a period, except where the law requires a refund
            or we charged you in error.
          </li>
          <li>
            If you need more websites than our largest plan allows, contact us at {site.email}.
          </li>
          <li>
            Payments are processed by Dodo Payments, which acts as the merchant of record and
            handles tax on your purchase.
          </li>
          <li>
            We may change prices. A change does not affect a period you already paid for.
          </li>
        </LegalList>
      </LegalSection>

      <LegalSection id="your-data" heading="5. Your data">
        <p>
          You own the data and content you bring to Meelu and the content Meelu drafts for you.
          You give us permission to store and process it only as needed to run the service for
          you, as described in the Privacy Policy.
        </p>
        <p>
          You must have the right to use what you add. Only add websites you own or are
          authorised to work on.
        </p>
      </LegalSection>

      <LegalSection id="connections" heading="6. Connected services">
        <p>
          When you connect Google Search Console, Google Analytics or another service, you
          authorise Meelu to read your data from it on your behalf. Your use of those services
          stays under their own terms. You can disconnect them at any time in the app.
        </p>
      </LegalSection>

      <LegalSection id="ai-output" heading="7. AI output and suggestions">
        <p>
          Meelu uses AI models and third-party data. Their output can be wrong, incomplete or
          out of date. Meelu suggests; you decide. It does not change your website on its own,
          and you are responsible for checking anything before you publish or act on it.
        </p>
        <p>
          Meelu and its free tools are not legal, financial or professional advice. Do not use
          the AI content detector as the only basis for a decision about a person.
        </p>
      </LegalSection>

      <LegalSection id="acceptable-use" heading="8. Acceptable use">
        <p>You agree not to:</p>
        <LegalList>
          <li>crawl or analyse websites you have no right to, or break any law using Meelu;</li>
          <li>use Meelu to create spam, malware, or unlawful, misleading or infringing content;</li>
          <li>
            try to get around plan limits, credit limits, rate limits or security, or access other
            users&rsquo; data;
          </li>
          <li>overload, disrupt, or scrape the service or this website in bulk;</li>
          <li>resell the service or pass it off as your own.</li>
        </LegalList>
        <p>
          If you find a security issue, please report it to <LegalEmail /> instead of using it.
        </p>
      </LegalSection>

      <LegalSection id="ip" heading="9. Our property">
        <p>
          The Meelu name, logo, app and website belong to us. These terms do not give you any right to our brand.
        </p>
      </LegalSection>

      <LegalSection id="termination" heading="10. Ending your use">
        <p>
          You can stop using Meelu at any time and ask us to delete your account. We may suspend
          or close an account that breaks these terms or puts the service or other users at risk.
          If we close the service for reasons other than your breach, we will refund the unused
          part of your current billing period.
        </p>
      </LegalSection>

      <LegalSection id="disclaimer" heading="11. Disclaimer">
        <p>
          Meelu is provided &ldquo;as is&rdquo; and &ldquo;as available&rdquo;, without
          warranties of any kind, to the fullest extent the law allows. We do not promise that it
          will be uninterrupted, error-free, or that it will improve your rankings or traffic.
        </p>
      </LegalSection>

      <LegalSection id="liability" heading="12. Limitation of liability">
        <p>
          To the fullest extent the law allows, we are not liable for indirect or consequential
          losses, or for lost profits, revenue, data or goodwill. Our total liability for any
          claim is limited to the amount you paid us in the 12 months before the claim. Nothing
          here limits liability that cannot be limited by law.
        </p>
      </LegalSection>

      <LegalSection id="law" heading="13. Governing law">
        <p>
          These terms are governed by the laws of India. The courts of Pune, Maharashtra have
          jurisdiction over any dispute, without removing any right you have as a consumer to
          bring a claim where you live.
        </p>
      </LegalSection>

      <LegalSection id="changes" heading="14. Changes">
        <p>
          We may update these terms. The date at the top shows the current version. For
          important changes we will tell you by email or in the app before they take effect.
          Using Meelu after a change means you accept the new terms.
        </p>
      </LegalSection>

      <LegalSection id="contact" heading="15. Contact">
        <p>
          {site.author.name}, Meelu &mdash; <LegalEmail />
        </p>
      </LegalSection>
    </LegalPage>
  );
}
