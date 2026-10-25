# Meelu

Meelu is an open source desktop app that helps you grow the organic traffic of
your own website. It crawls your site, reads your Search Console and Google
Analytics data, and tells you what to fix and why. Nothing changes on your site
until you approve it.

[Try the demo](https://meelu.tech/demo) ·
[Download the app](https://meelu.tech/download) ·
[Self-host it](selfhost/README.md)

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
- **Social Listening:** finds public threads where people ask about your topic.
- **Find Leads:** finds people who could use what you sell.
- **Analytics and Reports:** answers questions about your data and saves the
  answer as a report.

Every suggestion shows the data it came from. You approve it, edit it or
reject it. In your CMS and CRM, Meelu only saves drafts. An email or a reply
to a thread goes out only after you approve it.

## Hosted or self-hosted

- **Hosted:** download the app for macOS or Windows at
  [meelu.tech](https://meelu.tech). $15 a month, nothing to run.
- **Self-hosted:** free. Run the server on your own VPS with your own
  OpenRouter key, then point the same app at it.

```bash
git clone https://github.com/shubham303/meelu.git && cd meelu/selfhost
cp .env.example .env   # add your hostnames, passwords and OpenRouter key
docker compose -f docker-compose.yml -f caddy.yml up -d --build
```

[selfhost/README.md](selfhost/README.md) has the full guide, including Coolify.

## What is in this repo

| Folder       | What it is                                                                 |
| ------------ | -------------------------------------------------------------------------- |
| `api/`       | Backend (Python, FastAPI, Postgres). Also runs the agent server and the embedding worker. |
| `dashboard/` | Web UI (Next.js) that the app renders.                                     |
| `app/`       | Electron desktop app: crawling, Search Console and GA sync, and the agent harness. |
| `selfhost/`  | Docker Compose setup for running your own server.                         |
| `website/`   | The marketing site at meelu.tech. Separate from the product.              |

[CLAUDE.md](CLAUDE.md) explains the architecture and the rules the code follows.
[DOCKER.md](DOCKER.md) covers running everything locally for development.

## Contributing

Bug reports and ideas are welcome in
[issues](https://github.com/shubham303/meelu/issues). For code, see
[CONTRIBUTING.md](CONTRIBUTING.md). Pull requests need to accept the
contribution license terms there.

If Meelu is useful to you, a star helps other people find it.

## License

[GNU AGPL v3](LICENSE). You can use, change and host Meelu, including for your
business. If you run a modified version as a service for others, you must
publish your changes under the same license.
