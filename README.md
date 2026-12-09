# My Friend Fred Research Docs

Research pages about Indianapolis government, built from public records, with each figure linked to its source. Live at https://airesearch.myfriendfred.org.

This README is a short guide for people. For work on the code, read:

- [CLAUDE.md](CLAUDE.md): repo map, build and deploy, how to add a page, conventions.
- [docs/PAGES.md](docs/PAGES.md): every page, its source file and its data script.
- [docs/DATA.md](docs/DATA.md): data sources and the gotchas that have already cost time.

## Run it locally

```bash
cd ~/Projects/indy-ai-docs   # or wherever the repo is
pip3 install markdown        # once
python3 _src/build.py        # regenerates every page from _src/
python3 -m http.server 8000  # then open http://localhost:8000
```

The generated HTML is committed, and Vercel serves it as is. Run `npm install` and `npm test` if you work on the crew or feedback functions in `api/` and `lib/`.

## Deploy

Push to `main`. Vercel publishes it. Fallback: `npx vercel@latest --prod --yes` from the repo.

## Corrections

Every document page has a correction flag on each section. The flag opens a form that sends the correction to a private Google Sheet, or to a GitHub issue if the form fails. You can also open a [correction issue](https://github.com/mffred/indy-ai-research-docs/issues/new?template=correction.yml) directly. Reader suggestions for news links use the `news-link` template.

## Notes

These pages were drafted with an AI assistant from public records and news reports. They are research drafts, not expert analysis. Figures are spot-checked against the source, and each page says what the data cannot show.
