# Portfolio

The personal portfolio site of **FemBoyGamerTechGuy** — live at
[https://femboygamertechguy.github.io/Portfolio/](https://femboygamertechguy.github.io/Portfolio/).

Plain HTML, CSS and JavaScript. No build step, no frameworks, no external
fonts, no cookies or trackers. English version at `/`, Romanian version at
`/ro/`.

## Structure

```
index.html              English page
ro/index.html           Romanian page
assets/css/style.css    the whole stylesheet (dark + light themes)
assets/js/main.js       theme toggle (OS preference by default, remembered choice)
favicon.svg
scripts/check_site.py   the HTML / link / anchor checker used by CI
.github/workflows/      check.yml (every push) and deploy.yml (check + Pages deploy)
```

## How it is deployed

Every push to `main` runs two GitHub Actions workflows:

1. **check** — `scripts/check_site.py` validates that every HTML file has
   balanced tags, every internal link resolves to a real file, every anchor
   target exists, and no absolute internal paths are used (the site is served
   from `/Portfolio/`, so all internal paths must be relative). External links
   are checked best-effort and only produce warnings, so CI never goes red
   because someone else's server hiccuped.
2. **deploy** — runs the same checks, then publishes the site with
   `actions/deploy-pages`.

> One-time setup note: GitHub does not let a workflow create the Pages site
> itself, so the very first time, open **Settings → Pages → Build and
> deployment → Source** and pick **GitHub Actions**. Every deploy after that
> is automatic on push to `main`.

## Local preview

No tooling needed:

```sh
python3 -m http.server 8000
# open http://localhost:8000/         (English)
# open http://localhost:8000/ro/      (Romanian)
```

To re-run the link checker locally:

```sh
python scripts/check_site.py
python scripts/check_site.py --external
```

## Notes

- All internal paths are relative on purpose, so the site works identically
  under `http://localhost:8000/` and under the GitHub Pages base path
  `/Portfolio/`.
- The dark/light toggle follows the OS preference until you pick a side;
  the choice is stored in `localStorage` and survives reloads.
- Repo and site contain only the public handle, email and GitHub links —
  no real names, addresses or phone numbers.
