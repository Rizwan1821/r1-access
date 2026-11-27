from html import escape as h
from pathlib import Path
from .audit import RULES,MANUAL
def render(r):
    style=(Path(__file__).resolve().parents[1]/"assets/workbench.css").read_text()
    items=[]
    for key,x in r["findings"].items():
        rank,title,fix=RULES[x["rule"]];state="New" if key in r["introduced"] else "Persistent"
        items.append(f'<details><summary><b>{h(title)}</b><span>{rank} · {state}</span></summary><code>{h(x["location"])} · line {x["line"]}</code><p>{h(x["evidence"])}</p><p>{h(fix)}</p></details>')
    tasks=[]
    for key,question in MANUAL.items():
        found=r["manual"].get(key,{})
        tasks.append(f'<li><b>{h(key.title())} · {h(found.get("verdict","Pending"))}</b><p>{h(question)}</p><p>{h(found.get("note",""))}</p></li>')
    absent="".join(f"<li><code>{h(k)}</code></li>" for k in r["absent"])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'"><title>R1 Access · {h(r["page"])}</title><style>{style}</style></head><body><header><b>R1 Access</b><span>Accessibility workbench</span></header><main><div class="top"><small>HTML SOURCE AUDIT · {r["id"]}</small><h1>{h(r["page"])}</h1><p>{r["nodes"]} elements · {r["colour_pairs"]} inline colour pairs · {h(r["created"])} UTC</p></div><div class="grid"><section><h2>Automated findings</h2><p>{len(r["introduced"])} new · {len(r["persistent"])} persistent · {len(r["absent"])} no longer observed</p>{"".join(items) or "<p>No supported findings in this source.</p>"}<h2>No longer observed</h2><ul>{absent or "<li>None in this comparison.</li>"}</ul></section><aside><h2>Manual review</h2><ol>{"".join(tasks)}</ol></aside></div><footer>Source checks cannot see dynamic content, full CSS or assistive technology behavior. An empty report does not establish WCAG conformance.</footer></main></body></html>'''
