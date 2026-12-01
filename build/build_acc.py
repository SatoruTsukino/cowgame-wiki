import json,re
M=json.load(open('live.json'))['Modules']; D=M['CosmeticConfig']['Definitions']; I=M['CosmeticContent']['Items']; R=M['CosmeticContent']['Rules']
G3=json.load(open('geo3.json'))['Coats']
SLOTS=['Headwear','Horns','Hooves','Bell','CoatDetail','Pin','Trail','Title','Emote']
LBL={'Auction':'Coat Auction','TownAuction':'Cow Town Auction','Mining':'Rafting cave chests','VikingChest':'Viking chests','HalloweenMaskStore':'Scaredy Hooves (Halloween)',
 'PartyHat':'Old Party Time','DailyReward':'Daily reward calendar','PremiumShop':'Closet shop (Robux)','AdminGift':'Developer gift','Fishing':'Fishing','Catapult':'Catapult targets',
 'EmoteTitle':'Emote','FieldRaid':'Field Raids','Sealbreaker':'Seals','TreasureChest':'Golden Hills river chest','FarmerKnockdown':'Knock down a farmer','RaftingFeat':'Rafting feat',
 'VIP':'VIP pass','SetComplete':'Complete a set','JoinGift':'Join gift','FishermanDailyQuest':"Fisherman's reward box",'RaftingDailyQuest':"Sly Moon's reward box",
 'FishermanQuest':"Fisherman's first quest",'BlacksmithCrate':'Blacksmith','CaravanCrate':'Carriage o\' Fright crate','Crafting':'Crafting','Legacy':'Legacy','DiscordCode':'Community code',
 'MoofEriksonVoyage':"Moof Erikson's Voyage",'EpochBlueGroup':'Group reward','MountainsideStory':'Mountainside story','Gardening':'Gardening (switched off)'}
def clean(t):
    if not t: return None
    return re.sub(r'\s*%[sdg]%?','',t).strip() if '%' in t else t
out=[]
for k,v in D.items():
    s=v.get('Slot')
    if s not in SLOTS or v.get('HiddenFromIndex') or v.get('Disabled') or v.get('UnlockRule')=='Gardening': continue
    it=I.get(k) or {}; a=it.get('Acquisition'); short=a.get('Short') if isinstance(a,dict) else None
    rule=v.get('UnlockRule'); rd=R.get(rule) if isinstance(R.get(rule),dict) else {}
    if v.get('MasteryThreshold'): src='Mastery %s'%format(int(v['MasteryThreshold']),',')
    elif v.get('Cost'): src='%s calories'%format(int(v['Cost']),',')
    elif short and '%' not in short: src=short
    elif rule in LBL: src=LBL[rule]
    elif rd.get('Short') and '%' not in rd['Short']: src=rd['Short']
    else: src='Other' if not rule else rule
    how=it.get('FeatDescription') or (a.get('Lines') and ' '.join(a['Lines'])) if isinstance(a,dict) else it.get('FeatDescription')
    if not how and rd.get('Description') and '%' not in rd['Description']: how=rd['Description']
    out.append({'id':k,'name':v.get('DisplayName') or it.get('DisplayName') or k,'slot':s,'rarity':v.get('Rarity') or '—','source':src,
      'tag':it.get('Tagline') or (it.get('Description') or '')[:160] or None,'how':how,'model':('acc:'+k) in G3})
mods={}
for mid,m in M['CosmeticConfig']['CoatMods'].items():
    req=f"{format(m['GrazesWearing'],',')} grazes wearing the coat"+(f" after Rebirth {m['Rebirths']}" if m.get('Rebirths') else '')
    mods[mid]={'name':m['DisplayName'],'coats':m['Coats'],'req':req}
json.dump({'acc':out,'mods':mods},open('acc.json','w'),separators=(',',':'),ensure_ascii=False)
from collections import Counter
print(len(out),Counter(o['slot'] for o in out),sum(o['model'] for o in out))
print(Counter(o['source'] for o in out).most_common(40))

# "how to get" text for coats, from the game's own rule descriptions
sk=json.load(open('skins.json'))
for o in sk:
    v=D.get(o['id'],{}); it=I.get(o['id']) or {}; a=it.get('Acquisition'); rule=v.get('UnlockRule'); rd=R.get(rule) if isinstance(R.get(rule),dict) else {}
    how=None
    if isinstance(a,dict) and a.get('Lines'): how=' '.join(a['Lines'])
    elif v.get('MasteryThreshold'): how=f"Eat {format(int(v['MasteryThreshold']),',')} food portions over your cow's lifetime. Grass, hay and wheat count."
    elif o['id']=='GoldenCoat': how='Buy for 100,000 calories, or reach Rebirth 6 and it becomes free.'
    elif v.get('Cost'): how=f"Buy for {format(int(v['Cost']),',')} calories."
    elif (v.get('CollectionId') or '').startswith('Halloween') and rule=='CaravanCrate': how=R['HalloweenCaravanCrate']['Description']+' (The Halloween event is over.)'
    elif rd.get('Description') and '%' not in rd['Description']: how=rd['Description']
    elif isinstance(a,dict) and a.get('Short'): how=a['Short']+'.'
    o['how']=how
    o['desc']=it.get('Description')
json.dump(sk,open('skins.json','w'),separators=(',',':'),ensure_ascii=False)
print('coat how',sum(1 for o in sk if o['how']),'/',len(sk))
