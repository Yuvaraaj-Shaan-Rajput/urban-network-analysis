"""CLI for reproducible offline demonstrations and optional real-data inputs."""
import argparse
import json
from pathlib import Path
from .demo import run_demo
from .regional import regional_graph, centrality
from .visual import write_dashboard


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='command',required=True)
    d=s.add_parser('demo'); d.add_argument('--budget',type=float,default=120);d.add_argument('--output',type=Path,default=Path('outputs'))
    a=s.add_parser('osm-access'); a.add_argument('--place',required=True);a.add_argument('--samples',type=int,default=1000);a.add_argument('--cache',default='cache');a.add_argument('--output',type=Path,default=Path('outputs/osm_access.json'))
    r=s.add_parser('regional');r.add_argument('input',type=Path);r.add_argument('--output',type=Path,default=Path('outputs/regional.json'))
    g=s.add_parser('route');g.add_argument('graph',type=Path);g.add_argument('input',type=Path);g.add_argument('--output',type=Path,default=Path('outputs/route.json'))
    args=p.parse_args(argv)
    if args.command=='demo':
        result=run_demo(args.budget);args.output.mkdir(parents=True,exist_ok=True)
        target=args.output/'demo.json';write_dashboard(result,args.output/'dashboard.html')
        print(json.dumps({k:v for k,v in result.items() if k not in {'accessibility','city_airport_mapping','centrality','plans'}},indent=2))
        for name,plan in result['plans'].items(): print(f"{name}: {len(plan['stops'])} stops, {plan['distance_m']:.0f} m, {plan['elapsed_minutes']:.2f} min, score {plan['score']:.0f}")
    elif args.command=='regional':
        data=json.loads(args.input.read_text(encoding='utf-8'));graph,mapping=regional_graph(data['cities'],data['airports'],data['routes']);result={'mapping':mapping,'centrality':centrality(graph)};target=args.output
    elif args.command=='route':
        from .live import graphml_itinerary
        data=json.loads(args.input.read_text(encoding='utf-8'));result=graphml_itinerary(args.graph,**data);target=args.output
    else:
        from .live import osm_accessibility
        result=osm_accessibility(args.place,args.cache,args.samples);target=args.output
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print(f'Wrote {target}')

if __name__=='__main__': main()
