---
name: publish-claude-session
description: Use when the user wants to publish, export, or share a Claude Code or Codex conversation/session as a standalone web page — e.g. "publish this session", "put this on the sessions site", "deploy this transcript", "export this conversation like last time". Publishes to the claude-sessions-html repo/site.
---

# Publish Agent Session

## Overview

Deploys a standalone HTML export of a conversation to a private, unindexed
Netlify site backed by a private GitHub repo. One page per session, linked
from a shared index.

**Repo:** `hinzed1127/claude-sessions-html` on GitHub (private). Resolve its local path with `python3 ~/bin/agent-skills.py path sessions`.
**Site:** `https://claude-sessions-html.netlify.app`

## When to use

- User asks to "publish", "deploy", or "put up" a session/conversation/transcript
- User wants a shareable link to a past conversation, styled as a chat/document
- User references "the sessions site" or "like the ADO backlog one"

Do NOT use for one-off Artifacts the user just wants to view in-chat — only
when they want it on the dedicated site with a persistent URL.

## Prerequisites check

Resolve the local repository path first. In the examples below, replace `<sessions-repo>` with that path (keep it quoted). If it is missing, run `python3 ~/bin/agent-skills.py setup` to clone the existing GitHub repository.

From the repository directory, run `netlify status` to confirm authentication and the project link. If needed, authenticate with `netlify login` and link the existing project with `netlify link --name claude-sessions-html`. Confirm the link before deploying.

## Steps

1. **Build the HTML page.** Use a readable design (chat-style bubbles, left=assistant/right=user, or whatever the user asks for) to write a
   **complete standalone HTML document** — not a fragment. It MUST include:
   - `<!doctype html><html lang="en"><head>...</head><body>...</body></html>`
   - `<meta charset="utf-8">` as the first tag in `<head>` (prevents mojibake
     regardless of how it's later served)
   - `<meta name="robots" content="noindex, nofollow, noarchive">`
   - `<meta name="viewport" content="width=device-width, initial-scale=1">`
   - A real `<title>`

   Write it to a scratch path first, e.g.
   `/tmp/<slug>.html`.

2. **Pick a slug.** kebab-case, descriptive, e.g. `ado-backlog-review`,
   `auth-refactor-debugging`. This becomes the filename.

3. **Copy into the repo:**
   ```
   cp /tmp/<slug>.html "<sessions-repo>/pages/<slug>.html"
   ```

4. **Register it in the index** using the helper script (handles the HTML
   insertion safely — don't hand-edit `index.html`'s list markup):
   ```
   ~/.agents/skills/publish-claude-session/add-session.sh \
     "<sessions-repo>" "<slug>.html" "<Human-readable title>" [YYYY-MM-DD]
   ```
   Omit the date arg to default to today.

5. **Commit and push:**
   ```
   cd "<sessions-repo>"
   git add pages/<slug>.html index.html
   git commit -m "Add session: <human-readable title>"
   git push
   ```

6. **Deploy to Netlify production:**
   ```
   cd "<sessions-repo>"
   netlify deploy --prod --dir .
   ```

7. **Verify** the deploy actually served correctly before telling the user
   it's done — deploys can lag a few seconds and briefly 404 or serve wrong
   content-type:
   ```
   curl -sI https://claude-sessions-html.netlify.app/pages/<slug>.html | grep -i "^HTTP\|content-type\|x-robots-tag"
   ```
   Expect `HTTP/2 200`, `content-type: text/html`, and
   `x-robots-tag: noindex, nofollow, noarchive`. If not, wait a few seconds
   and retry once before flagging it to the user.

8. Report the final URL: `https://claude-sessions-html.netlify.app/pages/<slug>.html`

## Common mistakes

- **Fragment instead of full document.** An Artifact-style HTML fragment
  (bare `<title>`/`<style>`/body content, no `<html>`/`<head>`/`<body>`) will
  render broken or unstyled when served directly by Netlify — Artifacts wrap
  fragments automatically, Netlify does not. Always emit the full document.
- **Missing `<meta charset="utf-8">`.** Static file servers don't reliably
  send a charset in the `Content-Type` header. Without the meta tag as the
  very first thing in `<head>`, em-dashes/curly-quotes/etc. render as
  mojibake (e.g. `â€"`) on some servers even though Netlify itself sends the
  header correctly. Always include it as defense-in-depth.
- **Hand-editing `index.html`'s `<ul>`.** Use `add-session.sh` — it inserts
  safely and won't duplicate an entry if the page's already listed.
- **Forgetting `--prod`.** Plain `netlify deploy` makes a draft/preview URL,
  not the production site the index page links against.
- **Trusting the deploy immediately.** Netlify's CDN can take a few seconds
  to propagate; a curl right after `deploy --prod` may show stale headers or
  a 404. Re-check once before reporting success.

## Privacy notes

This site is **not access-controlled** — `noindex`/`robots.txt` keep it out
of search engines and crawlers, but the URL is publicly reachable to anyone
who has it. Don't publish anything actually confidential (credentials,
non-public security details, etc.) without asking the user first — this
tradeoff was explicitly discussed and accepted for internal-but-not-secret
content (e.g. public-project ADO ticket numbers).
