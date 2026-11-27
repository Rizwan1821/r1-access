from dataclasses import dataclass,field
from html.parser import HTMLParser
import re
VOID=set("area base br col embed hr img input link meta param source track wbr".split())
HIDDEN={"script","style","template","head","noscript"}
@dataclass
class Node:
    tag:str
    attrs:dict
    line:int
    path:str
    lang:str
    hidden:bool
    parent:object=None
    text:list=field(default_factory=list)
    counts:dict=field(default_factory=dict)
class Markup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root=Node("root",{},1,"","",False);self.stack=[self.root];self.nodes=[];self.ids={}
    def handle_starttag(self,tag,attrs):
        if len(self.nodes)>=12000 or len(self.stack)>80:raise ValueError("Page exceeds node or nesting limit.")
        parent=self.stack[-1];data={k:(v or "") for k,v in attrs}
        n=parent.counts.get(tag,0)+1;parent.counts[tag]=n
        hidden=parent.hidden or tag in HIDDEN or "hidden" in data or data.get("aria-hidden","").lower()=="true" or (tag=="input" and data.get("type","").lower()=="hidden")
        order=parent.path+"/"+tag+"["+str(n)+"]"
        node=Node(tag,data,self.getpos()[0],order,data.get("lang",parent.lang).lower(),hidden,parent)
        self.nodes.append(node)
        if data.get("id"):self.ids.setdefault(data["id"],[]).append(node)
        if tag not in VOID:self.stack.append(node)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:self.handle_endtag(tag)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:del self.stack[i:];return
    def handle_data(self,text):
        if text.strip() and not self.stack[-1].hidden:self.stack[-1].text.append(text[:500])
def luminance(color):
    x=color.lstrip("#")
    if len(x)==3:x="".join(ch*2 for ch in x)
    if not re.fullmatch(r"[0-9a-fA-F]{6}",x):raise ValueError("Use opaque hex colours.")
    def linear(v):
        n=int(v,16)/255
        return n/12.92 if n<=0.04045 else ((n+0.055)/1.055)**2.4
    return sum(w*linear(x[i:i+2]) for i,w in ((0,.2126),(2,.7152),(4,.0722)))
def contrast(a,b):
    x,y=sorted([luminance(a),luminance(b)])
    return (y+.05)/(x+.05)
