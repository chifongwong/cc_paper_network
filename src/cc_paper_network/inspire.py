"""Minimal client for the InspireHEP literature API.

Docs: https://github.com/inspirehep/rest-api-doc
"""
from __future__ import annotations

import logging
import time
from typing import Any, Iterator

import requests

log = logging.getLogger(__name__)

API_BASE = "https://inspirehep.net/api/literature"
DEFAULT_TIMEOUT = 30
# Keep below the public, unauthenticated rate-limit budget.
DEFAULT_DELAY = 0.5
# Fields we actually need; reduces payload size considerably.
DEFAULT_FIELDS = ",".join(
    [
        "control_number",
        "texkeys",
        "titles",
        "authors.full_name",
        "arxiv_eprints",
        "dois",
        "publication_info",
        "abstracts",
        "references",
        "citation_count",
    ]
)


class InspireError(RuntimeError):
    pass


class InspireClient:
    def __init__(
        self,
        session: requests.Session | None = None,
        delay: float = DEFAULT_DELAY,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self.session = session or requests.Session()
        self.session.headers.setdefault(
            "User-Agent", "cc-paper-network/0.1 (+https://inspirehep.net)"
        )
        self.session.headers.setdefault("Accept", "application/json")
        self.delay = delay
        self.timeout = timeout

    # ---- low-level ----
    def _get(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        backoff = 1.0
        for attempt in range(5):
            resp = self.session.get(url, params=params, timeout=self.timeout)
            if resp.status_code == 429:
                wait = float(resp.headers.get("Retry-After", backoff))
                log.warning("Rate limited; sleeping %.1fs", wait)
                time.sleep(wait)
                backoff *= 2
                continue
            if resp.status_code >= 500:
                log.warning("Server %s; retrying", resp.status_code)
                time.sleep(backoff)
                backoff *= 2
                continue
            if not resp.ok:
                raise InspireError(f"{resp.status_code} {resp.reason}: {resp.text[:200]}")
            time.sleep(self.delay)
            return resp.json()
        raise InspireError(f"Failed to GET {url} after retries")

    # ---- queries ----
    def search(
        self, query: str, *, size: int = 25, fields: str | None = DEFAULT_FIELDS
    ) -> Iterator[dict[str, Any]]:
        """Iterate hits across paginated results."""
        params: dict[str, Any] = {"q": query, "size": size, "page": 1}
        if fields:
            params["fields"] = fields
        while True:
            data = self._get(API_BASE, params=params)
            hits = data.get("hits", {}).get("hits", [])
            if not hits:
                return
            for h in hits:
                yield h
            if len(hits) < size:
                return
            params["page"] += 1

    def get_by_citekey(self, citekey: str) -> dict[str, Any]:
        hits = list(self.search(f'texkeys:"{citekey}"', size=1))
        if not hits:
            raise InspireError(f"No InspireHEP record found for citekey '{citekey}'")
        return hits[0]

    def get_by_recid(self, recid: int | str) -> dict[str, Any]:
        return self._get(f"{API_BASE}/{recid}", params={"fields": DEFAULT_FIELDS})

    def citing_papers(self, recid: int | str) -> Iterator[dict[str, Any]]:
        """Papers that cite the given recid."""
        yield from self.search(f"refersto:recid:{recid}", size=50)
