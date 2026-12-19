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
