import hashlib,re
from .markup import Markup,contrast
RULES={
"page-lang":("High","Missing document language","Set the document's primary language, e.g. lang='te' for Telugu."),
"image-alt":("High","Image without an alt attribute","Describe its purpose, or use empty alt text for decoration."),
"control-name":("High","Control lacks a recognized accessible name","Give the control a visible, associated label or descriptive accessible name."),
"duplicate-id":("Medium","Duplicate HTML ID","Make each ID unique and update the elements that refer to it."),
"heading-gap":("Medium","Heading level skips a rank","Review the section hierarchy using consecutive levels where appropriate."),
"positive-tab":("Medium","Positive tabindex","Use logical DOM order and native focusable controls."),
"script-lang":("Review","Script and declared language differ","Check pronunciation using a screen reader. Add a language-of-parts declaration where appropriate."),
"contrast":("Review","Inline colour pair needs contrast review","Check final computed colours and text size. Regular text ordinarily needs 4.5:1; large text ordinarily needs 3:1."),
}
MANUAL={"keyboard":"Complete the primary task using only Tab, Shift+Tab, Enter, Space and Escape.",
        "focus":"Check visible focus and return focus after dismissing a dialog.",
        "speech":"Listen to names, errors and Telugu/Hindi pronunciation with a screen reader."}
def analyze(raw):
    if not raw or len(raw)>1024*1024:raise ValueError("Choose a nonempty HTML file up to 1 MiB.")
    try:text=raw.decode("utf-8-sig")
    except UnicodeError as exc:raise ValueError("HTML must be UTF-8.") from exc
    dom=Markup();dom.feed(text);dom.close()
    if not dom.nodes:raise ValueError("No HTML elements found.")
    results={};prior_heading=0;inline_checks=0
    # Compute descendant name text once. Never store source text in output.
    names={};labels=set()
    for n in reversed(dom.nodes):
        key=id(n);part=" ".join(n.text)
        if n.tag=="img":part=n.attrs.get("alt","")
        own=(part+" "+names.get(key,"")).strip()[:300]
        names[key]=own
        if not n.hidden and own:
            pk=id(n.parent);names[pk]=(own+" "+names.get(pk,""))[:300]
    # An explicit for targets only the first matching ID, even if it
    # isn't labelable. Otherwise only the first labelable child in tree
    # order gets the implicit label. Track identity, not a shared ID.
    implicit = set()
    for node in dom.nodes:
        if node.tag not in {"button","input","meter","output","progress","select","textarea"}:
            continue
        if node.tag == "input" and node.attrs.get("type","").lower() == "hidden":
            continue
        parent = node.parent
        while parent:
            if parent.tag == "label" and "for" not in parent.attrs and id(parent) not in implicit:
                implicit.add(id(parent))
                if names[id(parent)]:
                    labels.add(id(node))
            parent = parent.parent
    for label in dom.nodes:
        if label.tag != "label" or label.hidden or not names[id(label)]:
            continue
        matches = dom.ids.get(label.attrs.get("for"))
        if matches and matches[0].tag in {"button","input","select","textarea"}:
            labels.add(id(matches[0]))
    def add(code,node,note):
        node_id=node.attrs.get("id","")
        key=("#"+node_id if node_id and len(node_id)<=120 and len(dom.ids[node_id])==1 else node.path)
        fingerprint=code+"|"+key
        results[fingerprint]=dict(rule=code,location=key,line=node.line,evidence=note)
        if len(results)>3000:raise ValueError("Page exceeds 3,000 findings.")
    html=next((n for n in dom.nodes if n.tag=="html"),None)
    if not html or not html.lang.strip():add("page-lang",html or dom.root,"No non-empty lang on html.")
    for n in dom.nodes:
        a=n.attrs;t=n.tag
        if a.get("id") and len(dom.ids[a["id"]])>1:add("duplicate-id",n,"This ID occurs more than once.")
        if n.hidden:continue
        if t=="img" and "alt" not in a:add("image-alt",n,"The img element has no alt attribute.")
        if t in {"button","input","textarea","select","a"} and (t!="a" or "href" in a):
            kind=a.get("type","text").lower()
            referenced=any(names.get(id(x),"") for ref in a.get("aria-labelledby","").split() for x in dom.ids.get(ref,[]))
            named=bool(a.get("aria-label","").strip() or a.get("title","").strip() or referenced or id(n) in labels)
            if t in {"button","a"}:named=named or bool(names[id(n)])
            if t=="input":
                if kind in {"submit","reset"}:named=True
                elif kind=="button":named=named or bool(a.get("value","").strip())
                elif kind=="image":named=named or bool(a.get("alt","").strip())
            if not named:add("control-name",n,"No supported authored label or name on "+t+".")
        if re.fullmatch(r"h[1-6]",t):
            depth=int(t[1])
            if prior_heading and depth>prior_heading+1:add("heading-gap",n,f"Heading moves from h{prior_heading} to h{depth}.")
            prior_heading=depth
        if re.fullmatch(r"\+?\d{1,6}",a.get("tabindex","")) and int(a["tabindex"])>0:add("positive-tab",n,"Positive tabindex overrides normal focus order.")
        direct=" ".join(n.text)
        # Devanagari is shared between languages. This is a manual pronunciation prompt.
        te=bool(re.search(r"[\u0c00-\u0c7f]{3,}",direct));dev=bool(re.search(r"[\u0900-\u097f]{3,}",direct))
        if (te and n.lang.split("-")[0]!="te") or (dev and n.lang.split("-")[0] not in {"hi","mr","ne","sa","kok","mai"}):
            add("script-lang",n,"Review the regional-script text and its inherited language.")
        if n.text and "style" in a:
            css=dict((k.strip().lower(),v.strip()) for k,v in (s.split(":",1) for s in a["style"].split(";") if ":" in s))
            fg,bg=css.get("color",""),css.get("background-color","")
            if all(re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})",c) for c in (fg,bg)):
                inline_checks+=1;ratio=contrast(fg,bg)
                if ratio<4.5:add("contrast",n,f"Declared foreground/background pair measures {ratio:.2f}:1 before cascade or size adjustments.")
    return dict(digest=hashlib.sha256(raw).hexdigest(),engine="0.1.1",nodes=len(dom.nodes),colour_pairs=inline_checks,findings=results)
