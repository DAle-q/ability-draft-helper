import unittest
from PIL import Image
from overlay.worker import recognize_overlay
from recognizer import prepare_image,slots
import tempfile
from pathlib import Path

class OverlayTests(unittest.TestCase):
    def test_menu_has_no_labels(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'menu.png';Image.new('RGB',(5120,1440),'#000000').save(p)
            self.assertEqual(recognize_overlay(p)['labels'],[])
    def test_inverse_crop_coordinates(self):
        im=Image.new('RGB',(5120,1440));normalized=prepare_image(im)
        scale=1440/1018*.95;left=round(2560-1042*scale);top=round(1440*.025)
        x,y,_=slots(*normalized.size)[0]
        # Inverting the crop must reproduce the original source pixel.
        px,py=round(left+x),round(top+y)
        im.putpixel((px,py),(255,0,0))
        self.assertEqual(prepare_image(im).getpixel((px-left,py-top)),(255,0,0))

    def test_side_averages_and_retention_tags(self):
        from unittest.mock import patch
        from PIL import ImageDraw
        image=Image.new('RGB',(5120,1440))
        scale=1440/1018*.95
        left=round(2560-1042*scale);top=round(1440*.025)
        draw=ImageDraw.Draw(image)
        for x1,y1,x2,y2 in [(750,112,785,140),(1295,110,1340,142)]:
            draw.rectangle((left+round(x1*scale),top+round(y1*scale),
                            left+round(x2*scale),top+round(y2*scale)),fill='#00ff00')
        rows=[dict(x=807*scale,y=166*scale,hero=False,accepted=True,abilityId=1,winrate=.54),
              dict(x=330*scale,y=235*scale,hero=False,accepted=True,abilityId=2,winrate=.50,player=0),
              dict(x=390*scale,y=235*scale,hero=False,accepted=True,abilityId=3,winrate=.54,player=0),
              dict(x=450*scale,y=235*scale,hero=False,accepted=False,abilityId=4,winrate=.99,player=0)]
        with tempfile.TemporaryDirectory() as directory,patch('overlay.worker.Recognizer') as engine:
            path=Path(directory)/'draft.png';image.save(path)
            engine.return_value.recognize.return_value=rows
            data=recognize_overlay(path)
        labels=data['labels']
        self.assertEqual(len(labels),4)
        self.assertEqual([r['side'] for r in labels],[False,True,True,True])
        self.assertEqual(labels[-1]['text'],'AVG 52.0%  2/4')
        self.assertEqual(labels[-1]['align'],'left')
        self.assertAlmostEqual(labels[0]['x'],left+807*scale)
        self.assertAlmostEqual(labels[0]['y'],top+166*scale+22*prepare_image(image).width/2048)
