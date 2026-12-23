"""Two free public feeds: known data breaches (Have I Been Pwned) and bugs that attackers are using
right now (CISA). Kept in memory and refreshed every few hours; the site works without them.

Have I Been Pwned: CC BY 4.0, with a visible link. CISA catalogue: CC0."""

from __future__ import annotations

import re
import threading
import time

from . import config, net

HIBP = "https://haveibeenpwned.com/api/v3/breaches"
KEV = ("https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json", "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json")
TTL = 6 * 3600
RETRY = 600
_TAG = re.compile(r"<[^>]{0,300}>")
_CVE = re.compile(r"^CVE-\d{4}-\d{4,7}$")


class Feed:
    def __init__(self, fetch):
        self._fetch, self._lock = fetch, threading.Lock()
        self.data: dict | None = None
        self.at = 0.0
        self._next = 0.0

    def get(self, transport=None) -> dict | None:
        if config.net_offline() and transport is None:
            return self.data
        if time.time() >= self._next and self._lock.acquire(blocking=self.data is None):
            try:
                if time.time() >= self._next:
                    self._next = time.time() + RETRY
                    try:
                        self.data = self._fetch(transport)
                        self.at, self._next = time.time(), time.time() + TTL
                    except Exception:  # noqa: BLE001 - keep the old copy and try again later
                        pass
            finally:
                self._lock.release()
        return self.data


def _json(urls, transport):
    error: Exception | None = None
    with net.client(transport, timeout=net.httpx.Timeout(12.0)) as c:
        for u in urls:
            try:
                r = c.get(u)
                r.raise_for_status()
                return r.json()
            except Exception as exc:  # noqa: BLE001
                error = exc
    raise error or RuntimeError("no address")


def plain(html: str, n: int = 420) -> str:
    t = re.sub(r"\s+", " ", _TAG.sub("", html or "").replace("&quot;", '"').replace("&amp;", "&").replace("&#39;", "'")).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "..."


def _breaches(transport=None) -> dict:
    rows = [b for b in _json((HIBP,), transport) if not b.get("IsFabricated") and not b.get("IsSpamList") and not b.get("IsSensitive")]
    rows.sort(key=lambda b: b.get("AddedDate", ""), reverse=True)
    keep = [{"name": str(b.get("Title", ""))[:80], "domain": str(b.get("Domain", ""))[:80], "date": str(b.get("BreachDate", ""))[:10], "added": str(b.get("AddedDate", ""))[:10], "count": int(b.get("PwnCount") or 0), "types": [str(x)[:40] for x in b.get("DataClasses", [])][:12],
             "about": plain(b.get("Description", "")), "verified": bool(b.get("IsVerified")), "key": str(b.get("Name", ""))} for b in rows]
    return {"total": len(keep), "latest": keep[:30], "india": [b for b in keep if b["domain"].endswith(".in")][:20], "accounts": sum(b["count"] for b in keep)}


def _bugs(transport=None) -> dict:
    d = _json(KEV, transport)
    rows = [{"id": v["cveID"], "vendor": str(v.get("vendorProject", ""))[:60], "product": str(v.get("product", ""))[:80], "name": str(v.get("vulnerabilityName", ""))[:160], "added": str(v.get("dateAdded", ""))[:10], "about": plain(v.get("shortDescription", ""), 300), "ransom": v.get("knownRansomwareCampaignUse") == "Known"}
            for v in d["vulnerabilities"] if _CVE.match(str(v.get("cveID", "")))]
    rows.sort(key=lambda v: v["added"], reverse=True)
    return {"total": len(rows), "released": str(d.get("dateReleased", ""))[:10], "rows": rows}


BREACHES, BUGS = Feed(_breaches), Feed(_bugs)


def find_bugs(q: str, limit: int = 30) -> list[dict]:
    data = BUGS.get()
    if not data:
        return []
    words = q.lower().split()[:6]
    return [v for v in data["rows"] if all(w in f"{v['id']} {v['vendor']} {v['product']} {v['name']}".lower() for w in words)][:limit]
