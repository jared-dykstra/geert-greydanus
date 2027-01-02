# Geert Greydanus archive

The research timeline of Geert Greydanus (1899–1965), published with GitHub Pages, and copies of the sources it cites.

## Source of truth

- **The HTML is the source of truth.** That means `index.html`, plus what `tools/page.py` inserts into it: the sections in `tools/sections/` and the map built from `tools/map/stops.json`. Edit these.
- **`people/` and `sitemap.xml` are generated.** `tools/people.py` (run by `tools/page.py`) cuts each person's page from the laid-out `index.html`. To add or change a person page, edit the `PEOPLE` list there; to change its text, edit the timeline.
- **`graph.html` is generated** by `tools/graph.py` (run by `tools/page.py`) from `tools/graph_data.py`. See [Keep the connections graph in step](#keep-the-connections-graph-in-step).
- **The old Claude Doc is retired.** Do not copy content from it or from an export of it; this repository supersedes it.

## Keep the PDF in step

`geert-greydanus-timeline.pdf` is printed from `index.html` and must always match it. After any change to the page, run the steps that apply, in this order:

1. If you changed `tools/map/stops.json` or `tools/map/build_map.mjs`, run `cd tools/map && npm install && npm run build`.
2. Always run `tools/build_pdf.sh`. It runs `tools/page.py` first, which re-inserts `tools/sections/` and stamps "Last updated" under the title with the current UTC time, then prints the PDF.

Commit the PDF in the same commit as the change. Never edit the PDF by hand, and never replace it with a PDF exported from anywhere else.

Every PR must carry a fresh "Last updated" stamp and a rebuilt PDF, so readers can tell whether their copy is current. Run `tools/build_pdf.sh` as the last step before the final push.

## Keep the connections graph in step

`graph.html` shows who was connected to whom. Its data, `tools/graph_data.py`, is written by hand from the timeline, so every PR that changes the timeline must check it:

1. `tools/build_pdf.sh` lists every part of the timeline whose text or links are new, gone or changed, with the connections that cite it, and every entry in `tools/graph_data.py` that has not been reviewed as it stands. Compare each one with `tools/graph_data.py`.
2. Correct what no longer holds. Add new people and connections, each with the rows that say it, its months and the sources that support it themselves. Give only months the timeline states, not ones worked out from an age or a year. Where sources differ, say so in the entry. Remove what the timeline no longer supports.
3. Only then run `python3 tools/graph.py --reviewed`, and commit `graph.html` and `tools/graph/reviewed.json`. Never run `--reviewed` just to make the check pass. In the PR description, say what was compared and what changed in the graph.

The pull-request check fails until this is done. The rules under [Sources](#sources) apply to the graph too: no connection may rest only on Hoekstra, and someone in the People table who cannot be drawn goes in `NOT_DRAWN` with the reason.

## Writing

- **State the facts as they are now known.** When a check settles a question, rewrite the text as the fact.
- **Leave out research history.** That includes dated follow-ups, "done" or "answered" notes, "last updated" lines in the text and earlier readings set beside corrected ones. (The single generated stamp under the title is the exception.)
- **Show genuine disagreement.** Where sources still disagree, give each version with its source.
- **Cite every claim.** Link to the local copy in `drive/`, `sources/` or `web/` when one exists.

- **Accuracy over brevity.** Repeating a fact in two sections (e.g. the main timeline and the Yad Vashem resubmission section) is fine. In reviews, lead with claims that are unsupported, contradicted or misquoted. Raise duplication only when the copies have drifted apart or contradict each other.

## Sources

- **Keep a local copy and the original link.** Save every source under `drive/`, `sources/` or `web/`. Link the local copy and put the external URL in `data-original="…"`. The repository must still stand if outside links die.
  - Exception: where a source's terms forbid republishing, cite it without a copy. Copyrighted books are cited by page. Leo Palache's USC Shoah Foundation testimony (VHA 4503) is cited by tape and timecode, linking to https://vha.usc.edu/testimony/4503, and paraphrased. Never commit a transcript of it.
- **Don't cite Jurjen Hoekstra.** He is a family researcher, not an authority. This covers his 2013 life story, the 2020 booklet, his Yad Vashem report and the English "Story of the life". Where he names a source (for example a newspaper in his appendix or a facsimile of a document), cite that source instead. Remove existing references to him; don't keep them with a "cites no source" note. A claim that rests only on Hoekstra has no citation: find another source or drop it. Acknowledging his research, or describing his Yad Vashem proposal as a document, is not a citation.
- **Prefer official records:** camp and transport records, museum figures, police documents, the 1952 Stichting letters.
- **`drive/INDEX.md` says what each family-paper file is.** The filenames are Drive IDs, and the scans can't be searched as text. Check the index before opening scans, and add a row when you add a file to `drive/`.

## Pull requests

When a PR's findings come from someone's book, papers or help, name the person and the work in the PR title. Start the description with a "Source:" section: author, title, publisher, year, plus search terms. Separate what came from the source itself from what its leads turned up elsewhere. The owner searches PRs later to thank contributors.

## Publishing

- **No paid services.** No custom domain, subscription or renewal. The archive must keep working after its owner is gone, with nobody maintaining it. Use the free `github.io` address. Free permanent archives (Zenodo, the Internet Archive, Software Heritage) are good additions.
- `.github/workflows/pages.yml` deploys to GitHub Pages on every push to `main`. A deploy sometimes stalls at "syncing files" and times out after 10 minutes. If it does, re-run it from Actions → Publish site → Run workflow.
