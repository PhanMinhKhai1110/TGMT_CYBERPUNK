import math, random, unittest
from game.world import *
class WorldTests(unittest.TestCase):
    def test_camera_tracks_far_positions(self):
        for x,y in [(0,0),(5000,-8000),(-20000,9000)]:
            cx,cy=camera_origin((x,y));self.assertEqual((x-cx,y-cy),(480,275))
    def test_shrink(self):
        for s,t in enumerate(TIMES):
            self.assertEqual(radius(s,0),START_RADII[s]);self.assertEqual(radius(s,t),END_RADII[s]);self.assertGreater(radius(s,t*.3),radius(s,t*.7));self.assertEqual(radius(s,t+1),END_RADII[s]);self.assertFalse(outside(s,t,(0,0)));self.assertTrue(outside(s,t,(END_RADII[s]+1,0)))
    def test_core(self):
        rng=random.Random(5)
        for s,t in enumerate(TIMES):
            for _ in range(100):
                at=core_spawn_time(s,rng);self.assertLessEqual(at+CORE_LIFE[s],t);p=(rng.uniform(-5000,5000),rng.uniform(-5000,5000));q=core_position(s,at,p,rng);self.assertLess(math.hypot(*q),radius(s,at))
    def test_spawn_escalation(self):
        for s,t in enumerate(TIMES):
            self.assertGreater(spawn_interval(s,0),spawn_interval(s,t*.5))
            self.assertGreater(spawn_interval(s,t*.5),spawn_interval(s,t))
            self.assertEqual(spawn_interval(s,t),spawn_interval(s,t+10))
            self.assertLess(enemy_cap(s,0),enemy_cap(s,t*.5))
            self.assertLess(enemy_cap(s,t*.5),enemy_cap(s,t))
            self.assertEqual(enemy_cap(s,t),enemy_cap(s,t+10))
if __name__=='__main__':unittest.main()
