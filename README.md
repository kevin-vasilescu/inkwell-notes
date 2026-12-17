# inkwell-notes

A local-first notes toolkit: plain Markdown files, wiki links and backlinks, explainable search, tasks, and a quick-capture inbox.

This first release (v0.1.0) contains the pure, tested core library. The CLI, FastAPI server, web UI, static export and optional Claude layer are not built yet; see the roadmap.

## What is in the core

- `slug`: Unicode-safe slugs and unique note ids (reserved Windows device names get `-note`; collisions get `-2`, `-3`).
- `frontmatter`: a hand-parsed YAML subset that preserves unknown keys and order; malformed blocks never destroy content.
- `extract`: wiki links, tags, tasks with `due:` dates and headings, all ignoring code.
- `search`: exact-token scoring, per term: 5 for a title match, 3 for a tag match, plus up to 3 for body occurrences. Every result carries its breakdown.
- `capture`: inbox capture under dated headings with an injected clock and timezone, plus daily notes.

## Search scoring example

For the query `budget` and a note titled "Budget 2025" (no `budget` tag) whose body contains `budget` four times, the score is 5 (title) + 0 (tag) + min(4, 3) = 8.

## Development

```
python -m venv .venv
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
mypy --strict src
```

## Limitations

Search is exact-token matching with no stemming or typo tolerance. Non-Latin titles all slug to `untitled`. There is no sync, no attachment support, and no UI yet.

## Roadmap

1. Vault storage with history, trash and etags.
2. CLI (`inkwell`) and a local FastAPI server.
3. Web UI without a build step.
4. Static export and an optional Claude provider whose output is only ever a proposal.

## License

MIT
