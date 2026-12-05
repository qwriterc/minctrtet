"""Music and sound search on Openverse, with the licence checked before use.

Openverse needs no key. Every hit carries the licence declared by the uploader,
so we filter on that field and record a credit; the source page is stored too so
a human can confirm it later.
"""

import json
import urllib.parse
import urllib.request

from factory.validators.license import ALLOWED, DENIED, normalise

ENDPOINT = "https://api.openverse.org/v1/audio/"
USER_AGENT = "video-template-factory/1.0"


def _request(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search(query, page_size=8, timeout=20):
    params = urllib.parse.urlencode({"q": query, "page_size": int(page_size)})
    payload = _request(f"{ENDPOINT}?{params}", timeout=timeout)
    return payload.get("results", [])


def licence_state(raw):
    lic = normalise(raw)
    if lic in DENIED:
        return "denied"
    if lic in ALLOWED:
        return "allowed"
    return "unknown"


def usable(result):
    """A hit is usable only when its declared licence is on the allow-list and it has a source page."""
    return licence_state(result.get("license", "")) == "allowed" and str(result.get("foreign_landing_url", "")).startswith("https://")


def to_credit(result, fetched):
    return {
        "id": f"audio/{result.get('id', 'unknown')}",
        "author": str(result.get("creator") or "unknown"),
        "license": normalise(result.get("license", "")),
        "source": str(result.get("foreign_landing_url") or result.get("url") or ""),
        "fetched": fetched,
    }


def pick(results, fetched):
    for result in results:
        if usable(result) and str(result.get("creator") or "").strip():
            return result, to_credit(result, fetched)
    return None, None
