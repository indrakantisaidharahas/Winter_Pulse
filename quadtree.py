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
    node = {"bounds": bounds, "places": inside, "children": []}
    if len(inside) > capacity and depth < max_depth:
        lam, lom = (la0 + la1) / 2, (lo0 + lo1) / 2
        for b in [(la0, lo0, lam, lom), (la0, lom, lam, lo1), (lam, lo0, la1, lom), (lam, lom, la1, lo1)]:
            child = build_tree(points, b, capacity, depth + 1, max_depth)
            if child:
                node["children"].append(child)
    return node

def find_regions(node, flagged, min_places=2, min_frac=0.5):
    """Largest cells where enough of the places inside agree. Returns [(node, flagged names in it)]."""
    hit = [n for n in node["places"] if n in flagged]
    if len(hit) >= min_places and len(hit) / len(node["places"]) >= min_frac:
        return [(node, hit)]
    out = []
    for child in node["children"]:
        out += find_regions(child, flagged, min_places, min_frac)
    return out

LABEL = {"fog likelihood": "Fog", "cold drop": "Cold drop", "heavy rain": "Heavy rain",
         "strong wind": "Strong wind", "unusual warmth": "Unusual warmth"}

def regional_events(rows, tree, min_places=2, min_frac=0.5):
    """rows: dicts with location, type, date (ISO), severity, why.
    Returns (regional events, rows that no region covered)."""
    by = defaultdict(dict)
    for r in rows:
        by[(r["type"], r["date"])][r["location"]] = r
    found = defaultdict(list)      # type -> per-day region hits
    for (kind, day), places in by.items():
        for node, names in find_regions(tree, set(places), min_places, min_frac):
            found[kind].append({"start": day, "end": day, "places": set(names), "all": set(node["places"]),
                                "rows": [places[n] for n in names], "bounds": list(node["bounds"])})
    day = datetime.date.fromisoformat
    spells = []
    for kind, items in found.items():
        items.sort(key=lambda s: s["start"])
        merged = []
        for it in items:               # join hits that touch in time and share a place
            for m in merged:
                if (day(it["start"]) - day(m["end"])).days <= 1 and it["places"] & m["places"]:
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
                       "why": f'{len(names)} of {len(m["all"])} places in this area flagged. Strongest: {best["location"]}, {best["why"]}'})
    return events, [r for r in rows if (r["type"], r["date"], r["location"]) not in covered]
