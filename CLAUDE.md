# CLAUDE.md: My Friend Fred Research Docs

Read this first. It is the map of the repo. The page list is in [docs/PAGES.md](docs/PAGES.md) and the data sources and gotchas are in [docs/DATA.md](docs/DATA.md). Read those only for the page or dataset you are touching.

## What this is

A static research site for Indianapolis, at https://airesearch.myfriendfred.org. GitHub: `mffred/indy-ai-research-docs`. Vercel project: `indy-ai-research-docs`. The site is plain HTML, CSS and JS. The only server code is in `api/`, plus one gate in `middleware.js`.

## How it is built and deployed

- Sources live in `_src/`. `python3 _src/build.py` writes every page into the repo root (`budget/index.html`, `tif/money/index.html` and so on). Generated files are committed.
- **Never hand-edit a generated `index.html` or `data.json`.** The next build overwrites it. Edit the source or `_src/build.py`, rebuild, commit both.
- Build needs the Python `markdown` package: `pip3 install markdown`.
- Deploy: push to `main`. Vercel publishes it with no build step. Fallback: `npx vercel@latest --prod --yes` from the repo.
- Check that the committed output is current with `python3 _src/build.py && git status --short`. It should show no changes (verified on origin/main, 2026-12-08).
- Tests: `npm test` (65 checks: `/api/crew`, `/api/feedback`, the shared validators, the council vote, budget, contract and roster data, the Flock pages, figures quoted in page text, and page dates). No Google account needed.
- Local preview: `python3 -m http.server 8000` from the repo root. Pages load with a trailing slash locally, so fetch data by absolute path (`/tif/data.json`), never relative.
- `vercel.json` sets clean URLs (no trailing slash), the old `*.vercel.app` redirect, and no-index headers for `/indy-pulse` and the locked `/wn-04ba4ae7` page.

## Repo map

| Path | What it is |
| --- | --- |
| `_src/build.py` | The whole generator (~1,900 lines). Every page's header, menu, footer, notice and data wiring. |
| `_src/<topic>.html` | Page sources. Sections are tagged `data-page="key"`, and `build.py` keeps only the sections for each output page. |
| `_src/<topic>-data/` | Data pipeline for one topic: fetch scripts, parsers, a `build.py` or `make_data.py` that writes `data.json` or `*.csv`. Raw downloads go in a gitignored `raw/` folder. |
| `_src/desktop.html` | The retro desktop (`/desktop`): windows, folders (`FOLDERS`), tours (`TOURS`), dark mode, the Camera and music windows. |
| `_src/*-icons.py` | Original pixel icons for the desktop, each with its own name prefix. |
| `_src/tours.json`, `_src/tour-guide.js` | Guided tours: one list for the home page cards, the on-page tour card (`?tour=roads&stop=2`, built into `assets/tours.js`) and the desktop. Each stop's `at` is the start of a heading, so check it if you rename one. |
| `_src/frame-hosts.json` | Sites the desktop's Browser window may frame. Regenerate with `python3 _src/check-frames.py`. |
| `_src/locate.js` | Shared address lookup. Inlined by `build.py`. Use it for any new address search. |
| `_src/SETUP.md` | One-time Google Sheet and Vercel setup for the crew form. Nothing secret is in it. |
| `assets/` | `pinstripe.css` (theme, loaded last on every page), `site.css` (shared header and footer), `corrections.js` (per-section correction flags), `ambient.js` (music, Web Audio), cursors, favicons. |
| `api/` | Vercel functions: `crew.js` (crew form to a Google Sheet), `feedback.js` (on-page corrections to a Google Sheet), `road-projects.js` (live road-closure feed, cached). |
| `lib/` | Pure validators and the Sheets client, shared by `api/`. `crew-options.json` is the crew form's questions; the page and the server both read it. |
| `middleware.js` | Signs in the single allowed Google account for `/indy-pulse` (fails closed). |
| `games/` | Hand-written games (2048, FreeCell, Snake, Zork). Not built. |
| `.github/ISSUE_TEMPLATE/` | `correction.yml` (the GitHub correction form, label `correction`) and `news-link.yml` (label `news-link`). |

## Adding a page (checklist)

1. **Source.** Add a section to an existing `_src/<topic>.html` with `data-page="key"`, or create a new source file. Keep the Pinstripe structure of the page next to it.
2. **Data.** If it needs data, add or extend the script in `_src/<topic>-data/` and write the output beside the page, so `build.py` can copy it to the site. Assert the printed totals in the script, so a bad parse fails loudly.
3. **Build block.** Add the page to `build.py`: a `*_PAGES` entry (or a direct `theme(...)` write), a `*_UPDATED` date, and `notice()` and `foot()` calls. Pages that are not on the site menu still need them.
4. **Menu.** Add it to `NAV_GROUPS` (the site menu) and, if it belongs on the home page, to `HOME_GROUPS`. Use an existing group if one fits.
5. **Desktop.** Add the page to its folder in `FOLDERS` in `_src/desktop.html` under the matching heading, and add an icon in the topic's `*-icons.py` if needed.
6. **Subnav.** If the topic has tabs, add it to its subnav list (`budget_subnav`, `police_subnav`, `flock_tabs`, and the `TIF`, `TS`, `PW`, `CT`, `CE` lists).
7. **Build, check, then commit.** Run `python3 _src/build.py`, then `npm test` if you touched `api/` or `lib/`. Load the page locally (desktop and a narrow phone width, and the menu). Update `docs/PAGES.md`.
8. Do not commit or push until Fred says "commit and push". Show him the diff first.

## Conventions

- **Neutral research.** Research pages state facts with sources and say what the data cannot show. Campaign framing belongs only on the home page. Do not add it to a research page.
- **Sources on every section.** Each figure links to the public record it came from, with a `srcline`. Say how to find the record when the source site cannot be deep-linked.
- **AI notice and corrections.** Document pages carry `notice()` (the AI-draft notice) and a correction flag on each section (`assets/corrections.js`). Use `data-feedback="Section"` on any link that should open the on-page feedback form.
- **"Paid for by" line.** Site pages carry it. Games, `/indy-pulse` and the locked page do not.
- **Dates.** Each topic has an `*_UPDATED` constant in `build.py`. Bump it when the data changes.
- **Addresses.** Use `_src/locate.js` (IndyComposite). `Locators/IndyAddresses` returns the wrong street for some addresses, so use it only for suggestions.
- **No officer names, no personal data.** Police pages show counts. Contacts for councilors come from `_src/council-data/contacts.json`.
- **Accessibility.** Keep tables readable on phones (the `.fold` pattern and the narrow-width chart layouts already exist), and give icon-only controls aria-labels.
- **Fred's working rules** are in the user's own memory, not here. Summary: one page at a time, verify the change yourself, wait for "commit and push" before any commit or push.

## Environment variables (names only, never values)

- Crew form: `GOOGLE_SERVICE_ACCOUNT_EMAIL`, `GOOGLE_PRIVATE_KEY`, `GOOGLE_SHEET_ID`, optional `GOOGLE_SHEET_TAB` (default `Responses`).
- Feedback form: the same service account, with `FEEDBACK_SHEET_ID` and optional `FEEDBACK_SHEET_TAB` (default `Feedback`).
- `/indy-pulse`: `INDY_PULSE_GOOGLE_CLIENT_ID`, `INDY_PULSE_GOOGLE_CLIENT_SECRET`, `INDY_PULSE_ALLOWED_EMAIL`, `INDY_PULSE_SESSION_SECRET`.
- Local work: copy `.env.example` to `.env.local` (gitignored). Never commit real values.

## Git

- `main` deploys. Work on a branch, open a PR, merge when Fred says so.
- Several old local branches hold unmerged work. Check `git log origin/main..<branch>` before you assume a branch is done.
- Commit messages and PR descriptions end with the attribution lines the session asks for.
