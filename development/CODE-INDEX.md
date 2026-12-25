# Code index, 3D map and watcher

All pearOS code can be searched by meaning, locally: Qdrant (vector database), Ollama
(`unclemusclez/jina-embeddings-v2-base-code`, 768 dimensions) and an MCP server. One collection per repository.
The `pearos-skill` repository sets it up and drives it.

## Use it

| need | command |
|---|---|
| search every repository by meaning | `python3 scripts/qdrant-search.py "create window handler" -n 8` (`--repo SkyLight` narrows) |
| search one repository from Claude Code | MCP tool `search_code` (path = the repository) |
| find an exact name | `sh scripts/where-is.sh NAME` (ctags index; `sh scripts/symbols.sh` rebuilds it) |
| which collection is which repository | `python3 scripts/qdrant-collections.py` |
| look at the data | http://localhost:6333/dashboard (collections are `code_<hash>`; payload `codebasePath` names the repository) |
| 3D map of the project | https://pearos-bsd.github.io/codemap/ (points coloured by repository, yellow links between near-identical code in different repositories) |

Ask short questions with concrete verbs and names ("add_window", "glass slot"). Vague questions return tests and
headers. A top score below about 0.55 means "not found or badly asked".

## Keep it in sync

The index lags behind the files. After editing a repository run `python3 scripts/qdrant-wait.py <repo>`: it
re-indexes the changes and waits until Qdrant is green. A watcher does this every five minutes and republishes the
map to the `codemap` repository:

```
screen -dmS pearindex sh scripts/qdrant-watch.sh
screen -S pearindex -X quit     # stop
```

## What is not indexed

`upstream/` (code of other projects), `catalogs/`, generated files (`*_Generated.*`, golden data, harvest tables),
binaries, `*.json`, `*.txt`. These repositories are left out on purpose: AppStore-Backend, virtio, clevo_wmi, kext,
misc, pkgbuild, package-repo, codemap, .github. `ploader` is indexed without the vendored rEFInd parts.

## MCP server patch

The MCP server ignores `CODE_CUSTOM_IGNORE` and `CODE_CUSTOM_EXTENSIONS`, so it would index `upstream/`.
`patches/mcp-env-ignore.py` fixes the build and `qdrant-setup.sh` applies it. After a full index check that no point
has a `relativePath` starting with `upstream/`.

## Speed

About 0.5 chunks per second on CPU (Ollama on 8 cores). A first full index of about 5,200 chunks takes about two
hours. Later runs only touch changed files.
