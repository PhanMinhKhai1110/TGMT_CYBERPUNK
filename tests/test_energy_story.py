"""Energy, story routing and simulation pause regression coverage."""
import os
import random
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')

from game.balance import ENERGY_ITEMS, roll_item
from main import Game, SKILLS, V, pg
from game.skills import ENERGY_COST, PREVIOUS_SKILLS
from game.story import CHAPTERS, FINAL


class StoryEnergyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.settings=patch('game.interface.CONFIG',Path(cls.temp.name)/'settings.json')
        cls.settings.start()
        cls.game=Game(False)

    @classmethod
    def tearDownClass(cls):
        pg.quit()
        cls.settings.stop()
        cls.temp.cleanup()

    def setUp(self):
        g=self.game
        g.reset()
        g.start_map()
        g.spawn=1000

    def test_all_costs_and_damage(self):
        g=self.game
        self.assertEqual(tuple(ENERGY_COST.values()),(2,2,2,13,11,10,14,16,18,20,20,24,26,30))
        g.inventory=list(SKILLS)
        for i,new in SKILLS.items():
            old=PREVIOUS_SKILLS[i]
            with self.subTest(name=new[0]):
                self.assertAlmostEqual(new[3],old[3]*(.9 if old[1]<2 else .85))
                self.assertEqual(new[4:],old[4:])
                g.energy=ENERGY_COST[i]-1
                g.energy_delay=.3
                if i==6:g.enemies=[dict(hp=100,p=V(25,0),friendly=0)]
                self.assertFalse(g.cast(i))
                self.assertEqual((g.energy_delay,g.cd[i],g.energy),(.3,0,ENERGY_COST[i]-1))
                g.energy+=1
                self.assertTrue(g.cast(i))
                self.assertEqual((g.energy,g.energy_delay),(0,.8))
                g.energy=100
                self.assertFalse(g.cast(i))
                self.assertEqual(g.energy,100)

    def test_rejection_and_held_gesture(self):
        g=self.game
        g.inventory=[0,1,6]
        self.assertFalse(g.cast(6))
        self.assertEqual((g.energy,g.cd[6]),(100,0))
        g.energy=ENERGY_COST[1]-1
        start=time.monotonic()+.01
        with patch('main.time.monotonic',return_value=start):
            for index in range(14):
                g.hands.sample=('index',(.5,.5),start+index*.06)
                g.read_gesture()
                if index==7:g.energy=100
            g.hands.sample=(None,(0,0),0)
        self.assertEqual((g.energy,g.cd[1]),(100,0))

    def test_repeat_checks_every_new_sample(self):
        g=self.game
        t=time.monotonic()+.1
        def send(pose='fist',age=0):
            nonlocal t
            t+=.05
            g.hands.sample=(pose,(.5,.5),t)
            with patch('main.time.monotonic',return_value=t+age):g.read_gesture()
        with patch.dict(g.controls,auto=1),patch.object(g,'cast',wraps=g.cast) as cast:
            for _ in range(12):send()
            self.assertEqual(cast.call_count,1)
            g.cd[0]=0
            g.energy=0
            send()
            self.assertEqual(cast.call_count,1)
            g.energy=100
            send()
            self.assertEqual(cast.call_count,2)
            g.cd[0]=0
            send('relaxed')
            send(None)
            send(age=1)
            self.assertEqual(cast.call_count,2)
        g.hands.sample=(None,(0,0),0)

    def test_delayed_regeneration_and_pause(self):
        g=self.game
        self.assertTrue(g.cast(0))
        g.update(.75)
        self.assertEqual(g.energy,100-ENERGY_COST[0])
        g.update(.2)
        self.assertAlmostEqual(g.energy,100-ENERGY_COST[0]+.15*5)
        g.energy_boost=4
        snapshot=(g.energy,g.elapsed,g.energy_boost,g.cd.copy())
        for state in ('story','wheel','choice','loadout','menu','win','lose'):
            g.state=state
            g.update(1.)
            self.assertEqual((g.energy,g.elapsed,g.energy_boost,g.cd),snapshot)
        g.state='play'
        g.paused=True
        g.update(1.)
        self.assertEqual((g.energy,g.elapsed,g.energy_boost,g.cd),snapshot)
        g.paused=False
        g.update(.5)
        self.assertEqual(g.energy,100)

    def test_regen_frame_rate_and_frozen_delay(self):
        g=self.game
        for fps in (30,60,144):
            with self.subTest(fps=fps):
                g.energy=10
                g.energy_delay=.8
                for frame in range(2*fps):
                    g.regenerate(1/fps)
                    self.assertAlmostEqual(g.energy,10+5*max(0,(frame+1)/fps-.8))
        g.energy_delay=.8
        g.energy_boost=8
        for state in ('wheel','story','play'):
            g.state=state
            g.paused=state=='play'
            g.update(1)
            self.assertEqual((g.energy_delay,g.energy_boost),(.8,8))
            self.assertAlmostEqual(g.energy,16)
        g.paused=False
        g.update(.8)
        self.assertAlmostEqual(g.energy,16)
        g.update(.1)
        self.assertAlmostEqual(g.energy,16.8)

    def test_items_and_booster(self):
        g=self.game
        for name,(amount,_) in ENERGY_ITEMS.items():
            self.assertIn(name,g.item_sprites)
            if not amount:continue
            g.items=[[g.p.copy(),name]]
            g.energy=100
            g.update(.01)
            self.assertEqual(len(g.items),1)
            g.energy=0
            g.energy_delay=.8
            g.update(.01)
            self.assertEqual(g.energy,amount)
            self.assertFalse(g.items)
            g.update(.01)
            self.assertEqual(g.energy,amount)
            g.energy=98
            self.assertTrue(g.collect_energy(name))
            self.assertEqual(g.energy,100)
            self.assertIn('+2 ',g.energy_message)
        g.energy=0
        g.energy_delay=.5
        g.items=[[g.p.copy(),'Energy Booster']]
        g.update(.1)
        self.assertEqual(g.energy_boost,8)
        g.regenerate(1.4)
        self.assertAlmostEqual(g.energy,8)
        g.collect_energy('Energy Booster')
        self.assertEqual(g.energy_boost,8)
        g.regenerate(9)
        self.assertAlmostEqual(g.energy,8+8*8+5)

    def test_drop_distribution(self):
        for lucky,rate in ((False,.60),(True,.92)):
            rng=random.Random(2077)
            samples=[roll_item(lucky,rng) for _ in range(50000)]
            total=len(samples)-samples.count(None)
            count=sum(samples.count(key) for key in ENERGY_ITEMS)
            self.assertAlmostEqual(total/len(samples),rate,delta=.01)
            self.assertAlmostEqual(count/total,.25,delta=.01)
            for name,(_,weight) in ENERGY_ITEMS.items():
                self.assertAlmostEqual(samples.count(name)/count,weight/100,delta=.015)

    def test_all_chapters_and_final_routes(self):
        g=self.game
        g.inventory=[0,1,2]
        for stage,chapter in enumerate(CHAPTERS):
            g.stage=stage
            g.energy=46
            g.begin_story()
            self.assertEqual(g.story.pages[-1],chapter)
            g.story.update(1)
            g.draw()
            g.key(pg.K_s)
            self.assertEqual(g.state,'play')
            self.assertEqual(g.energy,66 if stage else 46)
            if stage==0:continue
            g.state='choice'
            g.key(pg.K_b)
            self.assertEqual(g.state,'loadout')
            g.selected=[0,1,2]
            g.key(pg.K_RETURN)
            self.assertEqual(g.story.pages,[FINAL])
            self.assertEqual(g.state,'story')
            g.update(3)
            self.assertEqual(g.energy,66)
            g.action(('skip',))
            self.assertEqual((g.state,g.energy,g.elapsed),('boss',86,0))
            g.action(('skip',))
            self.assertEqual(g.energy,86)
        g.reset()
        self.assertEqual((g.energy,g.stage,g.state),(100,0,'menu'))


if __name__=='__main__':
    unittest.main()
