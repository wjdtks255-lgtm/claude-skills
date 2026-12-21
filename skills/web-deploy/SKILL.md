---
name: web-deploy
description: "Deploy and check web apps on Vercel or Cloudflare Pages: git-connected or CLI deploy, env vars and secrets, custom domains, post-deploy smoke test on desktop and phone. 배포/웹사이트 올리기."
---

# Web deploy (Vercel, Cloudflare Pages)

Done means: the live URL opens, works on a phone, and `scripts/smoke.js` passes. Not "the CLI said success".

## 1. Before deploying
- Find the build: `package.json` scripts (`build`, output `dist/`, `build/`, `.next/`, `out/`), or a plain static folder (no build).
- Build locally once and fix errors there (`squeeze.py run -- npm run build`). Serve the output (`npx serve dist` or `python3 -m http.server`) and run the smoke test on `http://127.0.0.1:PORT` first.
- Secrets: never in the repo, the bundle or client-side code. Public keys (Supabase anon key, Firebase web config) may ship to the browser; service keys, bot tokens, exchange API keys must live in a server function's env vars.
- Check `<meta name="viewport" content="width=device-width, initial-scale=1">` and that nothing is wider than the phone screen.

## 2. Deploy: pick one path
**A. Git-connected (preferred, no token in the session).** The project is linked to a GitHub repo in the Vercel / Cloudflare dashboard. Push to the production branch; the platform builds. Preview deploys come from other branches/PRs. Find the URL from the deploy status on the commit (`gh api repos/OWNER/REPO/commits/SHA/status` or `/deployments`) or the project's known domain.

**B. CLI.**
- Vercel: `npx vercel deploy --prod --yes --token "$VERCEL_TOKEN"` (first time: `npx vercel link`). Env vars: `npx vercel env add NAME production`.
- Cloudflare Pages: `npx wrangler pages deploy DIR --project-name NAME --branch main`. Env vars/secrets: `npx wrangler pages secret put NAME --project-name NAME`. Functions go in `functions/`.
- In a Claude Code cloud session the API token is a **network secret** on the environment (Vercel: host `api.vercel.com`; Cloudflare: `api.cloudflare.com`). The proxy injects it, so pass a dummy value (`VERCEL_TOKEN=dummy`, `CLOUDFLARE_API_TOKEN=dummy`) and never ask the user to paste a token in chat. If the host is blocked or no secret exists, ask for it with the credential tool, once.
- On the user's own PC the CLIs use their own login (`vercel login`, `wrangler login`).

## 3. After deploying (always)
```
node <skill-dir>/scripts/smoke.js https://SITE [--paths /,/page2] [--expect "text that must appear"] --out smoke
```
Opens each path on desktop and phone; fails on HTTP errors, JS errors, 4xx/5xx or failed requests, missing viewport tag, horizontal overflow, missing expected text, or > 8 s load. Lines marked `~ host blocked from this machine` are this sandbox's network, not site bugs: say so. Look at the screenshots before reporting.

Report: live URL, what changed, smoke result (pass/fail lines), anything not verified.

## 4. Common fixes
- 404 on refresh in a SPA: Vercel `vercel.json` `{"rewrites":[{"source":"/(.*)","destination":"/index.html"}]}`; Cloudflare Pages `_redirects` with `/* /index.html 200`.
- Works locally, blank in prod: wrong base path (Vite `base`), env var missing in production scope, or a build-time env var not prefixed (`VITE_`, `NEXT_PUBLIC_`).
- Old version still showing: hard refresh, check the deploy finished and the domain points to the right project; service workers cache aggressively.
- CORS errors calling an API: call it from a server function instead of the browser (also keeps the key secret).
- Custom domain: add it in the project, then the DNS record the dashboard shows (CNAME to `cname.vercel-dns.com` / the `pages.dev` host); HTTPS is automatic once DNS resolves.

## 5. Rollback
Vercel: promote the previous deployment (`npx vercel rollback` or dashboard). Cloudflare Pages: dashboard → Deployments → previous → Rollback. Or revert the commit and push (path A).
