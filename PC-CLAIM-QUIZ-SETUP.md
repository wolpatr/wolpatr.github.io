# PC-claim study quiz: public link setup

The portfolio links the pc-claim project to its existing static study quiz at:

**https://wolpatr.github.io/pc-claim-intake-api/**

A sibling task owns publishing that page from `wolpatr/pc-claim-intake-api`.
This file records the manual steps to take only if that page is not live yet.

## Current state

- The pc-claim repo contains the quiz as plain HTML, CSS, and JavaScript under `quiz/` (no build step, no server, no network calls).
- When this portfolio was built, the GitHub Pages API for `wolpatr/pc-claim-intake-api` returned 404, so the public URL may still be pending.
- The portfolio link is already the contract above; nothing else in this repo needs to change once the quiz page deploys.

## Manual steps if the quiz URL is not live

1. Open the `wolpatr/pc-claim-intake-api` repository on GitHub.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Confirm the repo publishes the contents of `quiz/` as the site root, so that
   `https://wolpatr.github.io/pc-claim-intake-api/` serves `quiz/index.html`
   (including `quiz/app.js`, `quiz/questions.js`, and `quiz/styles.css`).
5. Run or re-run the Pages workflow, then open the URL above and confirm the quiz loads and a round can be completed.
6. No follow-up is needed in this portfolio repo: the "Try the quiz" action already points at the URL.

## Guardrail

The public quiz stays static and offline. Do not add a field that asks visitors to
enter an API key or any other credential; the portfolio and quiz must stay
credential-free.
