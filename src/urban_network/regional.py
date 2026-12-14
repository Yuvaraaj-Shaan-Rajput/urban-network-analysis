"""Airport-level connectivity; route records are a proxy, not flight frequency."""
from collections import defaultdict
import networkx as nx
from .core import haversine_m


def nearest_airport(city, airports):
    if not airports:
        raise ValueError("No airports supplied")
    return min(airports, key=lambda a: (haversine_m(city['lat'],city['lon'],a['lat'],a['lon']), a['iata']))


def regional_graph(cities, airports, routes):
    codes = [a['iata'] for a in airports]
    if len(set(codes)) != len(codes):
        raise ValueError("Duplicate airport codes")
    graph = nx.Graph(); mapping = []
    for city in cities:
        airport = nearest_airport(city, airports)
        code = airport['iata']
        if code not in graph:
            graph.add_node(code, cities=[])
        graph.nodes[code]['cities'].append(city['name'])
        mapping.append({'city':city['name'],'iata':code,'distance_m':haversine_m(city['lat'],city['lon'],airport['lat'],airport['lon'])})
    counts = defaultdict(int)
    for route in routes:
        a,b = route['source'],route['destination']
        if a != b and a in graph and b in graph:
            counts[tuple(sorted((a,b)))] += 1
    for (a,b), count in sorted(counts.items()):
        graph.add_edge(a,b,strength=count,cost=1/count)
    return graph,mapping


def centrality(graph):
    if not graph:
        return []
    degree = nx.degree_centrality(graph) if len(graph)>1 else {n:0. for n in graph}
    between = nx.betweenness_centrality(graph,weight='cost')
    # Component-local eigenvectors avoid convergence/interpretation problems on disconnected graphs.
    eigen = {}; component_size = {}
    for comp in nx.connected_components(graph):
        sub = graph.subgraph(comp)
        scores = nx.eigenvector_centrality(sub,weight='strength',max_iter=3000,tol=1e-10) if len(comp)>1 else {next(iter(comp)):0.}
        eigen.update(scores)
        component_size.update({n:len(comp) for n in comp})
    return [{'airport':n,'cities':graph.nodes[n]['cities'],'degree':degree[n], 'betweenness':between[n],
             'eigenvector_within_component':eigen[n], 'component_size':component_size[n]} for n in sorted(graph)]
