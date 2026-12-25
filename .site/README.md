# Docs site

https://docs.pearos.xyz/ is built from the Markdown files of this repository by `.github/workflows/pages.yml`
on every push to `main`. Write documents as usual, anywhere in the repository:
they are not moved or edited.

| Address | What |
|---|---|
| `/` | developer home: get started, technologies, recent documents, the listed videos of https://www.youtube.com/pearos |
| `/documentation/` | sidebar with every technology and a filter (`/`), feature cards, technologies by category |
| `/documentation/pearos/...` | the documents, made with Swift-DocC and swift-docc-render (Apache-2.0) |
| old addresses (`/development/NAME/`) | redirects to the new ones |

- `build.py` writes a DocC catalog from the documents, runs `docc`, then adds the two overview pages, the search,
  the redirects, the top bar (`header.css`, shown by swift-docc-render as its custom header), our pear, drawings and
  the Bucharest fonts (`assets/`).
- `areas.py` says which technology a document belongs to. A file that matches nothing appears under "More notes".
- **Privacy:** `PRIVATE_FILES` (never published), `REDACTIONS` (lab accounts, machine paths) and
  `FORBIDDEN` (the build fails) are at the top of `build.py`. The repository itself is public: these lists only
  keep things off the site.
- `videos.json` is the only source of the videos on the home page: add one there by hand when it is public. The
  channel is never read automatically (unlisted videos must not appear).
- DocC markdown drops raw HTML and draws no Mermaid; use plain Markdown.

Preview locally (Python 3, and Docker or `DOCC=/path/to/docc`):

```sh
python3 .site/build.py --serve      # http://127.0.0.1:8000/
```
