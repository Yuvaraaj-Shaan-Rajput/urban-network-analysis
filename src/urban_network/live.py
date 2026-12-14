"""Optional OSM adapter: network download is explicit; no raw pickle loading."""
from pathlib import Path
import random
from .core import accessibility, plan_itinerary, Attraction

AMENITY_TAGS={'grocery':{'shop':'supermarket'},'hospital':{'amenity':['hospital','clinic']},'school':{'amenity':'school'},
              'library':{'amenity':'library'},'park':{'leisure':'park'},'transit':{'railway':'subway_entrance'},'police':{'amenity':'police'}}


def osm_accessibility(place, cache_dir, samples=1000, seed=42):
    """Download OSM walking graph + amenities, snap representative points, score graph nodes."""
    import osmnx as ox
    if samples < 1: raise ValueError('samples must be positive')
    ox.settings.use_cache=True
    ox.settings.cache_folder=str(Path(cache_dir))
    g=ox.graph_from_place(place,network_type='walk')
    amenities={}; raw_counts={}
    for category,tags in AMENITY_TAGS.items():
        frame=ox.features_from_place(place,tags=tags).to_crs(g.graph['crs'])
        points=frame.geometry.representative_point()
        points=points[~points.is_empty & points.notna()]
        if points.empty: raise ValueError(f'No valid points for {category}; cannot compute comparable score')
        snapped=ox.distance.nearest_nodes(g,X=points.x.to_numpy(),Y=points.y.to_numpy())
        amenities[category]=set(snapped.tolist());raw_counts[category]=len(points)
    selected=random.Random(seed).sample(list(g),min(samples,len(g)))
    return {'place':place,'data_source':'OpenStreetMap contributors','raw_amenity_counts':raw_counts,
            'graph_nodes':len(g),'graph_edges':g.number_of_edges(),'seed':seed,'accessibility':accessibility(g,amenities,selected)}


def graphml_itinerary(path,start,attractions,budget_minutes=240,speed_kmh=4.5,allow_unknown_hours=False):
    import osmnx as ox
    g=ox.load_graphml(path)
    return plan_itinerary(g,start,[Attraction(**x) for x in attractions],budget_minutes,speed_kmh,allow_unknown_hours)
