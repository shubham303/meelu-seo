# Self-hosting Meelu

Run your own Meelu server and connect the Meelu desktop app to it. Billing is
off on a self-hosted server: there are no credits and no daily site charge. You
pay your vendors (OpenRouter, DataForSEO, Composio) directly with your own keys.

If you would rather not run a server, the hosted version at
[meelu.tech](https://meelu.tech) is $15 a month and we keep it up to date.

## What you need

- A Linux VPS with Docker, at least 4 GB of RAM and 2 CPUs. 8 GB is more
  comfortable once the embedding model loads.
- Two hostnames pointing at the server, for example `meelu.example.com` for the
  app and `agent.example.com` for the agent server.
- An [OpenRouter](https://openrouter.ai/keys) key. Meelu uses it for every LLM
  call.
- A [Parallel](https://platform.parallel.ai) key. The agent uses it to search
  the web.
- Optional: a [DataForSEO](https://app.dataforseo.com/api-access) account for
  keyword and SERP data, a [Composio](https://platform.composio.dev) key for the
  email, CMS, CRM, docs and social desks, and a [Resend](https://resend.com) key
  to email sign-in codes.

You don't need a Google Cloud project. Search Console and Google Analytics
connect inside the desktop app, and their tokens never reach your server.

## Option A: plain Docker with automatic HTTPS

This runs every service plus Caddy, which gets TLS certificates for both
hostnames by itself. Ports 80 and 443 must be open.

```bash
git clone https://github.com/shubham303/meelu.git
cd meelu/selfhost
cp .env.example .env
```

Fill in `.env`. Make each password and the auth secret with
`openssl rand -hex 32`. Put your own email in `AUTH_ALLOWED_EMAILS`, so no one
else can sign up on your server and spend your API keys.

```bash
docker compose -f docker-compose.yml -f caddy.yml up -d --build
```

The first build takes 5 to 10 minutes. Check that everything is up:

```bash
docker compose ps
curl https://meelu.example.com/api/v1/server
```

The last command should print your agent address.

## Option B: Coolify

1. In Coolify, add a new resource: **Public Repository**, URL
   `https://github.com/shubham303/meelu`, branch `main`.
2. Build pack **Docker Compose**, base directory `/selfhost`, compose file
   `/docker-compose.yml`. Don't add `caddy.yml`, because Coolify runs its own
   proxy.
3. Set the domains: `dashboard` → `https://meelu.example.com:3000` and
   `agent` → `https://agent.example.com:8484`.
4. Add the variables from `.env.example` under **Environment Variables**.
5. Deploy.

To deploy every new release on its own, fork the repo, connect the fork through
Coolify's GitHub App and turn on auto deploy. Then click **Sync fork** on GitHub
when you want the latest code.

## Connect the app

1. Install Meelu from [meelu.tech/download](https://meelu.tech/download) or the
   Microsoft Store.
2. Open **File → Meelu server…**. If the app shows "Connecting to Meelu…", click
   **Use a different server** instead.
3. Enter `https://meelu.example.com` and click **Connect**. The app restarts on
   your server.
4. Sign up with an email from `AUTH_ALLOWED_EMAILS`.

Without `RESEND_API_KEY`, the 6-digit code is not emailed. Read it from the
logs:

```bash
docker compose logs dashboard | grep code
```

To go back to the hosted server, open **File → Meelu server…** and click
**Use Meelu's server**.

## Updating

Plain Docker:

```bash
./update.sh
```

It pulls the latest code, rebuilds and restarts. Database migrations run on
their own before the api starts. To update every night, add it to cron:

```cron
0 4 * * * /path/to/meelu/selfhost/update.sh >> /var/log/meelu-update.log 2>&1
```

Coolify: click **Redeploy**, or use auto deploy from a fork as described above.

## Backups

Everything lives in the `pgdata` volume. Back it up with a nightly dump:

```bash
docker compose exec -T postgres pg_dumpall -U meelu | gzip > meelu-$(date +%F).sql.gz
```

Coolify can also run scheduled backups to S3 from the database settings.

## Troubleshooting

- **The app says it can't reach the server.** Open
  `https://meelu.example.com/api/v1/server` in a browser. If it doesn't load,
  check DNS and that ports 80 and 443 are open.
- **"does not say where its agent server is".** `AGENT_DOMAIN` is empty. Set it
  and restart.
- **The agent fails with a host error.** The agent hostname in DNS must match
  `AGENT_DOMAIN` exactly.
- **Sign-up says only listed emails may sign up.** Add the email to
  `AUTH_ALLOWED_EMAILS` and restart the dashboard.
- **Logs:** `docker compose logs -f api agent dashboard`.
