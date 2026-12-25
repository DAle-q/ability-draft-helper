"""Offline icon matching for the full, uncropped Ability Draft screen layout."""
from pathlib import Path
import json
import numpy as np
from learning import Learning
from hero_context import check_neighbors
from pair_hints import pair_hints
from highlights import select_highlights
from PIL import Image, ImageDraw, ImageFont
from draft_layout import prepare_image, slots, side_slots
from draft_config import (ROOT, stats, MIN_BRIGHTNESS, MIN_MARGIN,
                          HERO_DISTANCE, ABILITY_DISTANCE)


def build_averages(results):
    groups = {}
    for r in results:
        if 'player' in r:
            groups.setdefault(r['player'], []).append(r)
    return {player: (sum(r['winrate'] for r in items if r['accepted']) / n if n else None, n)
            for player,items in groups.items()
            for n in [sum(bool(r['accepted']) for r in items)]}

def feature(im):
    a=np.asarray(im.resize((16,16),Image.Resampling.BILINEAR).convert('RGB'),dtype=np.float32)/255
    a=a.reshape(-1)
    return (a-a.mean())/(a.std()+.10)

class Recognizer:
    def __init__(self, learned_dir=None):
        self.learning=Learning(learned_dir or ROOT/'data/learned-icons')
        manifest=json.loads((ROOT/'data/icon-manifest.json').read_text())
        rows=stats()
        self.rows=rows
        self.groups={}
        for hero in [False,True]:
            entries=[m for m in manifest if m['status']=='ok' and (m['abilityId']<0)==hero]
            self.groups[hero]=([rows[m['abilityId']] for m in entries],np.stack([feature(Image.open(ROOT/m['path'])) for m in entries]))
        from hero_templates import load_portraits
        extra_rows,extra_templates=load_portraits(ROOT,rows,feature)
        if extra_rows:
            old_rows,old_templates=self.groups[True]
            self.groups[True]=(old_rows+extra_rows,np.concatenate((old_templates,np.stack(extra_templates))))

    def learn(self, im, result, ident):
        scale=im.width/2048
        x,y=result['x'],result['y']
        crop=im.crop((x-24*scale,y-24*scale,x+24*scale,y+24*scale))
        if np.asarray(crop).mean()/255 < MIN_BRIGHTNESS:
            raise ValueError('Cannot learn an empty or dark icon.')
        self.learning.save(crop,ident,result['hero'])

    def recognize(self,im):
        im=im.convert('RGB'); w,h=im.size
        if abs(w/h-2048/1018)>.08: raise ValueError('Нужен полный скриншот драфта с соотношением сторон около 2:1. Обрезанные изображения пока не поддерживаются.')
        corrections = self.learning.templates()
        portraits = {}
        levels = []
        result=[]; scale=w/2048
        for x,y,hero,player in [(*v,None) for v in slots(w,h)] + side_slots(w,h):
            rows,templates=self.groups[hero]
            crops=[]
            for size in [42,48,54,60]:
                for dx,dy in [(0,0),(-3,0),(3,0),(0,-3),(0,3)]:
                    box=(x+(dx-size/2)*scale,y+(dy-size/2)*scale,x+(dx+size/2)*scale,y+(dy+size/2)*scale)
                    crops.append(feature(im.crop(box)))
            samples=np.stack(crops)
            distances=((samples[:,None,:]-templates[None,:,:])**2).mean(axis=2)
            best=distances.min(axis=0)
            if hero:
                # Competing appearances of the SAME hero are not runner-up heroes.
                unique={}
                for i,row in enumerate(rows):
                    ident=row['abilityId']
                    if ident not in unique or best[i]<best[unique[ident]]:unique[ident]=i
                indices=list(unique.values());rows=[rows[i] for i in indices];best=best[indices]
            order=np.argsort(best); idx=int(order[0]); score=float(best[idx]);margin=float(best[order[1]]-score)
            row=rows[idx]
            brightness=np.asarray(im.crop((x-18*scale,y-18*scale,x+18*scale,y+18*scale))).mean()/255
            levels.append(brightness * 255)
            if hero:
                portraits[len(result)] = [(rows[j]['abilityId'], float(best[j])) for j in order[:2]]
            accepted=score<(HERO_DISTANCE if hero else ABILITY_DISTANCE) and margin>MIN_MARGIN and brightness>MIN_BRIGHTNESS
            learned=self.learning.match(samples,hero,corrections) if brightness>MIN_BRIGHTNESS else None
            if learned is not None and learned in self.rows:
                row=self.rows[learned];accepted=True
            result.append({'x':x,'y':y,'hero':hero,'accepted':bool(accepted),'score':round(score,4),'margin':round(margin,4),'abilityId':row['abilityId'],'name':row['name'],'winrate':row['winrate'],'candidates':[{'name':rows[int(k)]['name'],'winrate':rows[int(k)]['winrate'],'score':round(float(best[k]),4)} for k in order[:3]]})
            if player is not None:
                result[-1]['player']=player
        check_neighbors(result, self.rows, portraits, levels)
        return result

def winrate_color(rate):
    """Continuous color scale: <=45 red, 48 orange, 50 yellow, >=55 green."""
    stops = [(0.45, (255, 148, 148)), (0.48, (255, 179, 71)),
             (0.50, (255, 232, 92)), (0.55, (71, 255, 117))]
    if rate <= stops[0][0]:
        rgb = stops[0][1]
    elif rate >= stops[-1][0]:
        rgb = stops[-1][1]
    else:
        for (lo, a), (hi, b) in zip(stops, stops[1:]):
            if lo <= rate <= hi:
                t = (rate - lo) / (hi - lo)
                rgb = tuple(round(x + (y-x)*t) for x, y in zip(a, b))
                break
    return '#%02x%02x%02x' % rgb

def annotate(im,results,assigned=None):
    out=im.convert('RGB').copy();d=ImageDraw.Draw(out);scale=im.width/2048
    try: font=ImageFont.truetype('/usr/share/fonts/TTF/DejaVuSans-Bold.ttf',max(12,int(15*scale)))
    except OSError: font=ImageFont.load_default(size=max(12,int(15*scale)))
    from hero_names import resolve, apply_assignments
    if assigned is None:
        assigned=resolve(im)
    results, heroes = apply_assignments(results, assigned, scale)
    marks=select_highlights(results)
    for index,r in enumerate(results+heroes):
        text=f"{r['winrate']*100:.1f}%" if r['accepted'] else '?'
        color=winrate_color(r['winrate']) if r['accepted'] else '#d5d9df'
        x=r['x'];y=r['y']+22*scale
        box=d.textbbox((0,0),text,font=font);tw=box[2];th=box[3]-box[1]
        d.rounded_rectangle((x-tw/2-5*scale,y,x+tw/2+5*scale,y+th+8*scale),radius=3*scale,fill='#121a24',outline=color)
        d.text((x-tw/2,y+3*scale-box[1]),text,font=font,fill=color)
        mark=marks.get(index)
        if mark:
            line_y=y+th+6*scale
            if mark=='top':
                d.line((x-tw/2,line_y,x+tw/2,line_y),fill='#e7faff',width=max(1,round(2*scale)))
            else:
                for offset in range(0,round(tw),max(2,round(6*scale))):
                    d.line((x-tw/2+offset,line_y,min(x+tw/2,x-tw/2+offset+2*scale),line_y),fill='#88a6aa',width=max(1,round(scale)))

    for player,(average,count) in build_averages(results).items():
        members=[r for r in results if r.get('player')==player]
        x=min(r['x'] for r in members)-27*scale
        y=members[0]['y']-58*scale
        text=(f"AVG {average*100:.1f}%" if average is not None else 'AVG --')+f"  {count}/4"
        color=winrate_color(average) if average is not None else '#d5d9df'
        box=d.textbbox((0,0),text,font=font);tw=box[2];th=box[3]-box[1]
        d.rounded_rectangle((x-5*scale,y,x+tw+5*scale,y+th+8*scale),radius=3*scale,fill='#121a24',outline=color)
        d.text((x,y+3*scale-box[1]),text,font=font,fill=color)
    from draft_tracking import cards
    me,_,_=cards(np.asarray(im.convert('RGB').resize((2048,1018))))
    for hint in pair_hints(results+heroes,scale,me):
        d.text((hint['x'],hint['y']),hint['text'],anchor='mt',font=font,
               fill=hint['color'],stroke_width=max(1,round(2*scale)),stroke_fill='#101722')
    return out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--output',default='outputs/annotated.png');a=p.parse_args()
    im=Image.open(a.input);results=Recognizer().recognize(im);out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);annotate(im,results).save(out);out.with_suffix('.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print(f'{sum(r["accepted"] for r in results)}/{len(results)} confident matches; output: {out}')
