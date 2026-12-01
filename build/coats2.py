import re,html,json
src=html.unescape(open('dumps/Place_82507849398215_Folder_Shared_1794016208.txt',encoding='utf-8',errors='replace').read())
d=json.load(open('coatdata.json'))
C=r'(?:Color3\.)?fromRGB\((\d+),\s*(\d+),\s*(\d+)\)'
hx=lambda g:'#%02x%02x%02x'%tuple(int(x) for x in g)
# coat ids: defs Coat slot + coats parsed + crate/caravan/auction lists
ids=set(k for k,v in d['defs'].items() if v['slot']=='Coat')|set(d['coats'])
ids|=set(re.findall(r'Id = "(\w+(?:Coat|Skin))"',src))
out={}
for w in sorted(ids):
    best=None
    for m in re.finditer(r'\b'+w+r'\b"?\s*(?:,\s*\{|=\s*\{|=\s*'+C+')',src):
        seg=src[m.start():m.start()+2500]
        simple=re.match(r'\w+\s*=\s*'+C,seg)
        if simple: best={'base':hx(simple.groups())}; continue
        b=re.search(r'\bBase = '+C,seg[:400])
        if not b: continue
        end=re.search(r'\n(?:\}|\t\}|refined|\w+\.\w+ = \{)',seg[len(w)+5:])
        body=seg[:len(w)+5+end.start()] if end else seg
        parts={}
        for k in ['Dark','Ears','Legs','Hooves','Tail','TailTip','Muzzle','Socks','ChestPatch','Eyes','LeftEye']:
            mm=re.search(r'\b'+k+r' = '+C,body)
            if mm: parts[k]=hx(mm.groups())
        acc=[]
        for a in re.findall(C,body):
            h=hx(a)
            if h not in acc: acc.append(h)
        best={'base':hx(b.groups()),'parts':parts,'accents':acc[:7]}
        break
    if best: out[w]=best
# names & meta from CosmeticContent/Config
cc_items={}
for m in re.finditer(r'\n\s*(\w+) = \{\s*(?:CardName = "[^"]*",\s*)?DisplayName = "((?:[^"\\]|\\.)*)"',src):
    cc_items.setdefault(m.group(1),m.group(2))
def field(w,key):
    m=re.search(r'\n\s*'+w+r' = \{(.{0,1500}?)\n\s*\},?\n',src,re.S)
    return m
meta={}
for w in ids:
    info={}
    for m in re.finditer(r'\n\s*'+w+r' = \{\s*\n(.{0,1200}?)\n\s{0,3}\},?',src,re.S):
        body=m.group(1)
        for k in ['Rarity','UnlockRule','CollectionId','AuctionStatus','Tagline','Description','Short']:
            mm=re.search(r'\b'+k+r' = "((?:[^"\\]|\\.)*)"',body)
            if mm and k not in info: info[k]=mm.group(1)
        for k in ['MasteryThreshold','Chance']:
            mm=re.search(r'\b'+k+r' = ([0-9.e-]+)',body)
            if mm and k not in info: info[k]=mm.group(1)
        if 'HiddenFromIndex = true' in body: info['hidden']=True
    info['name']=cc_items.get(w)
    meta[w]=info
json.dump({'vis':out,'meta':meta},open('coats_full.json','w'))
print(len(ids),len(out),sum(1 for w in ids if meta[w].get('name')))
print([w for w in ids if w not in out][:40])
