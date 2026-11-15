const local = process.env.NODE_ENV === "development";

export const site = {
  name: "Meelu",
  tagline: "Your website's growth team",
  description:
    "Meelu's agents check your site, your Google data and your competitors every few days, then tell you in plain words what to fix, what to write and who to ask for a link. You approve every change.",
  url:
    process.env.NEXT_PUBLIC_SITE_URL ??
    (local ? "http://localhost:3001" : "https://www.meelu.tech"),
  appUrl:
    process.env.NEXT_PUBLIC_APP_URL ??
    (local ? "http://localhost:3000" : "https://ui.meelu.tech"),
  docsUrl:
    process.env.NEXT_PUBLIC_DOCS_URL ??
    (local ? "http://docs.localhost:3001" : "https://docs.meelu.tech"),
  twitter: "https://x.com/shubham_19hshs",
  email: "hello@meelu.tech",
  legalEmail: "randiveshubham3@gmail.com",
  author: { name: "Shubham Randive", url: "https://github.com/shubham303" },
};
