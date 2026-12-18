"""Click-through pair list in the left margin of the 32:9 game window."""
import json
from functools import lru_cache
from pathlib import Path
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QColor, QFont, QPixmap

ROOT = Path(__file__).resolve().parents[1]
ICONS = {m['abilityId']:m for m in json.loads((ROOT/'data/icon-manifest.json').read_text())
         if m['status']=='ok'}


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
    p.drawRoundedRect(0, 0, 810, 12 + 108*len(pairs), 20, 20)

    def draw_icon(x, y, ident):
        if ident not in ICONS:
            return
        pix = icon(ident)
        size = min(pix.width(), pix.height())
        source = QRect((pix.width()-size)//2, (pix.height()-size)//2, size, size)
        p.drawPixmap(QRect(x, y, 80, 80), pix, source)

    font = QFont('DejaVu Sans')
    font.setBold(True)
    font.setPixelSize(29)
    p.setFont(font)
    for i, row in enumerate(pairs):
        y = 20 + 108*i
        color = QColor(row['color'])
        if i:
            p.fillRect(20, y-14, 770, 1, QColor('#364551'))
        p.fillRect(14, y, 5, 80, color)
        draw_icon(30, y-10, row['anchor'])
        p.save()
        small = QFont(font)
        small.setPixelSize(19)
        p.setFont(small)
        p.setPen(QColor('#e2edf4'))
        if row.get('solo') is not None:
            p.drawText(QRect(26, y+70, 88, 24), Qt.AlignmentFlag.AlignCenter,
                       f"{row['solo']:.1%}")
        p.restore()
        p.setPen(color)
        p.drawText(QRect(110, y, 48, 80), Qt.AlignmentFlag.AlignCenter, '+')
        for j, (ident, rate) in enumerate(row['partners']):
            x = 158 + 218*j
            draw_icon(x, y, ident)
            first = row.get('first', [])
            if first and first[j] is not None:
                arrow = '←' if first[j] == row['anchor'] else '→'
                p.save()
                p.setPen(QColor('#ffd776'))
                p.drawText(QRect(x+88, y+52, 104, 32), Qt.AlignmentFlag.AlignCenter, arrow)
                p.restore()
            p.drawText(QRect(x+88, y, 125, 80), Qt.AlignmentFlag.AlignVCenter |
                       Qt.AlignmentFlag.AlignLeft, f'{rate:.1%}')
    p.restore()
