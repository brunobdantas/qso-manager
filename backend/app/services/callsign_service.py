"""Which DXCC entity a callsign belongs to, by its prefix and the known exceptions."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Dict, FrozenSet, Optional, Tuple

from .callsign_data import CALLS_BY_ENTITY, ENTITIES, PREFIXES_BY_ENTITY

USA = "291"
US_STATES_BY_AREA = {
    "0": "CO IA KS MN MO NE ND SD", "1": "CT MA ME NH RI VT", "2": "NJ NY", "3": "DC DE MD PA",
    "4": "AL FL GA KY NC SC TN VA", "5": "AR LA MS NM OK TX", "6": "CA", "7": "AZ ID MT NV OR UT WA WY",
    "8": "MI OH WV", "9": "IL IN WI",
}
# Provinces that a Canadian prefix points to; the others serve more than one.
_CANADA = {
    "VE2": "QC", "VA2": "QC", "VE3": "ON", "VA3": "ON", "VE4": "MB", "VA4": "MB", "VE5": "SK", "VA5": "SK",
    "VE6": "AB", "VA6": "AB", "VE7": "BC", "VA7": "BC", "VE9": "NB", "VO1": "NL", "VO2": "NL",
    "VY0": "NU", "VY1": "YT", "VY2": "PE",
}
# Brazilian states by prefix. The PU series is left out: its state depends on the suffix.
_BRAZIL = {
    "PP1": "ES", "PP2": "GO", "PP5": "SC", "PP6": "SE", "PP7": "AL", "PP8": "AM", "PQ2": "TO", "PQ8": "AP",
    "PR7": "PB", "PR8": "MA", "PS7": "RN", "PS8": "PI", "PT2": "DF", "PT7": "CE", "PT8": "AC", "PT9": "MS",
    "PV8": "RR", "PW8": "RO", "PY1": "RJ", "PY2": "SP", "PY3": "RS", "PY4": "MG", "PY5": "PR", "PY6": "BA",
    "PY7": "PE", "PY8": "PA", "PY9": "MT",
}
_HOME = re.compile(r"[A-Z0-9]*\d[A-Z]+")
_US_CALL = re.compile(r"(?:A[A-L]|[KNW][A-Z]?)\d")
_US_STATE_SUFFIX = re.compile(r"(\d)([A-Z]{2})")


def _index(listing: Dict[str, str]) -> Dict[str, str]:
    return {name: dxcc for dxcc, names in listing.items() for name in names.split()}


_PREFIXES = _index(PREFIXES_BY_ENTITY)
_CALLS = _index(CALLS_BY_ENTITY)
_LONGEST = max(map(len, _PREFIXES))


def entity_name(dxcc: str) -> str:
    return ENTITIES[dxcc][0] if dxcc in ENTITIES else ""


def zones_of(dxcc: str, field: str) -> FrozenSet[str]:
    """Every CQ or ITU zone the entity reaches; empty when unknown."""
    if dxcc not in ENTITIES:
        return frozenset()
    return frozenset(ENTITIES[dxcc][1 if field == "CQZ" else 2].split())


def _by_prefix(text: str) -> str:
    for size in range(min(len(text), _LONGEST), 0, -1):
        found = _PREFIXES.get(text[:size])
        if found:
            return found
    return ""


def _home(call: str) -> str:
    # Guantanamo uses KG4 only with two letters after it.
    if call.startswith("KG4") and len(call) != 5:
        return USA
    return _CALLS.get(call) or _by_prefix(call)


def _split(call: str) -> Tuple[str, str, Tuple[str, ...]]:
    """(place before the callsign, callsign, suffixes)."""
    parts = [part for part in call.split("/") if part]
    calls = [i for i, part in enumerate(parts) if len(part) > 3 and _HOME.fullmatch(part)]
    if not calls:
        return "", "", ()
    at = max(calls, key=lambda i: (len(parts[i]), -i))
    return (parts[0] if at else ""), parts[at], tuple(parts[at + 1:])


def us_state_suffix(call: str) -> str:
    """WI for W1AW/9WI: a call area followed by one of its states."""
    _, base, suffixes = _split(call.strip().upper())
    if _US_CALL.match(base):
        for suffix in suffixes:
            found = _US_STATE_SUFFIX.fullmatch(suffix)
            if found and found[2] in US_STATES_BY_AREA[found[1]].split():
                return found[2]
    return ""


@lru_cache(maxsize=65536)
def entity_of_call(call: str) -> str:
    """DXCC number of the callsign, or "" when it does not say (as in /MM)."""
    call = call.strip().upper()
    if re.search(r"/(MM|AM)(/|$)", call):
        return ""
    if call in _CALLS:
        return _CALLS[call]
    if "/" not in call:
        return _home(call)
    place, base, suffixes = _split(call)
    if not base:
        return ""
    if place:
        return _by_prefix(place)
    if us_state_suffix(call):
        return _home(base)
    for suffix in suffixes:
        if re.fullmatch(r"\d", suffix):
            # The number replaces the one of the call area, never one of the country prefix.
            if _US_CALL.match(base):
                continue
            area = re.fullmatch(r"([A-Z0-9]*?)\d([A-Z]+)", base)
            return _by_prefix(area[1] + suffix + area[2]) if area else ""
        # A single letter is a province in Argentina, or /P and /M; longer texts are not prefixes.
        if len(suffix) == 1 or suffix in {"QRP", "LH", "PM"} or re.fullmatch(r"\d+|[A-Z]{3,}|\d{2,}[A-Z]*", suffix):
            continue
        return _by_prefix(suffix) or _home(base)
    return _home(base)


def state_of_call(call: str) -> str:
    """State or province that the callsign itself points to, if only one."""
    suffix = us_state_suffix(call)
    if suffix or "/" in call:
        return suffix
    prefix = call.strip().upper()[:3]
    return _CANADA.get(prefix) or _BRAZIL.get(prefix) or ""


def entity_exists(dxcc: Optional[str]) -> bool:
    return dxcc in ENTITIES
