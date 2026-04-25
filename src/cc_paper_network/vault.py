"""Render Paper objects to Obsidian markdown files."""
from __future__ import annotations

import re
from pathlib import Path

from .parser import Paper, PaperRef

_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._:\-+]")


def safe_filename(citekey: str) -> str:
    """Sanitize a citekey for use as a filename. Colons are kept since
    Obsidian on macOS/Linux supports them; on Windows they get replaced."""
    name = _SAFE_FILENAME.sub("_", citekey)
    return name or "unknown"


def _format_authors(authors: list[str], max_n: int = 6) -> str:
    if not authors:
        return ""
    if len(authors) <= max_n:
        return ", ".join(authors)
    return ", ".join(authors[:max_n]) + f", et al. ({len(authors)} authors)"


def _ref_link(ref: PaperRef, recid_to_citekey: dict[int, str]) -> str:
    if ref.recid and ref.recid in recid_to_citekey:
        ck = recid_to_citekey[ref.recid]
        label = ref.title or ck
        return f"- [[{ck}|{label}]]"
    # Unresolved reference: render as plain bullet so we don't create
    # dangling Obsidian links to papers we never fetched.
    bits = []
    if ref.title:
        bits.append(ref.title)
    if ref.raw_label:
        bits.append(f"({ref.raw_label})")
    if ref.recid:
        bits.append(f"[inspire:{ref.recid}](https://inspirehep.net/literature/{ref.recid})")
    return "- " + " ".join(bits) if bits else "- *(unresolved reference)*"


def render_markdown(
    paper: Paper,
    *,
    role: str,
    seed_citekey: str,
    recid_to_citekey: dict[int, str],
) -> str:
    """Render a Paper to a markdown string.

    `role` is one of: "seed", "reference", "citing", "citing-reference".
    """
    lines: list[str] = []

    # YAML frontmatter
    lines.append("---")
    lines.append(f"citekey: {paper.citekey}")
    lines.append(f"recid: {paper.recid}")
    if paper.title:
        # YAML-safe single line
        title = paper.title.replace('"', '\\"')
        lines.append(f'title: "{title}"')
    if paper.year:
        lines.append(f"year: {paper.year}")
    if paper.arxiv_id:
        lines.append(f"arxiv: {paper.arxiv_id}")
    if paper.doi:
        lines.append(f"doi: {paper.doi}")
    if paper.citation_count is not None:
        lines.append(f"citations: {paper.citation_count}")
    lines.append(f"role: {role}")
    lines.append(f"seed: {seed_citekey}")
    lines.append("tags:")
    lines.append(f"  - {role}")
    lines.append("---")
    lines.append("")

    # Body
    lines.append(f"# {paper.title or paper.citekey}")
    lines.append("")
    if paper.authors:
        lines.append(f"**Authors:** {_format_authors(paper.authors)}")
        lines.append("")
    meta_bits = []
    if paper.journal:
        meta_bits.append(paper.journal)
    if paper.year:
        meta_bits.append(str(paper.year))
    if paper.arxiv_id:
        meta_bits.append(f"[arXiv:{paper.arxiv_id}](https://arxiv.org/abs/{paper.arxiv_id})")
    if paper.doi:
        meta_bits.append(f"[doi:{paper.doi}](https://doi.org/{paper.doi})")
    meta_bits.append(
        f"[InspireHEP](https://inspirehep.net/literature/{paper.recid})"
    )
    lines.append(" · ".join(meta_bits))
    lines.append("")

    if paper.abstract:
        lines.append("## Abstract")
        lines.append("")
        lines.append(paper.abstract.strip())
        lines.append("")

    lines.append("## References")
    lines.append("")
    if paper.references:
        for ref in paper.references:
            lines.append(_ref_link(ref, recid_to_citekey))
    else:
        lines.append("*(no references available from InspireHEP)*")
    lines.append("")

    return "\n".join(lines)


def write_paper(
    vault_dir: Path,
    paper: Paper,
    *,
    role: str,
    seed_citekey: str,
    recid_to_citekey: dict[int, str],
    overwrite: bool = False,
) -> Path:
    vault_dir.mkdir(parents=True, exist_ok=True)
    path = vault_dir / f"{safe_filename(paper.citekey)}.md"
    if path.exists() and not overwrite:
        return path
    content = render_markdown(
        paper,
        role=role,
        seed_citekey=seed_citekey,
        recid_to_citekey=recid_to_citekey,
    )
    path.write_text(content, encoding="utf-8")
    return path
