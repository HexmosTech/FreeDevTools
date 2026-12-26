# Deployment

How FreeDevTools gets to production and how its caches work. For running it on your machine, see
[local-setup.md](local-setup.md).

_Last checked against the code and the live server: 26 December 2026._

## Short version

Deploys are **manual**. Merging to `main` does not deploy (the old GitHub Actions files in `.github/workflows.bak`
are turned off).

```bash
# On your machine, if CSS, JS or page layout changed. Commit the result.
make bump-version

# On the server, as the ubuntu user
cd ~/FreeDevTools
git pull
cd frontend
make start-prod

# When the static pages are finished (about 15 minutes)
make purge-cloudflare-cache
```

| Step | Automatic? |
|---|---|
| Pull the new code | No, run `git pull` |
| Build and restart | Yes, by `make start-prod` |
| Regenerate sitemaps | Yes, in the background |
| Clear and regenerate static pages | Yes, in the background |
| Clear the Cloudflare cache | **No**, run `make purge-cloudflare-cache` |
| Clear visitors' browser caches | **Not possible** from the server, see [Caches](#caches) |

## What `make start-prod` does

1. Builds the templates, CSS, JS and the `bin/fdt-binary` program. The old site keeps running during the build.
2. Stops the old server and starts the new one with `pmdaemon` (process name `fdt-4321`). This is a short outage.
3. Replaces `/var/www/freedevtools-static` with the new `assets/` folder. Nginx serves CSS and JS from there.
4. Regenerates the sitemaps in the background. Log: `sitemap-generation.log`.
5. Deletes and regenerates the static pages in the background. Log: `deployment.log`.
   A Discord message is sent when this starts and finishes.

While step 5 runs, a page without a static file is built on request, so the site keeps working.

If `package.json` changed, run `npm install` before `make start-prod`.

### Options

| Command | Use it when |
|---|---|
| `make start-prod` | Normal deploy. Always use this if the shared layout, header, footer or titles changed |
| `make start-prod STATIC_SECTION=tldr` | Only one section changed |
| `make start-prod SKIP_STATIC_DEPLOY=1` | Quick restart, keep the current static pages |
| `make start-prod SKIP_SITEMAP=1` | Skip the sitemaps |
| `make start-prod-binary` | Restart without building |

## Regenerating static pages by hand

You only need this if you want new pages without a deploy.

```bash
make static-generation-all      # everything
make static-generation-tldr     # one section
```

| Section | Pages | Time on the server |
|---|---|---|
| `man-pages` | 124,948 | 7m 7s |
| `svg-icons` | 55,976 | 1m 15s |
| `installerpedia` | 26,910 | 56s |
| `png-icons` | 55,976 | 53s |
| `mcp` | 13,720 | 46s |
| `emojis` | 12,060 | 21s |
| `tldr` | 6,370 | 8s |
| `cheatsheets` | 1,202 | 2s |

These are from the deploy on 25 December 2026, which took about 13 minutes in total. The static folder is about 10 GB,
so check free space with `df -h /` first.

Tool pages (`/t/`), the homepage and other small pages have no generator. They are saved the first time someone opens them.

For one Installerpedia page: `make refresh-installerpedia-item ITEM=<slug>`.

## Caches

A page can be stored in three places. Nginx does **not** store pages; it only passes them on.

| Where | How long | Cleared by |
|---|---|---|
| Static files in `frontend/static/` | Until deleted | `make start-prod` |
| Cloudflare | Up to 1 year | `make purge-cloudflare-cache` |
| The visitor's browser | Pages are rechecked on every visit; other files up to 1 year | `make bump-version`, then deploy |

- **Pages (addresses ending in `/`):** browsers recheck on every visit and Cloudflare keeps a copy for up to a year.
  This is set in `cmd/middleware/cache_headers.go`. The page `ETag` includes the app version, so run `make bump-version`
  for every release.
  `/pro/` and `/api/` pages are never stored.
- **CSS, JS and images:** Nginx sets a 1-year, `immutable` cache. `make bump-version` changes the address of files whose
  links include the app version, such as `output.css`, so browsers download them again.

### Clearing Cloudflare

```bash
make purge-cloudflare-cache     # everything
make purge-cf-urls URLS="https://hexmos.com/freedevtools/t/ https://hexmos.com/freedevtools/c/"
```

`purge-cloudflare-cache` clears the **whole hexmos.com zone**, not only FreeDevTools. It reads its token from
`fdt-dev.toml`, also on the server.

Clear Cloudflare **after** the static pages are finished. If you do it earlier, Cloudflare can store old or half-updated
pages again.

## Scheduled jobs on the server

| Time (IST) | Job |
|---|---|
| 5:00 AM | Updates Installerpedia GitHub trend data |
| 6:00 PM | Installerpedia database backup |

**The 6:00 PM backup can also deploy.** When the database has changed, it saves a new version, commits and pushes
the new number in `db.toml`, and runs `make start-prod STATIC_SECTION=installerpedia`. That builds whatever code is on the server, so do not
leave unfinished code pulled there. It does not clear Cloudflare. Avoid deploying around that time.

## Database updates

1. Upload the new version with `make start-b2m` and update `db.toml`.
2. On the server, `git pull`, then use `make start-b2m` to download that version.
3. Run `make start-prod STATIC_SECTION=<section>`, then clear Cloudflare.

> **Never run `make sync-db-to-local` on the server.** It deletes every file in `db/all_dbs/` that is not in B2, including
> Installerpedia changes that have not been uploaded yet.

## Check a deploy

```bash
pmdaemon list                         # fdt-4321 should be online
make logs                             # live server log
tail -c 300 deployment.log            # static page progress
curl -sI https://hexmos.com/freedevtools/t/ | grep -iE 'HTTP|age|cf-cache-status'
```

After clearing Cloudflare, the first request should show `cf-cache-status: MISS` or a small `age`.
Use a private browser window, because your normal one may show an old copy.

## Undo a deploy

Revert the bad commit on `main`, then deploy as usual:

```bash
git revert <commit>     # on your machine, then push
```

If a database version was the problem, put the old filename back in `db.toml`. Old versions stay in `db/all_dbs/`.

## Known problems

- **Some CSS and JS links have no version**, such as `header.css` and `search_bar.js`. Returning visitors can keep the old
  copy for up to a year, even after `make bump-version`.
- **Some visitors can still see old pages** if they saved them before this caching change, until they refresh.
- **SVG and TLDR addresses without the final `/`** still get the one-year browser cache.
- **Some section names do not match their folders.** Clearing `cheatsheets`, `svg-icons`, `png-icons` or `tools` misses the
  real folders (`c`, `svg_icons`, `png_icons`, `t`). Generating still overwrites the first three. For tool pages, use a full
  `make start-prod`.
- **`STATIC_SECTION=tools` does nothing** and still reports success, because no such generator exists.
  `STATIC_SECTION=blog` is rejected. Use a full deploy for both.
- **`make init-rclone` fails** with a shell syntax error. See [local-setup.md](local-setup.md#connecting-rclone).
