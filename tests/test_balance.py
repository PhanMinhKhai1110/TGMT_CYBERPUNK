"""Regression tests for balance, protection effects and display settings."""
import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')

from main import Game, V, SKILLS, pg, ENEMY_TYPES
from game.world import TIMES, RATES, CAPS, ROBOT_STATS, pressure, spawn_interval, enemy_cap
from game import interface


class BalanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.file=Path(cls.temp.name)/'settings.json'
        cls.config=patch.object(interface,'CONFIG',cls.file)
        cls.config.start()
        cls.game=Game(False)

    @classmethod
    def tearDownClass(cls):
        pg.quit()
        cls.config.stop()
        cls.temp.cleanup()

    def setUp(self):
        self.g=self.game
        self.g.reset()
        self.g.start_map()
        self.g.spawn=1000

    def test_shield_transparency_and_movement(self):
        g=self.g
        g.items.append([g.p.copy(),'ARMOR'])
        g.update(.01)
        self.assertEqual(g.shield,3)
        for reflect in (False,True):
            g.reflect=reflect
            for d in (V(1,0),V(-1,0),V(0,1),V(0,-1)):
                g.p=d*1900
                g.cam=g.p-V(480,275)
                center=g.screenpos(g.p)
                g.screen.fill((0,0,0))
                g.draw_ghost(center)
                interior=pg.Rect(459,254,42,42)
                before=pg.image.tostring(g.screen.subsurface(interior),'RGB')
                g.draw_shield(center)
                self.assertEqual(before,pg.image.tostring(g.screen.subsurface(interior),'RGB'))
                self.assertEqual(g.shield_surface.get_at((40,40)).a,0)
                self.assertGreater(g.screen.get_at((514,275)).b,0)
        g.p=V()
        g.shield=.2
        g.draw_shield(V(480,275))
        self.assertLess(g.shield_surface.get_alpha(),130)
        g.update(.2)
        self.assertFalse(g.reflect)
        self.assertEqual(g.shield,0)
        self.assertIsNotNone(g.shield_burst)

    def test_shield_interception(self):
        g=self.g
        g.shield=3
        g.shots=[dict(p=V(1,0),v=V(-100,0),life=1,enemy=True,d=20)]
        g.update(.01)
        self.assertEqual(g.hp,100)
        self.assertGreater(g.shield_hit_until,g.elapsed)
        self.assertAlmostEqual(g.shield,2.99)

    def test_skill_cooldowns(self):
        g=self.g
        expected=[.28,.924,1.54,1.65,3.3,1.65,4.125,4.6,4.6,5.52,6.12,7.14,7.14,8.16]
        self.assertEqual([s[2] for s in SKILLS.values()],expected)
        g.inventory=list(SKILLS)
        for stage in (0,4,0):
            g.stage=stage
            g.start_map()
            for i,cd in zip(SKILLS,expected,strict=True):
                g.energy=100
                if i==6:g.enemies=[dict(hp=100,p=V(50,0),friendly=0)]
                self.assertTrue(g.cast(i))
                self.assertAlmostEqual(g.cd[i],cd)
                self.assertFalse(g.cast(i))

    def test_no_permanent_protection_from_stacked_items(self):
        g=self.g
        g.inventory=[0,9,10]
        g.energy_saver=12
        for i in g.inventory:g.cast(i)
        for key in ('CD','ENERGY'):
            g.items.append([V(),key])
            g.update(.01)
            self.assertGreater(g.cd[0],0)
            self.assertGreaterEqual(g.cd[9]-g.shield,.3999)
            self.assertGreaterEqual(g.cd[10]-g.freeze,.3999)
        for _ in range(300):g.update(.01)
        self.assertFalse(g.freeze)
        self.assertFalse(g.shield)
        self.assertFalse(g.cast(10))
        for _ in range(40):g.update(.01)
        self.assertTrue(g.cast(10))

    def test_profiles_and_spawn_spacing(self):
        g=self.g
        self.assertEqual(set(ROBOT_STATS),{name for group in ENEMY_TYPES for name in group})
        for k,group in enumerate(ENEMY_TYPES):
            for model in group:
                hp,damage,speed,delay=ROBOT_STATS[model]
                self.assertGreater(hp,30+23*k)
                self.assertGreater(damage,10+4*k)
                self.assertLess(delay,.8)
                g.enemies=[dict(model=model,kind=k,hp=hp,hit=0,friendly=0,p=V(340,0))]
                g.buildings=[]
                g.update(.01)
                self.assertAlmostEqual(g.enemies[0]['p'].x,340-.01*speed)
                g.enemies[0]['p']=V(19,0)
                g.hp=100
                g.update(.01)
                self.assertAlmostEqual(g.hp,100-damage*.90)
                self.assertAlmostEqual(g.enemies[0]['hit'],delay)
        g.enemies.clear()
        g.elapsed=TIMES[0]-.01
        for _ in range(20):g.spawn_enemy()
        self.assertGreater(len(g.enemies),10)
        for j,e in enumerate(g.enemies):
            self.assertGreaterEqual(g.p.distance_to(e['p']),205)
            for other in g.enemies[:j]:
                self.assertGreaterEqual(e['p'].distance_to(other['p']),48)

    def test_pressure_curve(self):
        for stage,total in enumerate(TIMES):
            self.assertEqual(enemy_cap(stage,0),round(CAPS[stage]*1.3))
            values=[pressure(stage,total*i/1000) for i in range(1001)]
            self.assertEqual(values,sorted(values))
            self.assertLess(max(b-a for a,b in zip(values,values[1:])),.01)
            for p,mult in zip((.1,.35,.6,.8,.95),(1,1.15,1.35,1.6,1.8)):
                self.assertAlmostEqual(60/spawn_interval(stage,total*p),RATES[stage]*1.25*mult)

    def test_display_confirmation_timeout_and_modes(self):
        g=self.g
        g.overlay='settings'
        g.tab=4
        g.sync_display()
        original=g.display_draft.copy()
        hands=g.hands
        for mode in interface.MODES:
            sizes=g.size_choices(mode)
            if not sizes:continue
            w,h=g.desktop if mode=='full' else sizes[0]
            g.display_draft.update(mode=mode,width=w,height=h,scale=150,limit=30)
            g.apply_display()
            self.assertIsNotNone(g.display_pending)
            g.draw()
            self.assertEqual(pg.display.get_surface().get_size(),(w,h))
            self.assertIs(g.hands,hands)
            with patch('game.interface.time.monotonic',return_value=g.display_pending[1]+.1):
                g.display_tick()
            self.assertEqual(g.display_draft,original)
            self.assertEqual(pg.display.get_surface().get_size(),(original['width'],original['height']))
        g.action(('screen_step','resolution',1))
        g.action(('screen_step','scale',1))
        g.action(('screen_step','limit',1))
        g.action(('apply',))
        g.key(pg.K_RETURN)
        saved=json.loads(self.file.read_text())
        self.assertEqual(saved['scale'],125)
        self.assertEqual(saved['limit'],120)
        g.action(('defaults',))
        g.apply_display()
        g.key(pg.K_ESCAPE)
        self.assertEqual(g.cfg,saved)

    def test_reference_canvas_mouse_and_scaling(self):
        g=self.g
        for size in interface.SIZES:
            with patch('pygame.display.get_surface') as surface:
                surface.return_value.get_size.return_value=size
                box=g.viewport()
                self.assertTrue(pg.Rect((0,0),size).contains(box))
                self.assertAlmostEqual(box.width/box.height,960/680,delta=.003)
                self.assertEqual(g.logical_mouse(box.topleft),(0,0))
                self.assertEqual(g.logical_mouse(box.bottomright),(960,680))
        for scale in interface.SCALES:
            g.cfg['scale']=scale
            g.draw()
            self.assertEqual(g.screenpos(g.p),V(480,275))

    def test_settings_restart_and_invalid_data(self):
        g=self.g
        g.change('scale',125)
        g.change('camera',3)
        g.change('preview',False)
        restarted=Game(False)
        self.assertEqual(restarted.cfg,g.cfg)
        self.file.write_text('{"width": -40, "limit": 999, "mode": "invalid", "scale": 42}')
        safe=Game(False)
        self.assertEqual(safe.cfg['mode'],'resize')
        self.assertEqual(safe.cfg['scale'],100)
        self.assertEqual(safe.cfg['limit'],60)
        self.assertGreater(safe.cfg['width'],0)


if __name__=='__main__':
    unittest.main()

