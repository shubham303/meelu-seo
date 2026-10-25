# Meelu

Meelu is a desktop app for organic marketing: SEO, content, social listening,
finding leads and AI search visibility, for your own website. It crawls your
site, reads your Search Console and Google Analytics data, and an agent points
out what it finds and why it matters. Nothing changes on your site without your
approval.

- **Hosted:** download the app at [meelu.tech](https://meelu.tech). $15 a
  month, nothing to run.
- **Self-hosted:** run the server yourself for free and connect the same app to
  it. See [selfhost/README.md](selfhost/README.md).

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

See [CONTRIBUTING.md](CONTRIBUTING.md). Pull requests need to accept the
contribution license terms there.

## License

[GNU AGPL v3](LICENSE). You can use, change and host Meelu, including for your
business. If you run a modified version as a service for others, you must
publish your changes under the same license.
