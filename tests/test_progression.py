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

    def test_all_fifteen_gestures(self):
        anchor = [(.5, .5)] * 4
        still = [(.5, .5)] * 15
        down = [(.5, .5+i*.03) for i in range(1,8)]
        side = [(.5+i*.03, .5) for i in range(1,8)]
        up = [(.5, .5-i*.03) for i in range(1,8)]
        circle = [(.5+.09*math.sin(i*math.tau/12), .41+.09*math.cos(i*math.tau/12))
                  for i in range(13)]
        zigzag = [(.5+x, .5+i*.025) for i,x in enumerate((0,.06,.12,.05,-.02,.05,.12,.17))]
        cases = [
            [('fist', still)], [('index', still)], [('v', still)], [('three', side)],
            [('pinch', down)], [('open', side)], [('l', []), ('pinch', [])],
            [('pinch', circle)], [('claw', []), ('open', [])], [('open', up)],
            [('open', down)], [('ok', []), ('three', zigzag)],
            [('ok', []), ('index', down)], [('ok', []), ('l', []), ('pinch', []), ('open', [])],
            [('ok', []), ('fist', []), ('open', []), ('fist', [])],
        ]
        for skill, steps in enumerate(cases):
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
