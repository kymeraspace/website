# kymeragroup.it

Static site, published by Netlify from `main`. A pull request gets its own preview address.

- `tools/build.py` writes the menu, footer, stock lists, stock counts, `llms.txt` and `sitemap.xml`. Run it after adding or removing a machine or a page: `python3 tools/build.py`
- `kymera-base.css` is the shared layer loaded last on every page. `inner.css` styles all other pages (scoped to `body.in`). `pages.css` styles the home, stock, reconditioning, guide and about pages.
- `tools/checks.json` holds the buyer checks shown on each machine page and in the buying guide.
- Links between pages are written without `.html` (`/felts`), the same address Google indexes.
- Forms are Netlify Forms: `contact`, `enquiry`, `machine-enquiry`, `machine-wanted`, `sell-machine`, `newsletter`, plus the product page forms.
