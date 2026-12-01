# VSIM conference website

Vanguard Scientific Instruments in Management – https://vsim-conf.info (GitHub Pages, `CNAME`).

## Layout

| Path | What it is |
|---|---|
| `index.html`, `posters.html`, `css/main.css`, `img/`, `posters/` | the current conference (the template for the next one) |
| `2008/` … `2026/` | archived conferences (2015–2018 also have `en/`; 2008–2014 are web versions of the original invitation PDFs) |
| `common/vsim-years.js` | **the list of all years and their YouTube playlists** – drives the archive strip and the playlist buttons on every page |
| `common/` | shared files used by all years: libraries and fonts (`vendor/`), color themes (`colors/`), shared gallery images, archive strip / map / program-download scripts |
| `config/` | settings for the two yearly GitHub Actions |
| `tools/vsim.py` | the script the Actions run (also runnable locally) |
| `_kept/` | files kept from the 2026 cleanup, to be moved where needed (not published) |

## Every year

1. **Restart (archive + new site).** Upload the header image and 9 gallery photos to `config/new-year/`, fill in `config/new-year.yml`, then **Actions → Start new conference year → Run workflow**. Review and merge the pull request.
   The action archives the current year into `<year>/`, adds it to `common/vsim-years.js`, and updates dates, countdown, theme color, header image, generated `VSIM:YY` logo, gallery, deadlines, fee and an empty program.
2. **Publish the program.** Fill in `config/program.csv` (format described in `config/program.yml`), then **Actions → Publish program → Run workflow**. Review and merge. Later small changes are made by hand in `index.html`.
3. **After the conference:** add the playlist URL to the year's line in `common/vsim-years.js`.

Each Action opens a pull request. If GitHub does not allow Actions to open pull requests in this organization, the run still pushes a branch and shows a link to open the pull request yourself (or enable it: organization *vsim-conf* → Settings → Actions → General → Workflow permissions → "Allow GitHub Actions to create and approve pull requests", then the same in the repository settings).

Everything else (committee, organizers, topics, contacts, bank details, posters) is edited by hand in `index.html` / `posters.html`.
