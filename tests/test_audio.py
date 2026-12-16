"""Exercise SDL mixing with the dummy device and real game assets."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from main import Game, pg, TIMES, ITEM_INFO, SKILLS
from game.audio import AudioManager, theme, VOLUMES
from game.config import DEFAULT, load_settings


class AudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.file=Path(cls.temp.name)/'settings.json'
        cls.settings=patch('game.interface.CONFIG',cls.file)
        cls.settings.start()
        cls.g=Game(False)
        cls.g.audio.preload()

    @classmethod
    def tearDownClass(cls):
        pg.quit()
        cls.settings.stop()
        cls.temp.cleanup()

    def setUp(self):
        g=self.g
        g.reset()
        g.cfg.update(DEFAULT)
        pg.mixer.stop()
        cache=g.audio.cache
        g.audio=AudioManager(g.cfg)
        g.audio.cache=cache
        self.a=g.audio

    def test_bank(self):
        bank=self.a.cache
        self.assertEqual(len(bank),93)
        for key,sound in bank.items():
            self.assertIsNotNone(sound,key)
            self.assertGreater(sound.get_length(),.04,key)
            self.assertTrue(any(sound.get_raw()[:96000]),key)
        music=[v for k,v in bank.items() if k.startswith('music/')]
        self.assertEqual(len(music),20)
        self.assertEqual(len({hash(v.get_raw()) for v in music}),20)
        for i in range(len(SKILLS)):self.assertIn(f'skills/skill_{i:02}',bank)
        for name in ITEM_INFO:
            if name!='CORE':self.assertIn('items/'+name.lower().replace(' ','_'),bank)

    def test_map_threshold_return_and_pause(self):
        g=self.g
        for stage,total in enumerate(TIMES):
            g.stage=stage
            g.start_map()
            g.elapsed=.75*total-.01
            g.soundtrack()
            self.assertEqual(self.a.target,f'map_{stage+1:02}_normal')
            g.paused=True
            self.a.tick(20,True)
            g.soundtrack()
            self.assertEqual(self.a.target,f'map_{stage+1:02}_normal')
            g.paused=False
            g.elapsed=.75*total
            hot=f'map_{stage+1:02}_critical'
            with patch.object(self.a,'switch',wraps=self.a.switch) as switch:
                for _ in range(8):g.soundtrack()
                switch.assert_called_once_with(hot)
            for state,key in [('wheel','neural_roulette'),('skill_verification','training'),('play',hot)]:
                g.state=state
                g.soundtrack()
                self.assertEqual(self.a.target,key)
            g.cfg['critical']=False
            self.assertTrue(theme(g).endswith('_normal'))
            g.cfg['critical']=True
            g.elapsed=total-min(10,total//6)-.1
            g.soundtrack()
            self.assertNotIn('ten',self.a.warned)
            g.elapsed+=.1
            for _ in range(5):g.soundtrack()
            self.assertIn('ten',self.a.warned)

    def test_core_warning_once(self):
        g=self.g
        g.start_map()
        g.core=[g.p.copy(),3.01]
        self.assertAlmostEqual(self.a.cache['alerts/expire'].get_volume(),.55,delta=.01)
        with patch.object(self.a,'play') as play:
            for remaining in (3.01,3,2.5,1):
                g.core[1]=remaining
                g.soundtrack()
                calls=[c for c in play.call_args_list if c.args[0]=='alerts/expire']
                self.assertEqual(len(calls),int(remaining<=3))

    def test_real_wheel_and_check(self):
        from tests.test_verification import complete
        g=self.g
        g.load_records(None)
        g.start_map()
        g.elapsed=48
        g.soundtrack()
        g.open_core_wheel()
        g.draw()
        self.assertEqual(self.a.target,'neural_roulette')
        with patch.object(self.a,'play',wraps=self.a.play) as play:
            g.wheel_time=1.
            g.draw_core_wheel()
            g.draw_core_wheel()
            self.assertEqual(sum(c.args[0]=='rewards/tick' for c in play.call_args_list),1)
        g.wheel_time=2.5
        g.confirm_core_wheel()
        g.soundtrack()
        self.assertEqual(self.a.target,'training')
        complete(g)
        g.soundtrack()
        self.assertEqual(self.a.target,'map_01_critical')
        self.assertEqual(g.elapsed,48)
        self.assertIn('gestures/sync',self.a.last)

    def test_lobby_and_phases(self):
        g=self.g
        for overlay in (None,'settings','inventory','guide','records'):
            g.overlay=overlay
            self.assertEqual(theme(g),'lobby')
        g.overlay=None
        g.start_map(True)
        for hp,phase in [(900,1),(540,2),(270,3)]:
            g.boss_hp=hp
            g.draw()
            self.assertEqual(self.a.target,f'boss_phase_{phase:02}')
        self.assertIn('alerts/phase',self.a.last)
        g.enter_lab()
        self.assertEqual(theme(g),'training')

    def test_crossfade_and_priority(self):
        a=self.a
        a.switch('lobby')
        a.tick(2)
        a.switch('story')
        a.tick(.7)
        self.assertTrue(all(c.get_busy() and c.get_volume()>0 for c in a.channels[:2]))
        stored=a.cfg.copy()
        a.play('rewards/rarity3',important=True)
        a.tick(.2)
        self.assertLess(a.duck,1)
        a.priority_until=0
        a.tick(2)
        self.assertEqual(a.duck,1)
        self.assertEqual(a.cfg,stored)
        self.assertEqual(sum(c.get_busy() for c in a.channels[:2]),1)
        for i in range(15):a.play(f'skills/skill_{i:02}')
        self.assertTrue(a.play('alerts/ten'))
        self.assertFalse(a.play('alerts/ten'))
        self.assertTrue(a.channels[16].get_busy())
        a.cfg['mute']=True
        a.volume()
        self.assertTrue(all(c.get_volume()==0 for c in a.channels if c.get_busy()))

    def test_settings_and_failed_cast(self):
        g=self.g
        g.start_map()
        g.energy=0
        self.assertFalse(g.cast(0))
        self.assertNotIn('skills/skill_00',self.a.last)
        g.energy=100
        self.assertTrue(g.cast(0))
        self.assertIn('skills/skill_00',self.a.last)
        for k in VOLUMES:
            g.dragging=(k,330,400)
            g.slider_move(430)
            g.slider_end()
            self.assertEqual(g.cfg[k],25)
        g.change('gesture_audio',False)
        self.assertFalse(self.a.play('gestures/pose'))
        g.change('critical',False)
        g.change('mute',True)
        saved,_=load_settings(self.file)
        for k in (*VOLUMES,'critical','mute','gesture_audio'):self.assertEqual(saved[k],g.cfg[k])

    def test_missing_and_disabled(self):
        a=AudioManager(DEFAULT.copy(),Path(self.temp.name))
        with self.assertLogs(level='WARNING') as log:
            a.switch('lobby')
            for _ in range(4):self.assertFalse(a.play('interface/menu'))
        self.assertEqual(len(log.output),2)
        with patch('pygame.mixer.get_init',return_value=None):
            silent=AudioManager(DEFAULT.copy())
            silent.update(self.g)
            self.assertFalse(silent.play('alerts/phase'))

