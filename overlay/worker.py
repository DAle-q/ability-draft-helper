"""Screenshot-only recognition worker using the existing Python runtime."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from recognizer import prepare_image, Recognizer, winrate_color, build_averages
from pair_hints import panel_rows
from hero_names import resolve, hero_slots
from highlights import select_highlights
from PIL import Image
import numpy as np
import time
from draft_tracking import observe

def recognize_overlay(path, previous=None):
    with Image.open(path) as source:
        raw=source.convert('RGB')
    w,h=raw.size
    if abs(w/h - 5120/1440) > .03:
        raise ValueError('Overlay currently calibrated for a 32:9 Dota window.')
    scale=h/1018*.95
    left=round(w/2-1042*scale);top=round(h*.025)
    board=prepare_image(raw)
    # Draft brackets: guard against drawing guesses over actual gameplay/menu.
    a=np.asarray(board.resize((2048,1018)))
    hits=0
    for x1,y1,x2,y2 in [(750,112,785,140),(1295,110,1340,142),
                           (750,275,790,312),(1295,275,1340,312)]:
        rgb=a[y1:y2,x1:x2].astype(float)
        hits+=int(((rgb[:,:,1]>rgb[:,:,0]*1.25)&(rgb[:,:,1]>rgb[:,:,2]*1.08)&(rgb[:,:,1]>65)).sum()>12)
    if hits<2:return {'width':w,'height':h,'labels':[],'status':'Waiting for draft board'}
    results=Recognizer().recognize(board)
    unit=board.width/2048
    tracking=observe(a,results,previous,time.monotonic(),unit)
    tracking['heroes']=resolve(board,tracking['heroes'])
    heroes=hero_slots(tracking['heroes'],unit)
    assigned=set(tracking['heroes'].values())
    for r in results:
        if r['hero'] and r['abilityId'] in assigned:
            r['accepted']=False
    marks=select_highlights(results)
    labels=[{'x':left+r['x'],'y':top+r['y']+22*board.width/2048,
             'text':f"{r['winrate']*100:.1f}%",'color':winrate_color(r['winrate']),'highlight':marks.get(i),'side':'player' in r}
            for i,r in enumerate(results+heroes) if r['accepted']]
    pairs=panel_rows(results+heroes,tracking['me'])
    for player,(average,count) in build_averages(results).items():
        if average is None:
            continue
        members=[r for r in results if r.get('player')==player]
        labels.append({'x':left+min(r['x'] for r in members)-27*board.width/2048,
                       'y':top+members[0]['y']-58*board.width/2048,
                       'text':f'AVG {average*100:.1f}%  {count}/4',
                       'color':winrate_color(average),'align':'left','side':True})
    return {'width':w,'height':h,'tracking':tracking,'pairs':pairs,'font':15*board.width/2048,'labels':labels,
            'status':f'{len(labels)} percentages'}

if __name__=='__main__':
    try:print(json.dumps(recognize_overlay(sys.argv[1],json.loads(sys.argv[2]) if len(sys.argv)>2 else None)))
    except Exception as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
