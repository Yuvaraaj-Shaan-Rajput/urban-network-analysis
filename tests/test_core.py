import json
import math
import networkx as nx
import pytest
from urban_network.core import Attraction, accessibility, haversine_m, plan_itinerary, shortest_route
from urban_network.demo import street_fixture, run_demo, airport_fixture
from urban_network.regional import regional_graph, centrality, nearest_airport
from urban_network.cli import main


def graph():
    g=nx.Graph();g.add_edge('a','b',length=1000.);g.add_edge('b','c',length=1000.);g.add_edge('a','c',length=3000.);return g


def test_shortest_route():
    assert shortest_route(graph(),'a','c')=={'path':['a','b','c'],'distance_m':2000.}


def test_parallel_edges():
    g=nx.MultiGraph();g.add_edge(0,1,length=100.);g.add_edge(0,1,length=10.)
    assert shortest_route(g,0,1)['distance_m']==10.

@pytest.mark.parametrize('value',[None,-1,float('nan'),float('inf'),'1',True])
def test_bad_length(value):
    g=nx.Graph();g.add_edge(0,1,length=value)
    with pytest.raises(ValueError):shortest_route(g,0,1)


def test_disconnected_path():
    g=graph();g.add_node('z')
    with pytest.raises(nx.NetworkXNoPath):shortest_route(g,'a','z')


def test_haversine():
    assert haversine_m(0,0,0,1)==pytest.approx(111195,rel=.001)
    assert haversine_m(0,180,0,-180)==pytest.approx(0,abs=1e-6)

@pytest.mark.parametrize('coords',[(91,0,0,0),(0,181,0,0),(float('nan'),0,0,0)])
def test_bad_coordinate(coords):
    with pytest.raises(ValueError):haversine_m(*coords)


def test_time_budget_includes_travel_and_visit():
    a=Attraction('visit','b',10,20,0,100)
    assert not plan_itinerary(graph(),'a',[a],budget_minutes=25,speed_kmh=6)['stops']
    p=plan_itinerary(graph(),'a',[a],budget_minutes=30,speed_kmh=6)
    assert p['elapsed_minutes']==pytest.approx(30)


def test_waiting_for_opening():
    a=Attraction('visit','b',10,20,30,60)
    p=plan_itinerary(graph(),'a',[a],budget_minutes=60,speed_kmh=6)
    assert p['stops'][0]['wait_min']==pytest.approx(20)
    assert p['elapsed_minutes']==50


def test_closing_constraint():
    a=Attraction('visit','b',10,20,0,29)
    assert not plan_itinerary(graph(),'a',[a],speed_kmh=6)['stops']


def test_unknown_hours_opt_in():
    a=Attraction('visit','a',10)
    assert not plan_itinerary(graph(),'a',[a])['stops']
    assert len(plan_itinerary(graph(),'a',[a],allow_unknown_hours=True)['stops'])==1


def test_duplicate_attractions():
    a=Attraction('visit','a',10)
    with pytest.raises(ValueError):plan_itinerary(graph(),'a',[a,a])

@pytest.mark.parametrize('kwargs',[{'score':-1},{'score':1,'visit_minutes':-1},{'score':1,'opens':5},{'score':1,'opens':10,'closes':5}])
def test_invalid_attraction(kwargs):
    with pytest.raises(ValueError):Attraction('visit','a',**kwargs)


def test_infeasible_disconnected_stop():
    g=graph();g.add_node('z');a=Attraction('visit','z',10,20,0,100)
    assert not plan_itinerary(g,'a',[a])['stops']


def test_access_network_distance():
    rows={r['node']:r for r in accessibility(graph(),{'library':['c']})}
    assert rows['a']['distances_m']['library']==2000
    assert rows['b']['score']==.5
    assert rows['c']['score']==1


def test_directed_access_to_not_from():
    g=nx.DiGraph();g.add_edge('a','b',length=20);g.add_edge('b','c',length=30);g.add_node('d')
    rows={r['node']:r for r in accessibility(g,{'library':['c']})}
    assert rows['a']['distances_m']['library']==50
    assert rows['d']['distances_m']['library'] is None
    assert rows['d']['score']==0


def test_equal_distance():
    assert accessibility(graph(),{'park':['a','b','c']})[0]['score']==1


def test_no_amenities():
    with pytest.raises(ValueError):accessibility(graph(),{})
    with pytest.raises(ValueError):accessibility(graph(),{'park':[]})


def test_accessibility_multi_source():
    rows={r['node']:r for r in accessibility(graph(),{'park':['a','c']})}
    assert rows['b']['distances_m']['park']==1000


def test_airport_mapping_and_strength_cost():
    a,c,r=airport_fixture();g,mapping=regional_graph(c,a,r)
    assert len(g)==5 and len(mapping)==6
    assert len(g.nodes['AAA']['cities'])==2
    assert g['AAA']['BBB']=={'strength':4,'cost':.25}
    assert nx.shortest_path(g,'AAA','CCC',weight='cost')==['AAA','BBB','CCC']


def test_reverse_counts_aggregate():
    a,c,_=airport_fixture();g,_=regional_graph(c,a,[{'source':'AAA','destination':'BBB'},{'source':'BBB','destination':'AAA'},{'source':'AAA','destination':'AAA'}])
    assert g['AAA']['BBB']['strength']==2 and g.number_of_edges()==1


def test_disconnected_centrality():
    a,c,_=airport_fixture();g,_=regional_graph(c,a,[{'source':'AAA','destination':'BBB'}]);rows={r['airport']:r for r in centrality(g)}
    assert rows['CCC']['eigenvector_within_component']==0
    assert rows['AAA']['component_size']==2
    assert rows['CCC']['degree']==0


def test_demo_reproducibility():
    x=run_demo();assert x==run_demo()
    assert x['street_nodes']==30 and x['amenity_categories']==7
    assert x['plans']['utility']['score']>x['plans']['rank']['score']
    assert all(0<=r['score']<=1 for r in x['accessibility'])
    assert all(p['elapsed_minutes']<=120 for p in x['plans'].values())


def test_cli_outputs(tmp_path):
    main(['demo','--output',str(tmp_path)])
    assert json.loads((tmp_path/'demo.json').read_text())['street_nodes']==30
    assert '<svg' in (tmp_path/'dashboard.html').read_text()
