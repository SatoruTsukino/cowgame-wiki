import re,json
M=json.load(open('live.json'))['Modules']; D=M['CosmeticConfig']['Definitions']; I=M['CosmeticContent']['Items']
S=json.load(open('nov18_shared.json')); src='\n'.join(S.values())
C=r'(?:Color3\.)?fromRGB\((\d+),\s*(\d+),\s*(\d+)\)'
hx=lambda g:'#%02x%02x%02x'%tuple(int(x) for x in g)
def colors(w):
    for m in re.finditer(r'\b'+w+r'\b"?\s*(?:,\s*\{|=\s*\{|=\s*'+C+')',src):
        seg=src[m.start():m.start()+2500]
        s=re.match(r'\w+\s*=\s*'+C,seg)
        if s: return {'base':hx(s.groups())}
        b=re.search(r'\bBase = '+C,seg[:400])
        if not b: continue
        end=re.search(r'\n(?:\}|\t\}|refined|\w+\.\w+ = \{)',seg[len(w)+5:]); body=seg[:len(w)+5+end.start()] if end else seg
        parts={}
        for k in ['Dark','Ears','Legs','Hooves','Tail','TailTip','Muzzle']:
            mm=re.search(r'\b'+k+r' = '+C,body)
            if mm: parts[k]=hx(mm.groups())
        acc=[]
        for a in re.findall(C,body):
            h=hx(a)
            if h not in acc: acc.append(h)
        return {'base':hx(b.groups()),'parts':parts,'accents':acc[:7]}
    return None
crate={s['Id']:s['Chance'] for s in M['HalloweenConfig']['CrateSkins']}
car={s['Id']:s['Chance'] for s in M['CaravanConfig']['Skins']}
fish={k:v for k,v in M['FishingConfig']['Cosmetics'].items()}
RULE={'Auction':'Skin Auction','TownAuction':'Cow Town Auction','FieldRaidChest':'Field Raid chests','FjordOutfitters':'Fjord Outfitters',
 'DailyReward':'Daily reward calendar','Fishing':'Fishing','PremiumShop':'Closet shop (premium)','Legacy':'Legacy (no longer obtainable)',
 'FavoriteReward':'Favorite the game','MaisyCookie':"Maisy's cookie",'FarmerKnockdown':'Knock down a farmer','RaftingSecret':'A secret rafting find','AdminGift':'Developer award'}
out=[]
for k,v in D.items():
    if v.get('Slot')!='Coat' or v.get('HiddenFromIndex') or v.get('Disabled') or v.get('UnlockRule') in ('Gardening','AdminOnly'): continue
    it=I.get(k) or {}; a=it.get('Acquisition'); acq=a.get('Short') if isinstance(a,dict) else (a if isinstance(a,str) else None)
    r=v.get('UnlockRule'); chance=None
    if (v.get('CollectionId') or '').startswith('Halloween'):
        if k in crate and crate[k]>0: src_='Halloween crate'; chance=crate[k]
        elif k=='FrankenmooCoat': src_="Scaredy Hooves' Halloween quest"
        else: src_='Halloween auction'
    elif r=='CaravanCrate': src_='Caravan crate'; chance=car.get(k)
    elif v.get('MasteryThreshold'): src_='Mastery %s'%format(int(v['MasteryThreshold']),',')
    elif k=='GoldenCoat': src_='100,000 calories, or free at Rebirth 6'
    elif v.get('Cost'): src_='Buy for %s calories'%format(int(v['Cost']),',')
    elif k=='ClassicCoat': src_='Starter coat'
    elif k=='SpotsCoat': src_="Eat hay in Fisherman's Forest 3 times"
    elif k=='BumbleCoat': src_='Feat: eat honeycomb'
    elif r=='Auction': src_='Skin Auction' + ('' if v.get('AuctionStatus')=='Active' else ' (out of rotation)')
    elif r=='Fishing': src_='Catch your first crab' if k=='CrabSkin' else 'Fishing'; chance=(fish.get(k) or {}).get('Weight') or None
    elif acq: src_=acq
    elif r in RULE: src_=RULE[r]
    else: src_=r or 'Unknown'
    if chance is not None and r=='Fishing': chance=chance/100  # weight is % of cosmetic-roll share; keep as fraction of all casts below
    vis=colors(k)
    if not vis and v.get('Colors'):
        cs=['#%02x%02x%02x'%tuple(c) for c in v['Colors']]; vis={'base':cs[0],'parts':{},'accents':cs}
    out.append({'id':k,'name':v.get('DisplayName') or it.get('DisplayName') or k,'rarity':v.get('Rarity') or '—','source':src_,
      'chance':chance if r!='Fishing' else None,'tag':it.get('Tagline') or (it.get('Description') or '')[:140] or None,'v':vis})
json.dump(out,open('skins.json','w'),separators=(',',':'),ensure_ascii=False)
from collections import Counter
print(len(out),sum(1 for o in out if o['v']),Counter(o['source'] for o in out).most_common(40))
print([o['name'] for o in out if not o['v']])

# fallback colours for outfit-style coats (Field Raid wardrobe, Fjord Outfitters)
look=S['FieldRaidWardrobeLooks']; fj=S['FjordOutfittersConfig']
vars_={m.group(1):hx(m.groups()[1:]) for m in re.finditer(r'local (\w+) = Color3\.fromRGB\((\d+),\s*(\d+),\s*(\d+)\)',fj)}
COW='#f4f1e0'
for o in out:
    if o['v']: continue
    k=o['id']
    m=re.search(r'function module\.'+k+r'\(\)(.{0,1500})',look,re.S)
    if m:
        cs=[]
        for a in re.findall(r'rgb\((\d+),\s*(\d+),\s*(\d+)\)',m.group(1)):
            h=hx(a)
            if h not in cs: cs.append(h)
        if cs: o['v']={'base':COW,'parts':{'Dark':cs[0]},'accents':cs[:6],'outfit':True}; continue
    m=re.search(r'skin\("'+k+r'",[^)]*?,\s*(?:Color3\.fromRGB\((\d+),\s*(\d+),\s*(\d+)\)|(\w+))\)',fj)
    if m:
        c=hx(m.groups()[:3]) if m.group(1) else vars_.get(m.group(4))
        if c: o['v']={'base':COW,'parts':{'Dark':c},'accents':[c],'outfit':True}
json.dump(out,open('skins.json','w'),separators=(',',':'),ensure_ascii=False)
print('after fallback',sum(1 for o in out if o['v']),[o['name'] for o in out if not o['v']])
