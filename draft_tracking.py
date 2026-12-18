"""Per-session observations in the same 2048x1018 coordinates as the board."""
import numpy as np


def cards(image):
    green, gold, portraits = [], [], []
    for i in range(10):
        y = 120 + 165*(i%5)
        x = 236 if i < 5 else 1845
        edge = image[y+23:y+125,x-15:x+16]
        r,g,b = edge.transpose(2,0,1)
        if (((g>165)&(r<145)&(b<110)) | ((g>92)&(r<45)&(b<35))).sum(axis=0).max()>55:
            green.append(i)
        if ((r>195)&(g>175)&(b>105)).sum(axis=0).max()>55:
            gold.append(i)
        # A flat question-mark placeholder has little local detail.
        face = image[y+25:y+95, x+14:x+65] if i<5 else image[y+25:y+95,x-65:x-14]
        detail = np.abs(np.diff(face.astype(float),axis=1)).mean()
        portraits.append(bool(detail>5))
    return (green[0] if len(green)==1 else None,
            gold[0] if len(gold)==1 else None, portraits)


def observe(image, results, previous, now, scale=1):
    me, turn, faces = cards(image)
    old = previous or {}
    if now-old.get('time',0)>10:
        old = {}
    if me is None:
        me = old.get('me')
    heroes = dict(old.get('heroes',{}))
    visible = {}
    saturation = {}
    dark = set()
    for i,r in enumerate(results):
        if not r['hero'] or 'player' in r:
            continue
        x = round(r["x"]/scale)
        y = round(r["y"]/scale)
        patch = image[y-17:y+17,x-17:x+17]
        saturation[str(i)] = float(np.ptp(patch,axis=2).mean())
        faded = (old.get('saturation',{}).get(str(i),0)>35 and saturation[str(i)]<10)
        if patch.mean()<42 or faded:
            dark.add(str(i))
        elif r['accepted']:
            visible[str(i)] = r['abilityId']
    lost = dark.intersection(old.get('visible',{}))
    gained = [i for i,(before,after) in enumerate(zip(old.get('faces',[]),faces))
              if not before and after and str(i) not in heroes]
    if len(lost)==len(gained)==1 and old.get('turn')==gained[0]:
        ident = old['visible'][lost.pop()]
        if ident not in heroes.values() and ident not in visible.values():
            heroes[str(gained[0])] = ident
    return dict(me=me,turn=turn,faces=faces,heroes=heroes,visible=visible,saturation=saturation,time=now)
