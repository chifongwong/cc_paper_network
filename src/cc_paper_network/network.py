"""Build a citation network around a seed paper."""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .inspire import InspireClient, InspireError
from .parser import Paper, parse_record
from .vault import write_paper

log = logging.getLogger(__name__)


@dataclass
class BuildOptions:
    max_citers: int = 50
    max_refs_per_citer: int = 100
    fetch_citer_refs: bool = True
    overwrite: bool = False


@dataclass
class BuildResult:
    seed: Paper
    papers: dict[int, Paper] = field(default_factory=dict)
    roles: dict[int, str] = field(default_factory=dict)


def _collect(
    client: InspireClient,
    recid: int,
    cache: dict[int, Paper],
) -> Paper | None:
    if recid in cache:
        return cache[recid]
    try:
        rec = client.get_by_recid(recid)
    except InspireError as exc:
        log.warning("Skipping recid %s: %s", recid, exc)
        return None
    paper = parse_record(rec)
    cache[paper.recid] = paper
    return paper


def build_network(
    seed_citekey: str,
    client: InspireClient,
    opts: BuildOptions,
) -> BuildResult:
    log.info("Fetching seed paper '%s'", seed_citekey)
    seed = parse_record(client.get_by_citekey(seed_citekey))
    log.info("Seed: %s — %s", seed.citekey, seed.title)

    papers: dict[int, Paper] = {seed.recid: seed}
    roles: dict[int, str] = {seed.recid: "seed"}

    # R0: references of seed
    log.info("Fetching %d references of seed", len(seed.references))
    for ref in seed.references:
        if not ref.recid:
            continue
        p = _collect(client, ref.recid, papers)
        if p and p.recid != seed.recid:
            roles.setdefault(p.recid, "reference")

    # C0: papers citing seed
    citers_label = "all" if opts.max_citers >= sys.maxsize else str(opts.max_citers)
    log.info("Fetching up to %s citing papers", citers_label)
    citers: list[Paper] = []
    for i, hit in enumerate(client.citing_papers(seed.recid)):
        if i >= opts.max_citers:
            break
        p = parse_record(hit)
        papers[p.recid] = p
        roles.setdefault(p.recid, "citing")
        citers.append(p)
    log.info("Got %d citing papers", len(citers))

    # R(C0): references of citing papers
    if opts.fetch_citer_refs:
        for citer in citers:
            refs = citer.references[: opts.max_refs_per_citer]
            log.info(
                "Fetching %d refs of citing paper %s", len(refs), citer.citekey
            )
            for ref in refs:
                if not ref.recid:
                    continue
                p = _collect(client, ref.recid, papers)
                if p and p.recid not in roles:
                    roles[p.recid] = "citing-reference"

    return BuildResult(seed=seed, papers=papers, roles=roles)


def write_vault(result: BuildResult, vault_dir: Path, *, overwrite: bool = False) -> int:
    recid_to_citekey = {recid: p.citekey for recid, p in result.papers.items()}
    n = 0
    for recid, paper in result.papers.items():
        role = result.roles.get(recid, "unknown")
        write_paper(
            vault_dir,
            paper,
            role=role,
            seed_citekey=result.seed.citekey,
            recid_to_citekey=recid_to_citekey,
            overwrite=overwrite,
        )
        n += 1
    return n
