import json
import unittest
import numpy as np
from draft_tracking import observe
from pair_hints import pair_hints, ROWS


class Tracking(unittest.TestCase):
    def test_hero_transition(self):
        image=np.zeros((1018,2048,3),dtype=np.uint8)
        image[120:270,236]=[55,255,0]
        image[285:430,1845]=[245,235,202]
        image[380:420,780:820]=150
        hero=dict(hero=True,x=800,y=400,abilityId=-76,accepted=True)
        first=observe(image,[hero],None,100)
        self.assertEqual((first['me'],first['turn']),(0,6))
        image[380:420,780:820]=12
        image[310:380,1780:1831:2]=200
        second=observe(image,[hero],json.loads(json.dumps(first)),103)
        self.assertEqual(second['heroes'],{'6':-76})
        self.assertFalse(observe(image,[hero],first,120)['heroes'])
        image[145:215,250:301:2]=200
        self.assertFalse(observe(image,[hero],first,103)['heroes'])

    def test_personal_and_deny(self):
        picks=[dict(ROWS[k],accepted=True,x=50,y=50) for k in (5320,5276)]
        picks[0]['player']=0
        mine=list(pair_hints(picks,1,0))
        self.assertEqual(mine[1]['text'],'A 58.7%')
        self.assertNotEqual(mine[1]['color'],list(pair_hints(picks,1,5))[1]['color'])
        picks[1]['player']=6
        self.assertFalse(list(pair_hints(picks,1,0)))
