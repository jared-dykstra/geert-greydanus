# Geert Greydanus (1899–1965): timeline and source archive

**[View the timeline online → jared-dykstra.github.io/geert-greydanus](https://jared-dykstra.github.io/geert-greydanus/)**

**[Download the timeline as a PDF](https://jared-dykstra.github.io/geert-greydanus/geert-greydanus-timeline.pdf)** (for printing or keeping)

The research timeline *Geert Greydanus — Timeline from the Family Papers*, with copies of the sources it cites. It works offline.

Open **`index.html`** in a browser. Links that point to an archived file open the local copy; the original URL is kept in each link's `data-original` attribute. A source index at the bottom of the page lists every link with its local copy, or the reason there is none.

## Contents

| Folder | What is in it |
| --- | --- |
| `index.html` | The timeline, with links to the local copies of its sources. This is the source of truth |
| `geert-greydanus-timeline.pdf` | The same timeline as a PDF, printed from `index.html` by `tools/build_pdf.sh` |
| `people/` | Pages for the key people in the timeline, one each, so a search for their names can find them. `tools/people.py` cuts each from `index.html`; never edit them by hand |
| `graph.html` | A graph of the people in the timeline, what connects them, when, and the source for each connection. Built by `tools/graph.py` from `tools/graph_data.py`; never edit it by hand |
| `sitemap.xml` | The list of pages for search engines, written by `tools/people.py` |
| `drive/` | Family papers from Google Drive (see [`drive/INDEX.md`](drive/INDEX.md) for what each file is): Geert's journal pages, the 1945 Red Cross forms, the 1947 restoration form, police letters, Stichting 1940–1945 pension file, translations, interviews |
| `sources/` | Published and archival sources: *Trouw* articles (1995, 2014), Brayard's Gerstein article, Jurjen Hoekstra's life story of Geert (2013 typescript, English text, and the 2020 *A man of principles*), Wietske Walinga's *The Greydanus History*, Steven Fenves's USHMM transcripts (2005 oral history and 2017 *First Person*), LO-LKP *Het Grote Gebod* and *Necrologie* extracts, *De Vrije Katheder* 11 May 1945, Joop Kruip's Lichtenvoorde account, the Niederorschel museum booklet, Geert's Buchenwald prisoner form, NIOD 251a inv. 7 scan 0073, Holland-America Line passage ledgers (Stadsarchief Rotterdam 318-04), the NIW notice for Leo Palache (1996), and the 2020 Yad Vashem proposal with Yad Vashem's reply and library receipt |
| `sources/nara_helper_files/` | US Army helper files, 1945–46 (National Archives RG 498, series 5709392, *Case Files of Dutch Citizens Proposed for Awards for Assisting American Airmen*): Satter (Hendrik, Johannes), Schaap, van Braak, Helmink, Hofs, Knottnerus, D. Lammers, Gussinklo, Leemreize, Slotboom, C.A. van der Hooft, plus two files that matched "Greidanus" (Lowey Ball, van Wijngaarden) |
| `web/` | Saved copies of web pages: Oorlogsbronnen, Oorlogsgravenstichting, Joods Monument, NIOD catalogue, Nationaal Monument Kamp Vught, USHMM, Yad Vashem, Studiegroep Luchtoorlog evader records, and others |
| `tools/` | `page.py` lays out `index.html` and inserts the sections in `tools/sections/`, then `people.py` writes `people/` and `sitemap.xml`, and `graph.py` builds `graph.html` from `graph_data.py`; `map/` builds the journey map from `map/stops.json`; `build_pdf.sh` prints the PDF |

## Notes

- The four largest NARA helper files (Slotboom, van Braak, Leemreize, van Wijngaarden) were re-rendered at 110 dpi to keep every file under GitHub's 100 MB limit. Full-resolution scans are at `https://catalog.archives.gov/id/<NAID>`.
- Not archived: Arolsen Archives card images, Drive folders, and pages that could not be saved when the archive was built (some nl.wikipedia articles, such as Willy Markus and KP-Aalten; eindhoven4044.nl; holocaust.cz; officielebekendmakingen.nl; stiftung-gedenkstaetten.de). These links still point online. Other nl.wikipedia articles and jolink.org are saved in `web/`.
- Web snapshots are single HTML files saved from the browser; some pages load images or scripts from the original site and may look incomplete offline.
- `index.html` is the living version of the timeline and the source of truth; the PDF is printed from it.

## License

- **The timeline** (the text of `index.html` and `tools/sections/`, the map and `geert-greydanus-timeline.pdf`) is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); see [`LICENSE`](LICENSE). You may copy, re-host, translate and adapt it, including commercially, as long as you credit Jared Dykstra and link to this repository or the [published page](https://jared-dykstra.github.io/geert-greydanus/).
- **The code** in `tools/` is under the [MIT License](tools/LICENSE).
- **Not covered by either license:**
  - `drive/`: the Greydanus family papers, including Geert's journal, letters, photographs, translations and interviews. They are shared here for research and remembrance. Copyright stays with the authors and their heirs.
  - `sources/` and `web/`: copies of published articles, books, archive records and web pages, kept so the citations still work if the originals change or disappear. Rights stay with their publishers, archives and authors. Each copy links to its original.

If you hold rights in any copied item and want it changed or removed, please open an issue.
