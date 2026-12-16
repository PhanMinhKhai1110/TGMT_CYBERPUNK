import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import math
import random
import unittest
from unittest.mock import patch

from main import Game, V, pg
from game.skills import GestureReader, SKILLS
from tests.test_verification import complete
from game.world import END_RADII, PROBS, TIMES, radius, roll_core_skill


class CoreTests(unittest.TestCase):
    def test_rarity_weights_and_exhausted_pool(self):
        for stage, expected in enumerate(PROBS):
            rng = random.Random(stage)
            counts = [0] * 3
            for _ in range(4000):
                counts[roll_core_skill(stage, [[0], [1], [2]], rng)] += 1
            for count, chance in zip(counts, expected):
                self.assertAlmostEqual(count / 40, chance, delta=3)
        self.assertEqual(roll_core_skill(0, [[], [], [14]]), 14)
        self.assertIsNone(roll_core_skill(0, [[], [], []]))

    def test_zone_shrinks_until_end(self):
        for stage, duration in enumerate(TIMES):
            self.assertGreater(radius(stage, duration - 1), END_RADII[stage])
            self.assertEqual(radius(stage, duration), END_RADII[stage])


class GestureTests(unittest.TestCase):
    @staticmethod
    def feed(reader, pose, start, points):
        return [skill for index, point in enumerate(points)
                if (skill := reader.feed(pose, point, start + index * .06)) is not None]

    def test_repeat_and_confirmation(self):
        reader = GestureReader()
        point = [(.5, .5)]
        self.assertEqual(self.feed(reader, 'fist', 0, point * 8), [0]*5)
        reader.confirm()
        self.assertEqual(self.feed(reader, 'fist', .5, point), [0])

    def test_legendary_cancels_invalid_chain(self):
        reader = GestureReader()
        point = [(.5, .5)] * 10
        for index, pose in enumerate(('ok', 'fist', 'v')):
            self.assertFalse(self.feed(reader, pose, index * .6, point))

    def test_all_fourteen_gestures(self):
        anchor = [(.5, .5)] * 4
        still = [(.5, .5)] * 15
        down = [(.5, .5+i*.03) for i in range(1,8)]
        side = [(.5+i*.03, .5) for i in range(1,8)]
        up = [(.5, .5-i*.03) for i in range(1,8)]
        cases = [
            [('fist', still)], [('index', still)], [('v', still)], [('three', side)],
            [('pinch', down)], [('open', side)], [('l', []), ('pinch', [])],
            [('pinch', []), ('open', [])], [('open', up)],
            [('open', down)], [('ok', []), ('v', [])],
            [('ok', []), ('index', down)], [('ok', []), ('l', []), ('pinch', []), ('open', [])],
            [('ok', []), ('fist', []), ('open', []), ('fist', [])],
        ]
        for skill, steps in zip(SKILLS,cases,strict=True):
            with self.subTest(skill=SKILLS[skill][0]):
                reader = GestureReader()
                detected = []
                for i,(pose,path) in enumerate(steps):
                    detected += self.feed(reader, pose, i * .24, anchor + path)
                self.assertTrue(detected)
                self.assertEqual(set(detected), {skill})


class JourneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = Game(False)

    @classmethod
    def tearDownClass(cls):
        pg.quit()

    def setUp(self):
        self.game.reset()

    def press(self, key):
        events = [[pg.event.Event(pg.KEYDOWN,key=key)], [pg.event.Event(pg.QUIT)]]
        with patch('pygame.event.get', side_effect=events), patch('pygame.quit'):
            self.game.run()

    def test_retired_skill_and_epic_pool(self):
        from game.skills import ENERGY_COST, CORE_IDS
        from game.gestures import STEPS
        g=self.game
        g.start_map()
        expected=set(range(15))-{8}
        for mapping in (SKILLS,ENERGY_COST,STEPS):
            self.assertEqual(set(mapping),expected)
        self.assertEqual([SKILLS[i][0] for i in range(9,15)],
                         ['Reflect Shield','Time Freeze','Thunder Storm',
                          'Orbital Strike','AI Corruption','Neural Overload'])
        g.unlock_skill(8)
        g.reward(8,'core')
        self.assertNotIn(8,g.inventory)
        self.assertFalse(g.cast(8))
        self.assertEqual((g.state,g.totalcores,g.energy),('play',0,100))
        with patch('main.roll_core_skill',return_value=None) as roll:
            g.open_core_wheel()
            pools=roll.call_args.args[1]
        self.assertEqual(pools,[[3,4,5,6],[7,9,10],[11,12,13,14]])
        self.assertEqual(tuple(sum(pools,[])),CORE_IDS)
        rng=random.Random(8)
        results=[roll_core_skill(0,[[],pools[1],[]],rng) for _ in range(6000)]
        for i in (7,9,10):
            self.assertAlmostEqual(results.count(i)/6000,1/3,delta=.025)

    def test_nexus_with_common_loadout(self):
        # Drive ordinary movement and casts through all phases with live reinforcements.
        from collections import defaultdict
        g=self.game
        state=random.getstate()
        self.addCleanup(random.setstate,state)
        random.seed(42)
        g.reset()
        g.stage=1
        g.completed=2
        g.inventory=[0,1,2]
        g.slots=g.inventory.copy()
        g.start_map(True)
        self.assertEqual(g.boss_hp,900)
        self.assertFalse(g.admin_armor or g.admin_energy)
        keys=defaultdict(bool)
        with patch('pygame.key.get_pressed',return_value=keys):
            for frame in range(60*80):
                angle=frame*3.3/210
                x,y=210*math.sin(angle),210*math.cos(angle)-180
                keys[pg.K_w],keys[pg.K_s]=g.p.y>y+2,g.p.y<y-2
                keys[pg.K_d],keys[pg.K_a]=g.p.x<x-2,g.p.x>x+2
                if not g.cd[1] and g.energy>=2:g.cast(1)
                if not g.cd[0] and g.energy>=63:g.cast(0)
                g.update(1/60)
                if g.state!='boss':break
        self.assertEqual(g.state,'win')
        self.assertEqual(g.boss_hp,0)

    def test_core_countdown_and_expiration(self):
        from game.interface import CYAN, GOLD, RED
        g=self.game
        for stage,life in enumerate((17,16,15,14,12)):
            g.reset()
            g.stage=stage
            g.start_map()
            g.spawn=100
            g.elapsed=g.core_at-.05
            g.update(.1)
            self.assertAlmostEqual(g.core[1],life-.05)
            self.assertLessEqual(g.p.distance_to(g.core[0]),420.001)
            self.assertTrue(g.clear_position(g.core[0],28))
            g.core[0]=V(150,0)
            for left,color in ((5.01,CYAN),(5,GOLD),(3.01,GOLD),(3,RED)):
                g.update(g.core[1]-left)
                self.assertEqual(g.core_color(),color)
                with patch('pygame.draw.arc',wraps=pg.draw.arc) as arc:
                    g.draw()
                    self.assertTrue(any(c.args[1]==color and c.args[2].width==56
                                        and abs(c.args[4]-c.args[3]-math.tau*left/life)<1e-6
                                        for c in arc.call_args_list))
            g.paused=True
            g.update(1)
            self.assertAlmostEqual(g.core[1],3)
            g.paused=False
            g.p=g.core[0].copy()
            g.update(3)
            self.assertIsNone(g.core)
            g.update(.1)
            self.assertIsNone(g.core)
            self.assertTrue(g.core_done)
            self.assertEqual((g.state,g.totalcores,g.inventory),('play',0,[0]))

    def test_core_capped_at_stage_end(self):
        g=self.game
        g.start_map()
        g.spawn=100
        g.core_at=TIMES[0]-2
        g.elapsed=g.core_at
        g.update(.25)
        self.assertEqual(g.core_duration,2)
        self.assertEqual(g.core[1],1.75)
        g.update(1.75)
        self.assertIsNone(g.core)

    def test_core_pauses_game_and_awards_once(self):
        g = self.game
        g.start_map()
        g.core = [g.p.copy(), 10]
        g.core_done = True
        g.update(.01)
        self.assertEqual(g.state, 'wheel')
        self.assertIsNone(g.core)
        elapsed, size = g.elapsed, g.r()
        result = g.wheel_result
        self.assertGreaterEqual(result, 3)
        self.press(pg.K_RETURN)
        self.assertEqual(g.inventory, [0])
        self.assertEqual((g.elapsed,g.r()), (elapsed,size))
        g.wheel_time = 2.4
        g.draw()
        g.confirm_core_wheel()
        g.confirm_core_wheel()
        complete(g)
        self.assertEqual(g.inventory, [0,result])
        self.assertEqual(g.totalcores, 1)

    def test_two_maps_unlock_boss_without_cores(self):
        g = self.game
        for _ in range(5):
            self.press(pg.K_RETURN)
        self.assertEqual(g.state, 'play')
        self.assertFalse(g.cast(1))
        for stage in range(2):
            g.elapsed = TIMES[stage]
            g.update(.01)
            complete(g)
            self.assertEqual(g.state, 'choice')
            if not stage:
                self.press(pg.K_b)
                self.assertEqual(g.state,'choice')
                self.press(pg.K_n)
                self.press(pg.K_s)
        self.assertEqual(set(g.inventory), {0,1,2})
        self.press(pg.K_b)
        for _ in range(3):
            self.press(pg.K_SPACE)
            self.press(pg.K_DOWN)
        self.press(pg.K_RETURN)
        self.assertEqual(g.state,'story')
        self.press(pg.K_s)
        self.assertEqual(g.state,'boss')
        g.boss_hp = 0
        g.update(.01)
        self.assertEqual(g.state,'win')
        self.press(pg.K_r)
        self.assertEqual((g.state,g.inventory),('menu',[0]))

    def test_two_cores_and_revives_before_nexus(self):
        g=self.game
        g.start_map()
        for stage in range(2):
            g.elapsed=g.core_at
            g.update(.01)
            self.assertTrue(g.clear_position(g.core[0],28))
            g.p=g.core[0].copy()
            g.update(.01)
            g.wheel_time=2.5
            g.confirm_core_wheel()
            complete(g)
            g.items.append([g.p.copy(),'REVIVE'])
            g.update(.01)
            g.elapsed=TIMES[stage]
            g.update(.01)
            complete(g)
            if not stage:
                self.press(pg.K_n)
                self.press(pg.K_s)
        self.press(pg.K_b)
        for _ in range(3):
            self.press(pg.K_SPACE)
            self.press(pg.K_DOWN)
        self.press(pg.K_RETURN)
        self.press(pg.K_s)
        self.assertEqual((g.state,g.totalcores,len(g.inventory),g.revives),('boss',2,5,2))

    def test_wall_blocks_player_and_leaves_core_space(self):
        g = self.game
        g.start_map()
        wall = g.buildings[0]
        start = V(wall.left-20,wall.centery)
        destination = g.move_actor(start,V(60,0),14)
        self.assertLessEqual(destination.x,wall.left-14)
        self.assertTrue(g.clear_position((0,0),28))


if __name__ == '__main__':
    unittest.main()
