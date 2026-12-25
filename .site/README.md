# Docs site

https://docs.pearos.xyz/ is built from the Markdown files of this repository by `.github/workflows/pages.yml`
on every push to `main` (and once a day, for new videos). Write documents as usual, anywhere in the repository:
they are not moved or edited.

| Address | What |
|---|---|
| `/` | developer home: get started, technologies, recent documents, videos of https://www.youtube.com/pearos |
| `/documentation/` | all technologies, with a filter |
| `/documentation/pearos/...` | the documents, made with Swift-DocC and swift-docc-render (Apache-2.0) |
| old addresses (`/development/NAME/`) | redirects to the new ones |

- `build.py` writes a DocC catalog from the documents, runs `docc`, then adds the two overview pages, the search,
  the redirects, our pear and the Bucharest fonts (`assets/`).
- `areas.py` says which technology a document belongs to. A file that matches nothing appears under "More notes".
- **Privacy:** `PRIVATE_FILES` (never published), `REDACTIONS` (lab accounts, passwords, machine paths) and
  `FORBIDDEN` (the build fails) are at the top of `build.py`. The repository itself is public: these lists only
  keep things off the site.
- `videos.json` is the list of videos seen so far (the YouTube feed is often incomplete); delete an entry there if a
  video is removed from the channel.
- DocC markdown drops raw HTML and draws no Mermaid; use plain Markdown.

Preview locally (Python 3, and Docker or `DOCC=/path/to/docc`):

```sh
python3 .site/build.py --serve      # http://127.0.0.1:8000/
```
