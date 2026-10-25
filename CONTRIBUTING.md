# Contributing to Meelu

Thanks for helping. Bug reports, fixes and new integrations are all welcome.

## Before you start

- For anything bigger than a small fix, open an issue first so we can agree on
  the shape before you write it.
- Read [CLAUDE.md](CLAUDE.md). It is the architecture guide for this repo:
  how desks are split, where tools live, and the rules every change follows.
- Run the stack locally with the root `docker-compose.yml` (see
  [DOCKER.md](DOCKER.md)), and the api tests with `cd api && uv run pytest`.

## License of your contribution

Meelu is licensed under the [GNU AGPL v3](LICENSE). We also run a hosted
version at meelu.tech, so we need your permission to use your contribution
there too. By opening a pull request, you agree to the terms below.

1. **Your contribution is AGPL.** You license your contribution to everyone
   under the GNU Affero General Public License v3.
2. **You also grant Shubham Randive a broader license.** You grant Shubham
   Randive, and anyone he transfers the Meelu project to, a perpetual,
   worldwide, non-exclusive, royalty-free, irrevocable license to use, copy,
   modify, sublicense and distribute your contribution under any license
   terms, including terms that are not open source.
3. **Patents.** You grant the same parties a perpetual, worldwide,
   non-exclusive, royalty-free, irrevocable license under any patents you hold
   that your contribution would infringe, to make, use, sell and distribute
   it.
4. **It is yours to give.** You wrote the contribution, or you have the right
   to submit it under these terms. If your employer has rights to your work,
   you have their permission.
5. **You keep your copyright.** This is a license, not a transfer. You can use
   your own contribution however you like.

Each pull request has a checkbox to confirm this. A pull request without it
checked is not merged.
