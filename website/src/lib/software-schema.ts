import { site } from "@/lib/site";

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
  offers: {
    "@type": "Offer",
    url: `${site.url}/pricing`,
    priceCurrency: "USD",
    price: 0.5,
    description:
      "$0.50 a day with one website. With 2 to 10 websites, $0.30 a day for each. With 11 or more, $0.20 a day for each. Data and AI services are charged at cost.",
    priceSpecification: {
      "@type": "UnitPriceSpecification",
      price: 0.5,
      priceCurrency: "USD",
      unitText: "day, for one website",
    },
  },
};

export const softwareApplicationJson = JSON.stringify(softwareApplicationSchema);
