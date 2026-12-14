"""Deterministic invented street and airport fixtures, not real-world data."""
import networkx as nx
from .core import Attraction, accessibility, plan_itinerary
from .regional import regional_graph, centrality


def street_fixture():
    g=nx.Graph()
    for y in range(5):
        for x in range(6):
            g.add_node(f'{x},{y}',x=x*200,y=y*200)
            if x: g.add_edge(f'{x-1},{y}',f'{x},{y}',length=200.)
            if y: g.add_edge(f'{x},{y-1}',f'{x},{y}',length=200.)
    attractions=[Attraction('Museum','1,0',80,25,0,160), Attraction('Garden','2,1',75,20,0,180),
                 Attraction('Observatory','5,4',100,35,0,180),Attraction('Market','1,2',55,15,20,150),
                 Attraction('Gallery','3,1',65,20,0,100),Attraction('Harbor','0,4',45,15,0,180)]
    amenities={'grocery':['1,2','4,4'],'hospital':['0,3'],'school':['3,0'],'library':['2,2'],
               'park':['2,1','5,4'],'transit':['0,0','5,0'],'police':['4,2']}
    return g,attractions,amenities


def airport_fixture():
    airports=[{'iata':c,'lat':0.,'lon':float(i)} for i,c in enumerate(['AAA','BBB','CCC','DDD','EEE'])]
    cities=[{'name':'City '+a['iata'],'lat':a['lat'],'lon':a['lon']} for a in airports]
    cities.append({'name':'Satellite City','lat':0.01,'lon':0.02})
    routes=[{'source':a,'destination':b} for a,b,n in [('AAA','BBB',4),('BBB','CCC',4),('AAA','CCC',1),('CCC','DDD',3),('DDD','EEE',2)] for _ in range(n)]
    return airports,cities,routes


def run_demo(budget=120):
    g,attractions,amenities=street_fixture()
    plans={s:plan_itinerary(g,'0,0',attractions,budget_minutes=budget,strategy=s) for s in ('rank','utility')}
    airports,cities,routes=airport_fixture(); region,mapping=regional_graph(cities,airports,routes)
    return {'dataset':'synthetic fictional grid and airports','street_nodes':len(g),'street_edges':g.number_of_edges(),
            'amenity_categories':len(amenities),'plans':plans,'accessibility':accessibility(g,amenities),
            'airport_nodes':len(region),'airport_edges':region.number_of_edges(),'city_airport_mapping':mapping,
            'centrality':centrality(region)}
