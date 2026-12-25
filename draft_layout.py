"""Calibrated board and player coordinates shared by both display modes."""
from PIL import Image


def board_box(width, height):
    scale = height / 1018 * .95
    left = width / 2 - 1042 * scale
    top = height * .025
    return round(left), round(top), round(left + 2048*scale), round(top + 1018*scale)


def prepare_image(im):
    """Normalize the centered ultrawide draft UI to the original reference."""
    if im.width / im.height > 3:
        return im.crop(board_box(*im.size))
    # A cropped board-and-players screenshot supplied for build review.
    if abs(im.width/im.height - 2458/1355) < .005:
        unit = im.width/2048
        scale = 1.135*unit
        canvas = Image.new('RGB', (round(2048*scale), round(1018*scale)), '#121923')
        canvas.paste(im, (round(181*unit), round(42*unit)))
        return canvas
    return im

def side_slots(w,h):
    return [(x*w/2048, y*h/1018, False, team*5+row)
            for team, xs in enumerate(([330,390,450,510], [1572,1632,1692,1752]))
            for row,y in enumerate([235,402,569,736,903]) for x in xs]

def slots(w,h):
    # Reference coordinates describe UI geometry only, never ability identities.
    coords=[]
    for y in [166,263]:
        for x in [807,900,995,1090,1184,1278]: coords.append((x,y,False))
    for y,xs in [(338,[738,834,912,993,1095,1173,1250,1344]),(403,[727,829,909,992,1096,1175,1253,1353]),(472,[717,824,905,990,1098,1178,1258,1363]),(584,[703,815,901,987,1100,1184,1267,1378]),(667,[691,809,899,986,1102,1188,1274,1391]),(754,[678,804,897,985,1105,1193,1282,1405])]:
        for j,x in enumerate(xs): coords.append((x,y,j in (0,7)))
    return [(x*w/2048,y*h/1018,hero) for x,y,hero in coords]


def hero_neighbors():
    """Standard rows contain a portrait at each end and three skills per side."""
    for left in range(12, 60, 8):
        yield left, range(left + 1, left + 4)
        yield left + 7, range(left + 4, left + 7)
