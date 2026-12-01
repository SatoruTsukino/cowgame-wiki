# Split items the player can't get right now out of the wiki data. Re-run after a fresh live dump:
# anything whose live status changes (back in auction rotation, event switched on) returns automatically.
import json,os
M=json.load(open('live.json'))['Modules']; D=M['CosmeticConfig']['Definitions']
H=M['HalloweenConfig']
halloween_on = bool(H.get('Quest',{}).get('Enabled') or H.get('TrickOrTreat',{}).get('Enabled') or H.get('Carriage',{}).get('Enabled'))
GONE={'Legacy':'Legacy look, kept only by original owners','AdminGift':'Developer gift only','AdminOnly':'Developer only',
      'DiscordCode':'Community code has ended','JoinGift':'Join gift has ended','Gardening':'Gardening is switched off','FutureFishing':'Not released yet'}
def why(id_):
    v=D.get(id_,{}); rule=v.get('UnlockRule'); coll=v.get('CollectionId') or ''
    if rule in GONE: return GONE[rule]
    if not halloween_on and (coll.startswith('Halloween') or rule in ('HalloweenMaskStore','HalloweenQuest')): return 'Halloween event is over'
    if rule=='Auction' and v.get('AuctionStatus') not in (None,'Active'): return 'Not in the Coat Auction rotation right now'
    return None
held={'_about':'Cow Game wiki: items not obtainable in the live game as of the dump. Rebuild re-checks these each time.','coats':[],'accessories':[]}
for fname,key in (('skins.json','coats'),('acc.json','accessories')):
    data=json.load(open(fname)); items=data if key=='coats' else data['acc']
    keep=[]
    for o in items:
        r=why(o['id'])
        if r: held[key].append({**o,'held_reason':r})
        else: keep.append(o)
    if key=='coats': json.dump(keep,open(fname,'w'),separators=(',',':'),ensure_ascii=False)
    else: data['acc']=keep; json.dump(data,open(fname,'w'),separators=(',',':'),ensure_ascii=False)
    print(key,'kept',len(keep),'held',len(held[key]))
out='dumps/wiki_held_items.json'
json.dump(held,open(out,'w'),indent=1,ensure_ascii=False)
from collections import Counter
print(Counter(h['held_reason'] for k in ('coats','accessories') for h in held[k]))
print(out)
