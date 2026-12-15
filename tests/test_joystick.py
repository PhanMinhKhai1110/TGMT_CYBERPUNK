"""Left joystick regression tests. No camera hardware or player settings required."""
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from main import Game, V, pg
from game.gestures import DEFAULTS
from game.joystick import Calibration, movement, palm_center, draw_stick


class GeometryTests(TestCase):
    def test_eight_directions(self):
        c=V(.28,.56)
        for aspect in (4/3,16/9,1.,.75):
            for j in range(8):
                direction=V(1,0).rotate(j*45)
                for length,speed in ((0,0),(.049,0),(.05,0),(.051,.01),(.1,.5),(.15,1),(.19,1)):
                    p=c+V(direction.x/max(1,aspect),direction.y/max(1,1/aspect))*length
                    actual=movement(p,aspect,DEFAULTS,V(),.033)
                    self.assertLess(actual.distance_to(direction*speed),1e-6)

    def test_no_drift_and_reversal(self):
        for dt in (.016,.033,.1):
            self.assertEqual(movement(None,1,DEFAULTS,V(1,0),dt),V())
            self.assertEqual(movement((.28,.56),1,DEFAULTS,V(1,0),dt),V())
            self.assertEqual(movement((.12,.56),1,DEFAULTS,V(1,0),dt),V(-1,0))
        a=b=V(.1,0)
        for _ in range(6):a=movement((.38,.56),1,DEFAULTS,a,1/60)
        for _ in range(3):b=movement((.38,.56),1,DEFAULTS,b,1/30)
        self.assertLess(a.distance_to(b),1e-6)

    def test_palm_and_guides(self):
        points=[SimpleNamespace(x=.28,y=.56) for _ in range(21)]
        for j in (4,8,12,16,20):points[j].x=.95
        palm=palm_center(points)
        self.assertAlmostEqual(palm[0],.28)
        self.assertAlmostEqual(palm[1],.56)
        s=pg.Surface((640,480))
        draw_stick(s,DEFAULTS,(.38,.56))
        x,y=round(.28*640),round(.56*480)
        self.assertEqual(s.get_at((x,y-24))[:3],(255,209,66))
        self.assertEqual(s.get_at((x,y-72))[:3],(0,229,255))
        self.assertEqual(s.get_at((round(.38*640),y))[:3],(54,255,144))

    def test_safe_calibration(self):
        cal=Calibration()
        for j in range(40):cal.feed((.03,.96),j*.05,4/3,.15)
        self.assertIsNone(cal.proposal)
        for j in range(40):cal.feed((.2+j%2*.16,.47),2+j*.05,4/3,.15)
        self.assertIsNone(cal.proposal)
        for j in range(30):cal.feed((.32,.51),4+j*.05,4/3,.15)
        self.assertEqual(cal.proposal,(.32,.51))


class StickIntegrationTests(TestCase):
    def test_profiles_restart_and_setup(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'gestures.json'
            path.write_text(json.dumps(dict(cx=.143,cy=.737,angle=135)))
            with patch('game.controls.CONTROL_FILE',path),patch('game.interface.CONFIG',Path(folder)/'settings.json'):
                g=Game(False,1)
                self.addCleanup(pg.quit)
                self.assertEqual(g.controls['cx'],.28)
                self.assertEqual(g.controls['angle'],135)
                signature=g.signature(14)
                g.overlay='setup'
                g.tab=2
                g.draw()
                self.assertIn(('stick','start'),[a for _,a in g.buttons])
                g.action(('stick','start'))
                g.draw()
                for j in range(30):g.stick_cal.feed((.31,.53),j*.05,4/3,.15)
                self.assertEqual(g.controls['cx'],.28)
                g.action(('stick','save'))
                g.action(('stick','left_smooth',1))
                self.assertEqual(signature,g.signature(14))
                g.action(('stick','guides'))
                g.select_stick(2)
                self.assertEqual(g.controls['cx'],.28)
                g.stick_action('cy',1)
                g.control_init()
                self.assertEqual(g.controls['cx'],.31)
                self.assertEqual(g.controls['cy'],.53)
                self.assertFalse(g.guides)
                g.select_stick(2)
                self.assertEqual(g.controls['cy'],.57)
                self.assertTrue(g.guides)
                g.stick_action('reset')
                self.assertEqual(g.controls['cy'],.56)

    def test_stale_and_window_size(self):
        g=Game(False)
        self.addCleanup(pg.quit)
        g.start_map()
        g.move_after=time.monotonic()-2
        g.hands.running=True
        g.hands.move=V(-1,0)
        for size in [(960,540),(1280,720),(1920,1080)]:
            pg.display.set_mode(size)
            before=g.p.copy()
            g.hands.last=time.monotonic()
            g.update(.05)
            self.assertEqual(g.p-before,V(-11,0))
            before=g.p.copy()
            g.hands.last-=1
            g.update(.05)
            self.assertEqual(g.p,before)
        g.hands.running=False


class MirrorTests(TestCase):
    def test_mirrored_capture_and_lost_left_hand(self):
        import cv2
        import numpy as np
        import mediapipe as mp
        from main import Hands
        from tests.test_vision import landmarks
        image=np.zeros((360,640,3),dtype=np.uint8)
        image[0,550]=255
        h=Hands(False)
        observed=[]

        class Camera:
            def set(self,*args):pass
            def isOpened(self):return True
            def release(self):pass
            def read(self):
                if h.frame:
                    observed.append((h.move.copy(),h.sample[0],h.left_point))
                    if len(observed)==2:h.running=False
                return True,image

        class Detector:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def process(self,frame):
                x=int(np.argmax(frame[0,:,0]))/640
                left=SimpleNamespace(landmark=[SimpleNamespace(x=x,y=.56,z=0)]*21)
                right=SimpleNamespace(landmark=[SimpleNamespace(x=.8,y=.5,z=0)]*21)
                world=SimpleNamespace(landmark=[SimpleNamespace(x=a,y=b,z=c) for a,b,c in landmarks('index')])
                labels=['Right'] if observed else ['Right','Left']
                return SimpleNamespace(multi_hand_landmarks=[right,left][:len(labels)],
                    multi_handedness=[SimpleNamespace(classification=[SimpleNamespace(label=l,score=.99)]) for l in labels],
                    multi_hand_world_landmarks=[world])

        with patch.object(cv2,'VideoCapture',return_value=Camera()), \
             patch.object(mp.solutions.hands,'Hands',return_value=Detector()), \
             patch.object(mp.solutions.drawing_utils,'draw_landmarks'):
            h.running=True
            h.run()
        self.assertEqual(observed[0][0],V(-1,0))
        self.assertAlmostEqual(observed[0][2][0],89/640)
        self.assertEqual(observed[1],(V(),'index',None))
        self.assertEqual(observed[0][1],'index')

