"""Simulate fresh right-hand frames without touching the player's camera/profile."""
import os
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from main import Game, SKILLS, V, pg, TIMES
from game.gestures import HandShape, STEPS, MOTION, DEFAULTS
from game.verification import SKILL_VERIFICATION, SKILL_RECEIVED
from game.world import ROBOT_STATS
from tests.test_vision import landmarks, path


class Samples:
    def __init__(self,g):
        self.g=g
        self.t=time.monotonic()+.1

    def send(self,pose=None,x=0,y=0,connected=True):
        g=self.g
        self.t+=.05
        hand=g.hands
        hand.frame=bytes(480*360*3) if connected else None
        hand.shape=HandShape(landmarks(pose)) if pose else None
        raw=hand.shape.pose if pose else None
        hand.unit=.17
        hand.last=self.t
        hand.sample=(raw,(.5+x*.17,.5+y*.17),self.t)
        with patch('time.monotonic',return_value=self.t):g.update(.05)

    def neutral(self):
        for _ in range(11):self.send()

    def use(self,i):
        self.neutral()
        for step in STEPS[i]:
            if step in MOTION:points=path(step)
            else:
                pose=step
                points=[(0,0)]*5
            for x,y in points:self.send(pose,x,y)
        for _ in range(6):self.send(pose,*points[-1])


def complete(g):
    """Opt into training and verify the actual effects."""
    if g.state==SKILL_RECEIVED:g.key(pg.K_RETURN)
    if g.state!=SKILL_VERIFICATION:return
    samples=Samples(g)
    v=g.verification
    with patch.multiple(g.hands,frame=None,shape=None,last=0,sample=(None,(0,0),0)):
        for j in range(3):
            samples.use(v.skill)
            assert v.streak==j+1,(v.skill,v.streak,v.note)
        g.action(('check','continue'))


class VerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g=Game(False)
        cls.g.controls=DEFAULTS.copy()

    @classmethod
    def tearDownClass(cls):
        pg.quit()

    def setUp(self):
        g=self.g
        g.load_records(None)
        g.controls=DEFAULTS.copy()
        g.hands.frame=None
        g.hands.shape=None
        g.hands.last=0
        g.hands.sample=(None,(0,0),0)
        g.reset()
        g.start_map()
        self.samples=Samples(g)

    def test_pair_cost_only_after_final_pose(self):
        g=self.g
        g.inventory=list(range(len(SKILLS)))
        g.spawn=100
        with patch.object(g,'cast',wraps=g.cast) as cast:
            for i,first,last,cost in [(7,'pinch','open',16),(11,'ok','v',20)]:
                g.energy=100
                cast.reset_mock()
                for _ in range(6):self.samples.send(first)
                self.assertEqual(g.energy,100)
                cast.assert_not_called()
                for _ in range(12):self.samples.send(last)
                cast.assert_called_once_with(i,0)
                self.assertEqual(g.energy,100-cost)

    def test_all_effects(self):
        g=self.g
        for i in range(len(SKILLS)):
            with self.subTest(skill=SKILLS[i][0]):
                g.begin_check(i,'practice')
                g.draw()
                complete(g)
                self.assertTrue(g.verified(i))
                self.assertEqual(g.inventory,[0])
                self.assertEqual(g.overlay,'inventory')
                g.overlay=None

    def test_streak_and_shortcuts(self):
        g=self.g
        g.reward(10,'core')
        g.key(pg.K_RETURN)
        v=g.verification
        self.samples.use(10)
        for _ in range(12):self.samples.send('open')
        self.assertEqual(v.streak,1)
        for _ in range(10):self.samples.send(connected=False)
        self.assertEqual(v.streak,1)
        for key in [pg.K_RETURN,pg.K_n,pg.K_b,pg.K_1,pg.K_SPACE]:g.key(key)
        g.action(('check','continue'))
        self.assertFalse(g.cast(10))
        self.assertEqual(g.state,SKILL_VERIFICATION)
        self.assertEqual(g.inventory,[0,10])
        self.samples.use(1)
        self.assertEqual(v.streak,0)
        self.assertEqual(g.book['check10_confused1'],1)

    def test_invalid_sequence_and_no_effect(self):
        g=self.g
        g.reward(14,'core')
        g.key(pg.K_RETURN)
        self.samples.use(14)
        self.samples.neutral()
        for pose in ('ok','fist','v'):
            for _ in range(8):self.samples.send(pose)
        self.assertEqual(g.verification.streak,0)
        self.assertEqual(g.verification.errors,1)
        with patch.object(g.verification.scene,'cast',return_value=True):
            self.samples.use(14)
        self.assertEqual(g.verification.streak,0)

    def test_frozen_world_and_settings(self):
        g=self.g
        g.hp,g.energy=61,29
        g.boost=7
        g.cd[0]=.13
        g.p=V(90,24)
        g.enemies=[dict(p=V(28,31),hp=41,kind=0,hit=0,friendly=0)]
        g.items=[[V(8,6),'HP']]
        g.shots=[{'p':V(31,7)}]
        g.fx=[[V(50,0),12,.2,(255,0,0)]]
        def snapshot():
            return repr((g.hp,g.energy,g.p,g.cam,g.elapsed,g.r(),g.enemies,g.boost,g.cd,g.items,g.shots,g.fx,g.used))
        before=snapshot()
        g.reward(7,'core')
        g.key(pg.K_RETURN)
        g.action(('check','calibrate'))
        self.assertEqual(g.tab,5)
        g.action(('back',))
        self.assertEqual(g.verification.skill,7)
        self.samples.use(7)
        self.assertEqual(g.verification.streak,1)
        self.assertEqual(snapshot(),before)
        g.check_action('retry')
        complete(g)
        self.assertEqual(snapshot(),before)
        self.assertTrue(g.release_required)
        self.assertEqual(g.totalcores,1)
        self.assertEqual(g.inventory,[0,7])
        g.confirm_core_wheel()
        self.assertEqual(g.totalcores,1)

    def test_cached_and_cancelled(self):
        g=self.g
        with TemporaryDirectory() as directory:
            g.load_records(Path(directory))
            g.reward(9,'core')
            complete(g)
            g.reset()
            g.load_records(Path(directory))
            g.start_map()
            g.reward(9,'core')
            self.assertEqual(g.inventory,[0,9])
            g.controls['left']+=.1
            self.assertTrue(g.verified(9))
            g.controls['motion']+=.1
            self.assertTrue(g.verified(9))
            g.key(pg.K_TAB)
            g.reward(11,'core')
            g.key(pg.K_RETURN)
            g.key(pg.K_ESCAPE)
            self.assertEqual(g.state,'play')
            self.assertEqual(g.inventory,[0,9,11])
            self.assertEqual(g.totalcores,2)

    def test_controls_never_force_practice(self):
        g=self.g
        g.reward(9,'core')
        complete(g)
        g.controls['motion']+=.05
        g.update(.02)
        self.assertEqual(g.state,'play')
        self.assertIsNone(g.verification)
        self.assertTrue(g.verified(9))
        self.assertTrue(g.cast(9))

    def test_skip_streaks_and_partial_chain(self):
        g=self.g
        for count in (0,1,2):
            g.reset()
            g.start_map()
            g.hp,g.energy,g.boost=67,41,8
            g.cd[0]=.4
            g.elapsed=TIMES[0]*.8
            g.reward(14,'core')
            self.assertEqual(g.inventory,[0,14])
            g.key(pg.K_RETURN)
            self.assertEqual(g.practice_status(14),'Đang luyện tập')
            for _ in range(count):self.samples.use(14)
            self.samples.neutral()
            for _ in range(6):self.samples.send('ok')
            self.assertEqual(g.gestures.chain,('ok',))
            self.assertEqual(g.verification.streak,count)
            self.samples.send(connected=False)
            g.draw()
            self.assertIn(('check','skip'),[a for _,a in g.buttons])
            g.key(pg.K_TAB)
            g.action(('check','skip'))
            self.assertFalse(g.gestures.chain)
            self.assertIsNone(g.verification)
            self.assertEqual(g.state,'play')
            self.assertEqual((g.hp,g.energy,g.boost,g.cd[0],g.elapsed),(67,41,8,.4,TIMES[0]*.8))
            self.assertEqual(g.practice_status(14),'Chưa luyện tập')
            self.assertEqual(g.totalcores,1)
            g.soundtrack()
            self.assertEqual(g.audio.target,'map_01_critical')
            self.assertTrue(g.cast(14))
            self.assertEqual(g.energy,11)
            self.assertGreater(g.cd[14],0)

    def test_settle_skip_and_repeat(self):
        g=self.g
        with patch('main.roll_core_skill',return_value=4) as roll:
            g.open_core_wheel()
            g.wheel_time=2.399
            g.draw()
            self.assertEqual(g.inventory,[0])
            g.wheel_time=2.4
            g.draw()
            g.draw()
            self.assertIn(('skip_reward',),[a for _,a in g.buttons])
            self.assertEqual(g.inventory,[0,4])
            self.assertEqual(g.totalcores,1)
            for _ in range(3):g.action(('skip_reward',))
            self.assertTrue(g.cast(4))
            self.assertEqual(g.state,'play')
            self.assertEqual(roll.call_count,1)
            g.open_core_wheel()
            g.wheel_time=2.5
            g.draw()
            self.assertEqual(g.state,'play')
            self.assertEqual(g.totalcores,1)
            self.assertEqual(g.inventory,[0,4])

    def test_stage_skip_and_inventory_during_run(self):
        g=self.g
        g.elapsed=TIMES[0]
        g.update(.01)
        self.assertEqual(g.state,SKILL_RECEIVED)
        self.assertIn(g.stage_reward,g.inventory)
        g.draw()
        g.key(pg.K_TAB)
        self.assertEqual(g.state,'choice')
        g.start_map()
        t=g.elapsed
        g.key(pg.K_i)
        g.action(('practice',g.inventory[1]))
        g.update(.05)
        g.key(pg.K_TAB)
        self.assertEqual(g.overlay,'inventory')
        g.key(pg.K_ESCAPE)
        self.assertEqual((g.state,g.overlay,g.elapsed),('play',None,t))

    def test_three_in_frame(self):
        g=self.g
        g.reward(1,'core')
        g.key(pg.K_RETURN)
        for attempt in range(3):
            for _ in range(6):self.samples.send('relaxed')
            for _ in range(14):self.samples.send('index')
            for _ in range(3):self.samples.send()
            for _ in range(10):self.samples.send('index')
            self.assertEqual(g.verification.streak,attempt+1)

    def test_restart_sequence_without_neutral(self):
        g=self.g
        g.reward(14,'core')
        g.key(pg.K_RETURN)
        for attempt in range(3):
            for pose in STEPS[14]:
                for _ in range(6):self.samples.send(pose)
            self.assertEqual(g.verification.streak,attempt+1)

    def test_lab_requires_release(self):
        g=self.g
        g.enter_lab()
        with patch.object(g,'cast',wraps=g.cast) as cast:
            self.samples.use(0)
            for _ in range(16):self.samples.send('fist')
            self.assertEqual(cast.call_count,1)
            self.samples.neutral()
            self.assertFalse(g.release_required)
            self.samples.use(0)
            self.assertEqual(cast.call_count,2)
        self.assertTrue(g.release_required)
        self.assertEqual(g.energy,100)

    def test_missing_hand_and_retry(self):
        g=self.g
        g.reward(11,'core')
        g.key(pg.K_RETURN)
        self.samples.use(11)
        self.assertEqual(g.verification.streak,1)
        self.samples.neutral()
        for _ in range(5):self.samples.send('ok')
        self.samples.neutral()
        self.assertEqual(g.verification.streak,1)
        self.assertEqual(g.verification.errors,0)
        g.draw()
        self.assertNotIn(('check','continue'),[a for _,a in g.buttons])
        g.action(('check','camera'))
        self.assertEqual(g.overlay,'settings')
        g.action(('confirm',))
        self.assertEqual(g.verification.streak,1)
        self.samples.use(11)
        self.samples.use(11)
        g.draw()
        self.assertIn(('check','continue'),[a for _,a in g.buttons])
        g.key(pg.K_RETURN)
        self.assertEqual(g.inventory,[0,11])

    def test_inventory_csv_and_later_reward(self):
        g=self.g
        g.reset()
        g.action(('inventory',))
        g.draw()
        self.assertIn(('practice',0),[a for _,a in g.buttons])
        g.action(('practice',3))
        self.samples.use(3)
        with TemporaryDirectory() as folder,patch('game.verification.ROOT',Path(folder)):
            g.action(('check','export'))
            file,=(Path(folder)/'reports').glob('verification-*.csv')
            self.assertEqual(len(file.read_text(encoding='utf-8-sig').splitlines()),2)
        self.samples.use(3)
        self.samples.use(3)
        g.action(('check','continue'))
        self.assertNotIn(3,g.inventory)
        g.action(('back',))
        g.start_map()
        g.reward(3,'core')
        g.key(pg.K_TAB)
        self.assertEqual(g.inventory,[0,3])
        self.assertEqual(g.state,'play')

    def test_training_health_and_limits(self):
        g=self.g
        for tutorial in (True,False):
            g.enter_lab(tutorial)
            for enemy in g.enemies:
                self.assertAlmostEqual(enemy['hp'],ROBOT_STATS[enemy['model']][0]*.2)
                enemy['hp']=0
            g.update(.02)
            self.assertTrue(all(e['hp']==e['maximum'] for e in g.enemies))
            for _ in range(40):self.assertTrue(g.cast(0))
            self.assertEqual((g.energy,g.cd[0]),(100,0))
            g.leave_lab()
            g.start_map()
            self.assertTrue(g.cast(0))
            self.assertLess(g.energy,100)
            self.assertGreater(g.cd[0],0)

