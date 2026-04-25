"""Extract a normalized paper view from an InspireHEP record."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PaperRef:
    """A reference entry as embedded in a parent record's `references` list."""

    recid: int | None = None
    citekey: str | None = None
    raw_label: str | None = None  # e.g. arXiv:1234.5678 if no recid
    title: str | None = None


@dataclass
class Paper:
    recid: int
    citekey: str
    title: str = ""
    authors: list[str] = field(default_factory=list)
    arxiv_id: str | None = None
    doi: str | None = None
    journal: str | None = None
    year: int | None = None
    abstract: str | None = None
    citation_count: int | None = None
    references: list[PaperRef] = field(default_factory=list)


def _first(seq: list[Any] | None) -> Any | None:
    return seq[0] if seq else None


def parse_record(hit: dict[str, Any]) -> Paper:
    """Parse an InspireHEP literature hit into a Paper.

    Accepts both top-level record dicts and search-hit dicts (which wrap
    the record in a `metadata` field).
    """
    meta = hit.get("metadata", hit)

    recid = int(meta.get("control_number") or hit.get("id") or 0)

    texkeys = meta.get("texkeys") or []
    citekey = texkeys[0] if texkeys else f"inspire-{recid}"

    title = ""
    if titles := meta.get("titles"):
        title = titles[0].get("title", "") or ""

    authors = [a.get("full_name", "") for a in meta.get("authors", []) if a.get("full_name")]

    arxiv_id = None
    if eprints := meta.get("arxiv_eprints"):
        arxiv_id = eprints[0].get("value")

    doi = None
    if dois := meta.get("dois"):
        doi = dois[0].get("value")

    journal = None
    year = None
    if pubinfo := _first(meta.get("publication_info")):
        title_short = pubinfo.get("journal_title")
        vol = pubinfo.get("journal_volume")
        page = pubinfo.get("artid") or pubinfo.get("page_start")
        if title_short:
            parts = [title_short]
            if vol:
                parts.append(str(vol))
            if page:
                parts.append(f"({page})")
            journal = " ".join(parts)
        year = pubinfo.get("year")

    abstract = None
    if abstracts := meta.get("abstracts"):
        abstract = abstracts[0].get("value")

    references: list[PaperRef] = []
    for ref in meta.get("references", []):
        rec = ref.get("record") or {}
        ref_recid = None
        if "$ref" in rec:
            # e.g. https://inspirehep.net/api/literature/451647
            try:
                ref_recid = int(rec["$ref"].rstrip("/").rsplit("/", 1)[-1])
            except ValueError:
                ref_recid = None
        rref = ref.get("reference") or {}
        ref_title = None
        if t := rref.get("title"):
            ref_title = t.get("title") if isinstance(t, dict) else t
        raw_label = rref.get("arxiv_eprint") or rref.get("misc")
        references.append(
            PaperRef(
                recid=ref_recid,
                citekey=None,
                raw_label=raw_label,
                title=ref_title,
            )
        )

    return Paper(
        recid=recid,
        citekey=citekey,
        title=title,
        authors=authors,
        arxiv_id=arxiv_id,
        doi=doi,
        journal=journal,
        year=year,
        abstract=abstract,
        citation_count=meta.get("citation_count"),
        references=references,
    )
