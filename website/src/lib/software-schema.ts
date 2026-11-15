import { site } from "@/lib/site";
import { formatCount, plans, websitesLabel } from "@/lib/plans";

const planOffers = plans.map((plan) => ({
  "@type": "Offer",
  name: plan.name,
  url: `${site.url}/pricing`,
  price: plan.monthlyCents / 100,
  priceCurrency: "USD",
  description: `${plan.summary} ${websitesLabel(plan.maxWebsites)}, ${formatCount(plan.pagesPerWebsite)} pages per website and ${formatCount(plan.monthlyCredits)} credits a month.`,
  priceSpecification: [
    {
      "@type": "UnitPriceSpecification",
      price: plan.monthlyCents / 100,
      priceCurrency: "USD",
      unitCode: "MON",
      unitText: "month",
    },
    {
      "@type": "UnitPriceSpecification",
      price: plan.yearlyCents / 100,
      priceCurrency: "USD",
      unitCode: "ANN",
      unitText: "year",
    },
  ],
}));

const softwareApplicationSchema = {
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "@id": `${site.url}/#software`,
  name: site.name,
  description: site.description,
  url: site.url,
  applicationCategory: "BusinessApplication",
  operatingSystem: "Web browser",
  publisher: { "@id": `${site.url}/#organization` },
  offers: planOffers,
};

export const softwareApplicationJson = JSON.stringify(softwareApplicationSchema);
