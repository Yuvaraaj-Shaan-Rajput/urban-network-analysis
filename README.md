# Urban Network & Geospatial Analysis

A Python prototype for street-network routing, neighborhood amenity accessibility and regional airport connectivity. It is a standalone, AI-assisted refactoring and extension of my Spring 2026 urban structure coursework. The original coursework studied San Francisco and a 100-city sample from South, East and Southeast Asia. This repository uses newly written code and synthetic examples; it does not redistribute the instructor notebook, original report or third-party datasets.

## What it does

- Length-weighted shortest paths on NetworkX street graphs, including directed and parallel edges.
- Two feasible itinerary heuristics under a time budget, accounting for walking, waiting and visits. Attraction scores and opening intervals are supplied by the caller.
- Relative amenity accessibility across seven categories using reverse-graph multi-source Dijkstra, instead of straight-line distance.
- Nearest-airport mapping using great-circle distance, with aggregation of cities sharing airports and route-strength versus path-cost separation.
- Degree, weighted betweenness and component-local eigenvector centrality.
- Deterministic offline JSON outputs and a self-contained HTML/SVG dashboard.

## Quick start (Windows PowerShell)

From the directory containing `pyproject.toml`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\urban-network.exe demo
Start-Process .\outputs\dashboard.html
```

No API key or GPU is required. If `py` is not installed, use an available Python 3.10+ interpreter to create the virtual environment.

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/urban-network demo
```

## Reproducible demonstration

Default fixture: 30 street nodes, 49 edges, seven amenity categories, six attractions, five airport nodes, six mapped fictional cities and five airport edges. All street edges have length 200 m. Walking speed is 4.5 km/h; budget is 120 minutes. The final stop need not return to the start.

| Strategy | Stops | Walking distance | Total time | Attraction score |
|---|---:|---:|---:|---:|
| Rank-first (feasible) | 2 | 3,400 m | 105.33 min | 180 |
| Utility-per-minute (feasible) | 4 | 1,400 m | 98.67 min | 275 |

Both strategies respect the same constraints. The utility heuristic improves score by 52.8% and reduces walking distance by 58.8% on this particular constructed example; these are **not real-city benchmarks or general optimality guarantees**. Change `--budget` to explore other scenarios.

`urban-network demo` writes `outputs/demo.json` (all routes, stops, distances and scores) and `outputs/dashboard.html` (route and accessibility visualization plus centrality table). Outputs are ignored by Git. `urban-network regional examples/regional.json` runs the regional analysis separately.

## Design

```mermaid
flowchart TD
    A[Street graph and attraction inputs] --> B[Length-weighted shortest paths]
    B --> C[Time-budgeted itinerary]
    A --> D[Multi-source amenity distances]
    D --> E[Relative accessibility]
    F[Cities, airports, route records] --> G[Nearest airport mapping]
    G --> H[Aggregated connectivity graph]
    H --> I[Centrality analysis]
    C --> J[JSON and offline dashboard]
    E --> J
    I --> J
```

`core.py` owns street graph algorithms and input validation; `regional.py` owns airport graph construction and centrality; `demo.py` defines the synthetic inputs; `visual.py` renders offline results; `live.py` contains optional OSMnx adapters; `cli.py` exposes commands.

### Routing

Each street edge has a nonnegative `length` in meters. Candidate travel time is shortest-path distance divided by assumed speed. Each visit must finish within its supplied opening interval and the total budget. Unknown hours are excluded by default (explicit opt-in is available). Rank-first chooses the highest feasible score; utility chooses the highest feasible score divided by the incremental elapsed time, including travel, wait and visit. Both are greedy heuristics, not exact orienteering solvers.

### Accessibility

For each amenity category, multi-source Dijkstra on the reverse directed graph computes distances from each street node **to** the nearest amenity. For undirected graphs the original graph is used. Finite distances are normalized over sampled nodes, then inverted and averaged. Unreachable categories contribute zero; when all reachable distances in a category are equal they receive a score of one. Empty categories raise an error rather than quietly changing the index. This is a relative score within a sample, not a validated measure of neighborhood quality or cross-city comparability.

### Regional network

Cities are matched to the closest airport by Haversine distance. Cities sharing an airport retain their individual mapping rows; airport graph nodes are not duplicated. Both route directions are aggregated into a single undirected edge. `strength` counts input route records; `cost = 1 / strength` is a connectivity proxy for shortest-path centrality. It is not travel time, actual flight frequency or passenger capacity. Component-local eigenvector scores should not be directly compared across disconnected components. Degree and betweenness are calculated over the whole graph.

## Optional real-data execution

Install the optional OSM dependencies in the same environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[live,dev]"
.\.venv\Scripts\urban-network.exe osm-access --place "San Francisco, California, USA" --samples 1000
```

This explicitly queries OpenStreetMap services, caches requests and writes `outputs/osm_access.json`. Large-city requests can be slow or rate-limited. Start with a smaller named place if necessary; missing categories cause a clear error. The adapter snaps representative points to walking-network nodes, so distances exclude off-network access legs. OSMnx is optional and the live adapter has not been exercised in the initial offline test environment.

For a local OSMnx GraphML graph, `urban-network route graph.graphml itinerary.json` accepts JSON of this shape (replace node IDs with actual graph IDs):

```json
{
  "start": 123,
  "budget_minutes": 120,
  "speed_kmh": 4.5,
  "attractions": [
    {"id":"museum", "node":456, "score":80, "visit_minutes":25, "opens":0, "closes":120}
  ]
}
```

Hours are minutes relative to the start of the planning day. This version does not automatically fetch tourism rankings or parse the full OSM opening_hours language. For regional data, convert authorized source records to the JSON schema in `examples/regional.json`; inputs are caller-provided, not automatically downloaded.

## Original coursework and methodological changes

The original notebook's saved outputs show 2,068 San Francisco tourism objects, 75 after filtering by name and Wikipedia metadata, and 10,000 sampled street nodes across seven amenity categories. It used Wikipedia article length as an attraction ranking proxy, Euclidean nearest-amenity distances in Web Mercator, and a nearest-airport network based on a 100-city population sample. The original itinerary was rank-first and did not explicitly budget walking time. The refactoring makes those constraints explicit, uses street-network distances, and fixes the interpretation of route strength as a path cost. Original numeric results have not been rerun and should not be conflated with the synthetic demonstration.

## Testing and limitations

33 tests passed in both the initial development run and a local Windows Python 3.12 run. Tests cover weighted routes, parallel edges, missing/invalid lengths, unreachable nodes, time and opening constraints, repeated attractions, directed accessibility, zero-range normalization, airport mapping, bidirectional aggregation, disconnected centrality, deterministic fixtures and CLI output. GitHub Actions is configured for Python 3.10/3.12 on Linux and Windows; the initial push-triggered workflow [passed](https://github.com/Yuvaraaj-Shaan-Rajput/urban-network-analysis/actions/runs/49213708136).

Live OSM downloads, GraphML loading against actual OSM graphs, real-city travel performance and cross-city score validity remain unverified. No actual transit timetable, road restrictions beyond the graph, pedestrian safety assessment, full opening-hours parsing, live traffic or optimal itinerary guarantee is supplied. This is an analytical prototype, not a navigation or urban-policy product.

## Data provenance

- Original coursework: OpenStreetMap contributors (ODbL; https://www.openstreetmap.org/copyright), MediaWiki article metadata, SimpleMaps Basic World Cities (https://simplemaps.com/data/world-cities), OpenFlights (https://openflights.org/data), Natural Earth (https://www.naturalearthdata.com/).
- Included fixture: invented data generated in `demo.py` and `examples/regional.json`. No real city or airport dataset is redistributed.
- Verify the terms of each source and provide appropriate attribution before publishing derived real-data outputs. This prototype should remain private until coursework sharing permission and code licensing are settled.
