"""Street-graph routing and accessibility on explicit length-weighted edges."""
from dataclasses import dataclass
from math import isfinite, radians, sin, cos, asin, sqrt
import networkx as nx


def haversine_m(lat1, lon1, lat2, lon2):
    for lat, lon in ((lat1, lon1), (lat2, lon2)):
        if not (isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid latitude/longitude")
    a, b = radians(lat1), radians(lat2)
    dlat, dlon = b-a, radians(lon2-lon1)
    h = sin(dlat/2)**2 + cos(a)*cos(b)*sin(dlon/2)**2
    return 2*6371008.8*asin(sqrt(min(1, max(0, h))))


def validate_lengths(graph):
    for _, _, d in graph.edges(data=True):
        w = d.get("length")
        if isinstance(w, bool) or not isinstance(w, (int, float)) or not isfinite(w) or w < 0:
            raise ValueError("Every edge needs a finite nonnegative length in meters")


def shortest_route(graph, start, end):
    validate_lengths(graph)
    distance, path = nx.single_source_dijkstra(graph, start, end, weight="length")
    return {"path": path, "distance_m": distance}


@dataclass(frozen=True)
class Attraction:
    id: str
    node: str | int
    score: float
    visit_minutes: float = 30
    # Minutes from beginning of planning day; unknown is not assumed open.
    opens: float | None = None
    closes: float | None = None

    def __post_init__(self):
        if not isfinite(self.score) or self.score < 0 or not isfinite(self.visit_minutes) or self.visit_minutes < 0:
            raise ValueError("Invalid attraction score or visit duration")
        if (self.opens is None) != (self.closes is None):
            raise ValueError("Provide both opening and closing minutes, or neither")
        if self.opens is not None and (not isfinite(self.opens) or not isfinite(self.closes) or self.opens < 0 or self.closes < self.opens):
            raise ValueError("Invalid opening interval")


def plan_itinerary(graph, start, attractions, budget_minutes=240, speed_kmh=4.5, allow_unknown_hours=False, strategy="utility"):
    """Greedy feasible selection; return to start is not required. No optimality claim."""
    validate_lengths(graph)
    if start not in graph:
        raise ValueError("Start node missing")
    if not isfinite(budget_minutes) or budget_minutes < 0 or not isfinite(speed_kmh) or speed_kmh <= 0:
        raise ValueError("Invalid time budget or speed")
    if strategy not in {"utility", "rank"}:
        raise ValueError("Unknown strategy")
    remaining = {a.id: a for a in attractions}
    if len(remaining) != len(attractions):
        raise ValueError("Duplicate attraction IDs")
    if any(a.node not in graph for a in attractions):
        raise ValueError("Attraction node missing")
    now, walked, score, current = 0., 0., 0., start
    stops, path = [], [start]
    while remaining:
        distances, paths = nx.single_source_dijkstra(graph, current, weight="length")
        candidates = []
        for a in remaining.values():
            if a.node not in distances or (a.opens is None and not allow_unknown_hours):
                continue
            travel = distances[a.node] / (speed_kmh * 1000 / 60)
            arrival = now + travel
            begin = max(arrival, a.opens or 0)
            finish = begin + a.visit_minutes
            if finish > budget_minutes + 1e-9 or (a.closes is not None and finish > a.closes):
                continue
            cost = finish - now
            priority = a.score / max(cost, 1e-9) if strategy == "utility" else a.score
            candidates.append((-priority, a.id, a, arrival, begin, finish, travel))
        if not candidates:
            break
        _, _, a, arrival, begin, finish, travel = min(candidates, key=lambda c: (c[0], c[1]))
        walked += distances[a.node]; score += a.score
        path.extend(paths[a.node][1:]); current = a.node
        stops.append({"id": a.id, "node": a.node, "arrival_min": arrival, "visit_start_min": begin,
                      "finish_min": finish, "travel_min": travel, "wait_min": begin-arrival,
                      "hours_known": a.opens is not None, "score": a.score})
        now = finish; del remaining[a.id]
    return {"strategy": strategy, "stops": stops, "path": path, "distance_m": walked,
            "elapsed_minutes": now, "score": score, "budget_minutes": budget_minutes,
            "unvisited": sorted(remaining), "return_to_start_required": False}


def accessibility(graph, amenities, sample_nodes=None):
    """Distance TO nearest amenity via reverse-graph multi-source Dijkstra.

    Relative score = mean of per-category min-max closeness; unreachable = 0.
    Empty categories are rejected; constant finite categories get 1 for reachable nodes.
    """
    validate_lengths(graph)
    nodes = list(graph if sample_nodes is None else sample_nodes)
    if not nodes or len(set(nodes)) != len(nodes) or any(n not in graph for n in nodes):
        raise ValueError("Require unique existing sample nodes")
    if not amenities:
        raise ValueError("At least one amenity category required")
    reverse = graph.reverse(copy=False) if graph.is_directed() else graph
    rows = {n: {"node": n, "distances_m": {}, "category_scores": {}} for n in nodes}
    for category, sources in sorted(amenities.items()):
        sources = set(sources)
        if not sources or not sources <= set(graph):
            raise ValueError(f"Invalid or empty amenity category: {category}")
        distances = nx.multi_source_dijkstra_path_length(reverse, sources, weight="length")
        finite = [distances[n] for n in nodes if n in distances]
        low, high = (min(finite), max(finite)) if finite else (0, 0)
        for n in nodes:
            d = distances.get(n)
            rows[n]["distances_m"][category] = d
            rows[n]["category_scores"][category] = 0. if d is None else (1. if high == low else 1-(d-low)/(high-low))
    for row in rows.values():
        row["score"] = sum(row["category_scores"].values())/len(amenities)
    return list(rows.values())
