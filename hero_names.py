"""Read the ten player headings in one local OCR pass."""
import numpy as np
import io
import re
import subprocess
from PIL import Image
from pair_hints import ROWS


def key(text):
    return re.sub('[^A-Z]', '', text.upper())


NAMES = {key(row['name'].removeprefix('Hero: ')): ident
         for ident,row in ROWS.items() if ident < 0}
NAMES['NOHERO'] = None


def read_names(board):
    scale = board.width / 2048
    sheet = Image.new('L', (680,880), 255)
    for i in range(10):
        x = 312 if i < 5 else 1518
        y = 123 + (i%5)*166.7
        box = tuple(round(v*scale) for v in (x,y,x+255,y+25))
        rgb = np.asarray(board.crop(box).convert('RGB'))
        r,g,b = rgb.transpose(2,0,1)
        band = Image.fromarray(((r>205)&(g<115)&(b<95) | (g>185)&(r<160)&(b<125) | (rgb.min(axis=2)>210)).astype('uint8')*255)
        mask = band.point(lambda c: 0 if c>185 else 255)
        sheet.paste(mask.resize((660,60)), (10,88*i+14))
    buf = io.BytesIO()
    sheet.save(buf,format='PNG')
    try:
        output = subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm','6','tsv'],
                                input=buf.getvalue(), capture_output=True,check=True,timeout=1.5)
    except (OSError,subprocess.SubprocessError):
        return {}
    lines = ['']*10
    for line in output.stdout.decode(errors='replace').splitlines()[1:]:
        fields = line.split('\t',11)
        if len(fields)==12 and fields[0]=='5':
            index = (int(fields[7])+int(fields[9])//2)//88
            if 0<=index<10:
                lines[index]+=fields[11]
    return {str(i):NAMES[key(s)] for i,s in enumerate(lines) if key(s) in NAMES}


def resolve(board, fallback=None):
    names = read_names(board)
    assigned = {p:k for p,k in names.items() if k and list(names.values()).count(k)==1}
    for player,ident in (fallback or {}).items():
        if player not in names and ident not in names.values():
            assigned[player]=ident
    return assigned


def hero_slots(assigned, scale):
    return [dict(player=int(p),abilityId=k,accepted=True,hero=True,
                 x=(276 if int(p)<5 else 1805)*scale,
                 y=(187+167*(int(p)%5))*scale,winrate=ROWS[k]['winrate'])
            for p,k in assigned.items()]


def apply_assignments(results, assigned, scale):
    """Hide picked heroes on the board without modifying raw recognition."""
    taken = set(assigned.values())
    board = [dict(r, accepted=False) if r['hero'] and r['abilityId'] in taken
             else r for r in results]
    return board, hero_slots(assigned, scale)
