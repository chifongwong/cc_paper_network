# cc-paper-network

A small CLI that builds an [Obsidian](https://obsidian.md) vault representing a
citation network around a HEP paper, using the
[InspireHEP REST API](https://github.com/inspirehep/rest-api-doc).

Given a seed paper's InspireHEP citekey, the tool fetches:

1. **R0** — the references of the seed paper.
2. **C0** — the papers that cite the seed paper.
3. **R(C0)** — the references of each citing paper.

Each paper becomes one markdown file named after its InspireHEP citekey, with
references rendered as Obsidian wiki-links (`[[citekey]]`). All files are placed
in a new directory named after the seed citekey.

## Install

```bash
pip install -e .
```

## Usage

```bash
cc-paper-network Wong:2022qyg -o ./vaults -v
```

Options:

- `-o, --output DIR` — parent directory; the vault is created at `DIR/<citekey>/`.
- `--all` — fetch every citing paper and all of their references (overrides `--max-citers` and `--max-refs-per-citer`).
- `--max-citers N` — cap the number of citing papers fetched (default: 50).
- `--max-refs-per-citer N` — cap references fetched per citing paper (default: 100).
- `--no-citer-refs` — skip the R(C0) step.
- `--overwrite` — overwrite existing markdown files.
- `-v` / `-vv` — verbose / debug logging.

## Notes

- Only references with a resolvable InspireHEP recid are turned into wiki-links;
  unresolved references are kept as plain bullet entries to avoid dangling
  Obsidian links.
- The client throttles requests (~0.5 s between calls) and respects `Retry-After`
  on HTTP 429 responses. Be considerate of the public API.
