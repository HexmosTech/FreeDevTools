# Local setup

How to run FreeDevTools on your own machine. For releasing to production, see [deployment.md](deployment.md).

_Last checked against the code: 26 December 2026._

## What you need

| Tool | Notes |
|---|---|
| Go | 1.24.4 or newer (see `frontend/go.mod`) |
| Node.js and npm | 18 or newer (production runs 18) |
| make, curl, lsof | Used by the Makefile |
| rclone | Downloads the databases from Backblaze B2 |
| Disk space | About 6 GB for the databases |

You also need two private files from a maintainer. Neither is in git:

| File (in `frontend/`) | What it holds |
|---|---|
| `.env` | `NODE_ENV=dev`, `B2_ACCOUNT_ID`, `B2_APPLICATION_KEY` |
| `fdt-dev.toml` | Site address, port, PostgreSQL login, search and Cloudflare keys, ad settings |

`NODE_ENV` in `.env` picks the config file: `dev` loads `fdt-dev.toml`, `prod` loads `fdt-prod.toml`.

> **Careful:** the server will not start without a working PostgreSQL connection, and the shared `fdt-dev.toml`
> may point to the **production** database. Viewing pages is safe. Adding bookmarks or using admin pages changes real data.

## First-time setup

Run everything from `frontend/`.

```bash
git clone https://github.com/HexmosTech/FreeDevTools.git
cd FreeDevTools/frontend

# 1. Put .env and fdt-dev.toml here, readable only by you
chmod 600 .env fdt-dev.toml

# 2. Install Go modules, npm packages and the templ tool
make install

# 3. Connect rclone to B2 (see below), then download the databases
make sync-db-to-local
```

### Connecting rclone

`make init-rclone` currently stops with a shell syntax error. Until it is fixed, install
[rclone](https://rclone.org/install/) and create the config yourself:

```bash
set -a; . ./.env; set +a
rclone config create b2-config b2 account "$B2_ACCOUNT_ID" key "$B2_APPLICATION_KEY" hard_delete false > /dev/null
rclone lsd b2-config:hexmos-private/freedevtools/content/
```

> **Careful:** `make sync-db-to-local` makes `db/all_dbs/` match B2 exactly, so it **deletes** local files that are
> not in B2. Copy any database you are editing somewhere else first.

## Run the site

```bash
make run        # build everything once and start the server
make start-dev  # the same, and rebuild when files change
make kill       # stop whatever is using port 4321
```

Open <http://localhost:4321/freedevtools/>.

With `make start-dev`, templates, CSS and JS rebuild on their own. Go files only reload if
[air](https://github.com/air-verse/air) is installed.

Some icons and images look broken locally because they are not in git.
`make sync-public-to-local` downloads them into `public/`.

## After changing files

| You changed | Run |
|---|---|
| `.templ` files | `make generate` |
| `assets/css/input.css` or Tailwind classes | `make build-css` |
| `frontend/**/*.ts` or `.tsx` | `make build-js` |
| `package.json` | `npm install` |

`make run` does the first three for you. The generated `*_templ.go`, `output.css` and `assets/js` files are ignored
by git, so do not commit them.

## Tests

```bash
make test
```

## Static pages locally

Production serves most pages from ready-made files in `frontend/static/`. This is off locally unless
`enable_static_cache = true` is set in `fdt-dev.toml`, so you always see your latest change.

To check what a section will look like in production:

```bash
make static-generation-cheatsheets   # fast, about 1,200 pages
```

Remove the output afterwards with `rm -rf static/freedevtools`.

## Editing a database

Databases are versioned files such as `ipm-db-v262.db`. `frontend/db.toml` says which version is in use.
Use `make start-b2m` to edit them safely, because it locks the file for everyone else.
See the [b2-manager guide](../b2-manager/README.md).
