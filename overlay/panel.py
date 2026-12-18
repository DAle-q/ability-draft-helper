"""Click-through pair list in the left margin of the 32:9 game window."""
import json
from functools import lru_cache
from pathlib import Path
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QColor, QFont, QPixmap

ROOT = Path(__file__).resolve().parents[1]
ICONS = {m['abilityId']:m for m in json.loads((ROOT/'data/icon-manifest.json').read_text())
         if m['status']=='ok'}
TITLES = {'mine':'FOR YOU','deny':'DENY','open':'OPEN','built':'BUILT','other':'TAKEN 1/2'}


@lru_cache(maxsize=100)
def icon(ident):
    return QPixmap(str(ROOT/ICONS[ident]['path']))


def draw_pairs(p, pairs, width, height):
    if not pairs:
        return
    p.save()
    scale = height/1440
    p.translate(width/2-2110*scale, 210*scale)
    p.scale(scale,scale)
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(9,18,26,228))
    p.drawRoundedRect(0,0,930,86+108*len(pairs),20,20)

    def text(x,y,w,value,color,size,right=False):
        font=QFont('DejaVu Sans')
        font.setBold(True)
        font.setPixelSize(size)
        p.setFont(font)
        p.setPen(QColor(color))
        align=Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft
        value=p.fontMetrics().elidedText(value,Qt.TextElideMode.ElideRight,w)
        p.drawText(QRect(x,y-22,w,44),align|Qt.AlignmentFlag.AlignVCenter,value)

    text(26,36,500,'ABILITY PAIRS','#e2edf4',25)
    text(730,36,174,'PAIR WR','#9fb7c6',20,True)
    for i,row in enumerate(pairs):
        y=125+108*i
        color=row['color']
        p.fillRect(24,y-54,882,1,QColor('#364551'))
        text(25,y-15,110,row['letter'],color,30)
        text(25,y+17,110,TITLES[row['kind']],color,16)
        for x,ident in zip((140,485),row['ids']):
            entry=ICONS.get(ident)
            if entry:
                pix=icon(ident)
                size=min(pix.width(),pix.height())
                p.drawPixmap(QRect(x,y-36,72,72),pix,
                             QRect((pix.width()-size)//2,(pix.height()-size)//2,size,size))
            name=entry['name'].removeprefix('Hero: ') if entry else str(ident)
            text(x+84,y,201,name,'#f6f9ff',17 if len(name)>16 else 19)
        text(442,y,36,'+','#95adbf',28)
        text(772,y,132,f"{row['rate']:.1%}",color,30,True)
    p.restore()
