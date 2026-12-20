"""Quad-tree over locations: a cell splits into four when it holds more than `capacity` places."""
INDIA = (6.0, 68.0, 37.5, 98.0)   # lat_min, lon_min, lat_max, lon_max

def build(points, bounds=INDIA, capacity=3, depth=0, max_depth=5):
    """points: list of dicts with name, lat, lon, severity, types. Returns a list of leaf cells."""
    la0, lo0, la1, lo1 = bounds
    inside = [p for p in points if la0 <= p["lat"] < la1 and lo0 <= p["lon"] < lo1]
    if not inside:
        return []
    if len(inside) <= capacity or depth >= max_depth:
        return [{"bounds": list(bounds), "depth": depth, "places": [p["name"] for p in inside],
                 "severity": max(p["severity"] for p in inside),
                 "types": sorted({t for p in inside for t in p["types"]})}]
    lam, lom = (la0 + la1) / 2, (lo0 + lo1) / 2
    cells = []
    for b in [(la0, lo0, lam, lom), (la0, lom, lam, lo1), (lam, lo0, la1, lom), (lam, lom, la1, lo1)]:
        cells += build(inside, b, capacity, depth + 1, max_depth)
    return cells


# ---- Regional events: neighbouring places that agree become one event ----
import datetime
from collections import defaultdict

def build_tree(points, bounds=INDIA, capacity=3, depth=0, max_depth=5):
    """Nested version of build(): every node keeps its places and children."""
    la0, lo0, la1, lo1 = bounds
    inside = [p["name"] for p in points if la0 <= p["lat"] < la1 and lo0 <= p["lon"] < lo1]
    if not inside:
        return None
    node = {"bounds": bounds, "places": inside, "children": [], "depth": depth}
    if len(inside) > capacity and depth < max_depth:
        lam, lom = (la0 + la1) / 2, (lo0 + lo1) / 2
        for b in [(la0, lo0, lam, lom), (la0, lom, lam, lo1), (lam, lo0, la1, lom), (lam, lom, la1, lo1)]:
            child = build_tree(points, b, capacity, depth + 1, max_depth)
            if child:
                node["children"].append(child)
    return node

def find_regions(node, flagged, min_places=2, min_frac=0.5, min_depth=2):
    """Largest regional cell where enough of the places inside agree. Returns [(node, flagged names in it)]."""
    hit = [n for n in node["places"] if n in flagged]
    if node.get("depth", 0) >= min_depth and len(hit) >= min_places and len(hit) / len(node["places"]) >= min_frac:
        return [(node, hit)]
    out = []
    for child in node["children"]:
        out += find_regions(child, flagged, min_places, min_frac, min_depth)
    return out

LABEL = {"fog": "Fog", "cold drop": "Cold drop", "heavy rain": "Heavy rain",
         "strong wind": "Strong wind", "unusual warmth": "Unusual warmth"}


import math

def poisson_sf(k, lam):
    """P(X >= k) for X ~ Poisson(lam)."""
    if k <= 0:
        return 1.0
    term = math.exp(-lam); cdf = term
    for i in range(1, k):
        term *= lam / i; cdf += term
    return max(0.0, 1.0 - cdf)

def _all_nodes(node):
    yield node
    for c in node["children"]:
        yield from _all_nodes(c)

def find_regions_poisson(tree, flagged, rate, alpha=0.01, min_places=2, default=0.03, min_depth=2):
    """Test EVERY node: are more of its places flagged than chance gives (each place has its own
    usual flag rate)? Where tests overlap across scales, keep the node with the strongest signal."""
    cands = []
    for node in _all_nodes(tree):
        k = sum(1 for n in node["places"] if n in flagged)
        if k < min_places or node["depth"] < min_depth:     # depth 2 and below: cells under about 800 km
            continue
        lam = sum(rate.get(n, default) for n in node["places"])
        p = poisson_sf(k, lam)
        if p <= alpha:
            cands.append((p, -k, -len(node["places"]), node, lam, k))
    cands.sort(key=lambda c: c[:3])
    chosen, used = [], set()
    for p, _, _, node, lam, k in cands:
        pl = set(node["places"])
        if pl & used:
            continue
        used |= pl
        chosen.append((node, [n for n in node["places"] if n in flagged], p, lam))
    return chosen

def regional_events(rows, tree, min_places=2, min_frac=0.5, rates=None, alpha=0.01, min_depth=2):
    """rows: dicts with location, type, date (ISO), severity, why.
    Returns (regional events, rows that no region covered)."""
    by = defaultdict(dict)
    for r in rows:
        by[(r["type"], r["date"])][r["location"]] = r
    found = defaultdict(list)      # type -> per-day region hits
    for (kind, day), places in by.items():
        if rates is not None and kind in rates:
            hits = find_regions_poisson(tree, set(places), rates.get(kind, {}), alpha, min_places, min_depth=min_depth)
        else:
            hits = [(n, names, None, None) for n, names in find_regions(tree, set(places), min_places, min_frac, min_depth)]
        for node, names, p, lam in hits:
            found[kind].append({"start": day, "end": day, "places": set(names), "all": set(node["places"]),
                                "rows": [places[n] for n in names], "bounds": list(node["bounds"]),
                                "p": p, "lam": lam, "k": len(names), "n": len(node["places"])})
    day = datetime.date.fromisoformat
    spells = []
    for kind, items in found.items():
        items.sort(key=lambda s: s["start"])
        merged = []
        for it in items:               # join hits that touch in time and share a place
            for m in merged:
                if (day(it["start"]) - day(m["end"])).days <= 1 and it["places"] & m["places"]:
                    if it["p"] is not None and it["p"] < m["p"]:
                        m.update(p=it["p"], lam=it["lam"], k=it["k"], n=it["n"])
                    m["end"] = max(m["end"], it["end"])
                    m["places"] |= it["places"]; m["all"] |= it["all"]; m["rows"] += it["rows"]
                    m["bounds"] = [min(m["bounds"][0], it["bounds"][0]), min(m["bounds"][1], it["bounds"][1]),
                                   max(m["bounds"][2], it["bounds"][2]), max(m["bounds"][3], it["bounds"][3])]
                    break
            else:
                merged.append(dict(it))
        spells += [(kind, m) for m in merged]
    events, covered = [], set()
    for kind, m in spells:
        best = max(m["rows"], key=lambda r: r["severity"])
        names = sorted(m["places"])
        d = day(m["start"])
        while d <= day(m["end"]):      # places inside a regional spell are not also reported alone
            covered.update((kind, d.isoformat(), n) for n in names)
            d += datetime.timedelta(days=1)
        events.append({"scope": "region", "type": kind, "start": m["start"], "end": m["end"], "places": names,
                       "bounds": m["bounds"], "severity": best["severity"],
                       "title": f'{LABEL.get(kind, kind)} across ' + ", ".join(names[:4]) + ("…" if len(names) > 4 else ""),
                       "why": (f'{m["k"]} of {m["n"]} places in this area flagged, vs {m["lam"]:.1f} expected by chance (p={m["p"]:.1g}). Strongest: {best["location"]}, {best["why"]}'
                               if m["p"] is not None else
                               f'{len(names)} of {len(m["all"])} places in this area flagged. Strongest: {best["location"]}, {best["why"]}'),
                       "p_value": m["p"], "expected": None if m["lam"] is None else round(m["lam"], 2), "observed": m["k"]})
    return events, [r for r in rows if (r["type"], r["date"], r["location"]) not in covered]
