# Meelu

Meelu is a desktop app that helps you grow the organic traffic of
your own website. It crawls your site, reads your Search Console and Google
Analytics data, and tells you what to fix and why. Nothing changes on your site
until you approve it.

[Try the demo](https://meelu.tech/demo) ·
[Download the app](https://meelu.tech/download) ·
[Follow me on X](https://x.com/shubham_19hshs)

![The Meelu overview page with search data, pages that moved and suggestions waiting for review](.github/assets/overview.png)

## What it does

- **Site:** crawls every page and finds broken links, missing tags, pages
  that render badly on mobile, and pages that should link to each other.
- **SEO:** shows what changed in Search Console, keywords you almost rank for,
  and pages that compete for the same search.
- **GEO:** checks whether AI search answers cite your pages for the questions
  your customers ask.
- **Content:** drafts and checks pages for your site, each with a target
  keyword, title, meta description and internal links.
- **Analytics and Reports:** answers questions about your data and saves the
  answer as a report.

Every suggestion shows the data it came from. You approve it, edit it or
reject it. In your CMS and CRM, Meelu only saves drafts. An email or a reply
to a thread goes out only after you approve it.

## What is in this repo

| Folder       | What it is                                                                 |
| ------------ | -------------------------------------------------------------------------- |
| `api/`       | Backend (Python, FastAPI, Postgres). Also runs the agent server and the embedding worker. |
| `dashboard/` | Web UI (Next.js) that the app renders.                                     |
| `app/`       | Electron desktop app: crawling, Search Console and GA sync, and the agent harness. |
| `website/`   | The marketing site at meelu.tech. Separate from the product.              |

[CLAUDE.md](CLAUDE.md) explains the architecture and the rules the code follows.
[DOCKER.md](DOCKER.md) covers running everything locally for development.

## License

Proprietary. Copyright (c) 2026 Shubham Randive. All rights reserved. See
[LICENSE](LICENSE).
