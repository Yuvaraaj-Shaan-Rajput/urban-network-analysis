"""Self-contained offline SVG dashboard, no map service or external JavaScript."""
from html import escape
from .demo import street_fixture


def write_dashboard(result,path):
    g,_,_=street_fixture()
    def xy(n):
        d=g.nodes[n];return 45+d['x']*.42,390-d['y']*.42
    def line(a,b,color,width):
        x,y=xy(a);u,v=xy(b);return f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
    def map_svg(plan):
        parts=['<svg viewBox="0 0 510 430" role="img" aria-label="Synthetic street graph and itinerary">']
        parts.extend(line(a,b,'#cbd5e1',2) for a,b in g.edges())
        parts.extend(line(a,b,'#175c85',5) for a,b in zip(plan['path'],plan['path'][1:]))
        for row in result['accessibility']:
            x,y=xy(row['node']);s=row['score'];color=f'rgb({int(225-165*s)},{int(230-85*s)},{int(238-20*s)})'
            parts.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}" stroke="#64748b"><title>{escape(str(row["node"]))}: {s:.3f}</title></circle>')
        for i,stop in enumerate(plan['stops'],1):
            x,y=xy(stop['node']);parts.append(f'<circle cx="{x}" cy="{y}" r="12" fill="#175c85"/><text x="{x}" y="{y+4}" fill="white" text-anchor="middle" font-size="12">{i}</text>')
        parts.append('</svg>');return ''.join(parts)
    panels=[]
    for name,plan in result['plans'].items():
        items=''.join(f'<li>{escape(s["id"])} · arrival {s["arrival_min"]:.1f} min · finish {s["finish_min"]:.1f} min</li>' for s in plan['stops'])
        panels.append(f'<section><h2>{escape(name.title())} heuristic</h2><p class="metric">{plan["score"]:.0f} score · {plan["distance_m"]:.0f} m · {plan["elapsed_minutes"]:.1f} min</p>{map_svg(plan)}<ol>{items}</ol></section>')
    rows=''.join(f'<tr><td>{escape(x["airport"])}</td><td>{escape(", ".join(x["cities"]))}</td><td>{x["degree"]:.3f}</td><td>{x["betweenness"]:.3f}</td><td>{x["eigenvector_within_component"]:.3f}</td></tr>' for x in result['centrality'])
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Urban network analysis</title><style>body{font:16px system-ui,sans-serif;background:#f4f6f8;color:#172b3a;margin:0}main{max-width:1080px;margin:auto;padding:28px}h1{font-size:30px}h2{font-size:19px}p{line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px}section{background:white;border:1px solid #d9e1e8;border-radius:10px;padding:20px}svg{width:100%;display:block}.metric{font-weight:600}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:9px;text-align:left;border-bottom:1px solid #ddd}.scroll{overflow:auto}li{margin:8px 0}</style><main><h1>Urban network & accessibility</h1><p>Synthetic demonstration · fictional grid and airport network. Not a navigation service. Darker blue nodes indicate higher relative amenity access; numbered nodes are planned visits.</p><div class="grid">'''+''.join(panels)+'''</div><section style="margin-top:16px"><h2>Regional connectivity</h2><p>Route records are a connection-strength proxy. Eigenvector scores are component-local.</p><div class="scroll"><table><thead><tr><th>Airport</th><th>Mapped cities</th><th>Degree</th><th>Betweenness</th><th>Eigenvector</th></tr></thead><tbody>'''+rows+'''</tbody></table></div></section></main></html>'''
    path.write_text(html,encoding='utf-8')
