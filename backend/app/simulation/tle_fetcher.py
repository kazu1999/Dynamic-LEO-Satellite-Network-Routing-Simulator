"""
TLE fetcher — downloads Starlink TLE data from CelesTrak and caches locally.

CelesTrak URL:
  https://celestrak.org/NORAD/elements/gp.php?GROUP=starlink&FORMAT=tle

TLE format (3 lines per satellite):
  STARLINK-1007
  1 44713U 19074B   26152.51 ...
  2 44713  53.00 ...
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import NamedTuple

import httpx

CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=starlink&FORMAT=tle"
CACHE_DIR = Path(__file__).parent.parent.parent / "data" / "tle"
CACHE_FILE = CACHE_DIR / "starlink.tle"
CACHE_TTL_S = 3600  # 1 hour


class TLEEntry(NamedTuple):
    name: str
    line1: str
    line2: str


def _parse_tle_text(text: str) -> list[TLEEntry]:
    """Parse raw TLE text into list of TLEEntry."""
    entries: list[TLEEntry] = []
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    i = 0
    while i + 2 < len(lines):
        name  = lines[i]
        line1 = lines[i + 1]
        line2 = lines[i + 2]
        # Basic validation: TLE lines start with '1' and '2'
        if line1.startswith("1 ") and line2.startswith("2 "):
            entries.append(TLEEntry(name=name, line1=line1, line2=line2))
            i += 3
        else:
            i += 1
    return entries


def _is_cache_fresh() -> bool:
    if not CACHE_FILE.exists():
        return False
    age = time.time() - CACHE_FILE.stat().st_mtime
    return age < CACHE_TTL_S


def fetch_starlink_tles(
    max_sats: int = 300,
    force_refresh: bool = False,
) -> list[TLEEntry]:
    """
    Fetch Starlink TLE data.
    - Uses local cache if fresh (< 1 hour old).
    - Downloads from CelesTrak if cache is stale or missing.

    Args:
        max_sats: Maximum number of satellites to return (Starlink has 5000+,
                  limit for performance).
        force_refresh: Force re-download even if cache is fresh.

    Returns:
        List of TLEEntry (name, line1, line2).
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    if not force_refresh and _is_cache_fresh():
        print(f"[TLE] Using cached data: {CACHE_FILE}")
        text = CACHE_FILE.read_text(encoding="utf-8")
    else:
        print(f"[TLE] Downloading from CelesTrak...")
        try:
            resp = httpx.get(CELESTRAK_URL, timeout=30.0, follow_redirects=True)
            resp.raise_for_status()
            text = resp.text
            CACHE_FILE.write_text(text, encoding="utf-8")
            print(f"[TLE] Downloaded {len(text)} bytes, saved to {CACHE_FILE}")
        except Exception as e:
            # Fall back to cache if download fails
            if CACHE_FILE.exists():
                print(f"[TLE] Download failed ({e}), using stale cache")
                text = CACHE_FILE.read_text(encoding="utf-8")
            else:
                raise RuntimeError(f"Failed to fetch TLE data and no cache available: {e}")

    entries = _parse_tle_text(text)
    print(f"[TLE] Parsed {len(entries)} Starlink satellites, returning first {min(max_sats, len(entries))}")
    return entries[:max_sats]
