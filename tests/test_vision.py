"""Deterministic geometry and state tests. No claims about physical-camera accuracy."""
import math
import unittest
from game.gestures import GestureReader, HandShape, Identity, STEPS, MOTION
from game.skills import SKILLS


def path(action):
    dx,dy={'↔':(1,0),'↑':(0,-1),'↓':(0,1)}[action]
    return [(i*.2*dx,i*.2*dy) for i in range(8)]


def perform(reader,i,dt=.04,scale=.15,start=0):
    result=[]
    now=start
    for step in STEPS[i]:
        if step in MOTION:
            points=path(step)
        else:
            pose=step
            points=[(0,0)]*math.ceil(.25/dt)
        for x,y in points:
            skill=reader.feed(pose,(.5+x*scale,.5+y*scale),now,scale)
            now+=dt
            if skill is not None:
                result.append(skill)
                reader.confirm()
    return result


class NaturalTests(unittest.TestCase):
    def test_filtered_landmarks(self):
        from game.gestures import DEFAULTS
        for dt in (.033,.05,.08):
            for i,steps in STEPS.items():
                r=GestureReader(dict(DEFAULTS,angle=135))
                now=0
                old=None
                hits=[]
                for step in steps:
                    if step in MOTION:points=path(step)
                    else:
                        joints=landmarks(step)
                        points=[(0,0)]*math.ceil(.25/dt)
                    for x,y in points:
                        old=HandShape(joints,r.cfg,old,dt)
                        result=r.feed(old.pose,(.5+x*.15,.5+y*.15),now,.15)
                        if result is not None:
                            hits.append(result)
                            r.confirm()
                        now+=dt
                self.assertEqual(set(hits),{i},(i,dt))

    def test_bent_tilted_close_thumb(self):
        p=landmarks('open')
        p[3:5]=[(-.39,.64,.04),(-.32,.75,.08)]
        for b in (5,9,13,17):
            x=p[b][0]
            p[b+2]=(x,1.59,.16)
            p[b+3]=(x,1.64,.4)
        for scale in (.03,.3):
            points=[(scale*(.8*y-.6*z),-scale*x,scale*(.6*y+.8*z)) for x,y,z in p]
            shape=HandShape(points)
            self.assertEqual(shape.pose,'open')
            self.assertIn('mở',shape.fingers)
        # Adducted thumb / former four-finger pose also resolves cleanly to natural open palm.
        self.assertEqual(HandShape(landmarks('four'),previous=shape).pose,'open')
        self.assertEqual(HandShape(landmarks('relaxed')).pose,'relaxed')
        self.assertIn('gập nhẹ',HandShape(landmarks('relaxed')).fingers)

    def test_ok_not_confused_with_open(self):
        from game.gestures import DEFAULTS
        cfg=dict(DEFAULTS,angle=135,bend=14)
        open_shape=HandShape(landmarks('open'),cfg)
        for overrides in (
            {4:(-.28,1.45,.40),6:(-.3,1.38,.08),7:(-.3,1.56,.25),8:(-.3,1.50,.45)},
            {4:(-.28,1.50,.32),6:(-.3,1.38,.08),7:(-.3,1.60,.18),8:(-.3,1.58,.36)},
            {4:(-.25,1.22,.18),6:(-.3,1.38,.08),7:(-.3,1.48,.28),8:(-.3,1.38,.48)},
            {19:(.6,1.42,.30),20:(.6,1.28,.45)},
        ):
            p=landmarks('ok')
            p[2:4]=[(-.24,.55,.08),(-.26,.95,.25)]
            for k,v in overrides.items():p[k]=v
            self.assertEqual(HandShape(p,cfg).pose,'ok')
            self.assertEqual(HandShape(p,cfg,previous=open_shape).pose,'ok')
        loose=landmarks('ok')
        loose[4]=(-.25,1.08,.18)
        self.assertNotEqual(HandShape(loose,cfg).pose,'open')

    def test_single_frame_glitch_preserves_motion(self):
        r=GestureReader()
        t=0.
        for _ in range(5):
            r.feed('open',(.3,.5),t,.15)
            t+=.04
        for j in range(1,6):
            r.feed('open',(.3+j*.04,.5),t,.15)
            t+=.04
        # 1 noisy frame should not wipe the active swipe trajectory.
        self.assertIsNone(r.feed('relaxed',(.5,.5),t,.15))
        t+=.04
        hit=None
        for j in range(6,10):
            res=r.feed('open',(.3+j*.04,.5),t,.15)
            if res is not None:hit=res
            t+=.04
        self.assertEqual(hit,5)

    def test_retired_pose_does_not_cast(self):
        r=GestureReader()
        self.assertEqual(HandShape(landmarks('claw')).pose,'relaxed')
        for j,pose in enumerate(['claw']*10+['open']*10):
            self.assertIsNone(r.feed(pose,(.5,.5),j*.05))

    def test_static_pairs_timing_and_rearm(self):
        from game.gestures import DEFAULTS, budget
        for i,first,last,noise in [(7,'pinch','open','three'),(11,'ok','v','three')]:
            self.assertEqual(STEPS[i],(first,last))
            self.assertEqual(budget(i,DEFAULTS),5)
            for step in (.12,.15,.20):
                r=GestureReader(dict(DEFAULTS,step=step))
                hits=[]
                # Keep the hand in frame through a slow transition and two repeats.
                poses=[first]*5+[noise]*4+['relaxed']*48+[last]*9
                poses+=[first]*5+[last]*9+['relaxed']*5+[first]*5+[last]*9
                for j,pose in enumerate(poses):
                    hit=r.feed(pose,(.5,.5+.002*(j%3)),j*.05)
                    if j==3:self.assertAlmostEqual(r.expires[i],3.15)
                    if hit is not None:
                        hits.append((j,hit))
                        r.confirm()
                self.assertEqual(hits,[(60,i),(74,i),(93,i)])

    def test_pair_deadline_and_shared_prefix(self):
        for first,last in [('pinch','open'),('ok','v')]:
            r=GestureReader()
            for j in range(70):
                pose=first if j<5 else 'relaxed' if j<61 else last
                self.assertIsNone(r.feed(pose,(.5,.5),j*.05))
                if j==56:self.assertEqual(r.candidates(),[7 if first=='pinch' else 11])

    def test_slow_transition_prefix_and_timeout(self):
        r=GestureReader()
        results=[]
        for j in range(127):
            pose=('ok' if j<8 else 'three' if j<14 else None if j<18 else
                  'relaxed' if j<40 else 'fist' if j<80 else 'open' if j<122 else 'fist')
            hit=r.feed(pose,(.4,.4),j*.05)
            if hit is not None:
                results.append(hit)
                r.confirm()
        self.assertEqual(results,[14])
        r=GestureReader()
        for j in range(66):r.feed('ok',(.4,.4),j*.05)
        self.assertFalse(r.chain)

    def test_hold_disabled_and_rearm(self):
        from game.gestures import DEFAULTS
        r=GestureReader(dict(DEFAULTS,auto=0))
        hits=[]
        for j,pose in enumerate(['fist']*18+[None]*3+['fist']*6+['relaxed']*5+['fist']*8+['index']*7):
            hit=r.feed(pose,(.4,.4),j*.05)
            if hit is not None:
                hits.append(hit)
                r.confirm()
        self.assertEqual(hits,[0,0,1])

    def test_slow_swipe_and_restart(self):
        r=GestureReader()
        hits=[]
        for j in range(243):
            x=min(j,100)+max(0,j-140)
            hit=r.feed('open',(.25+.0016*x,.4),j/60,.15)
            if hit is not None:
                hits.append(hit)
                r.confirm()
        self.assertEqual(hits,[5,5])


class VisionTests(unittest.TestCase):
    def test_sequences_at_multiple_scales_and_rates(self):
        for i,skill in SKILLS.items():
            for dt in (.033,.08):
                for size in (.08,.25):
                    with self.subTest(skill=skill[0],dt=dt,size=size):
                        results=perform(GestureReader(),i,dt,size)
                        self.assertEqual(set(results),{i})
                        if i:self.assertEqual(len(results),1)

    def test_identity(self):
        track=Identity()
        rows=[('Left',.99,(.2,.2)),('Right',.99,(.8,.2))]
        self.assertEqual(track.resolve(rows,0),{0:'Left',1:'Right'})
        self.assertEqual(track.resolve(rows[::-1],.04),{1:'Left',0:'Right'})
        self.assertEqual(track.resolve([('Left',.55,(.78,.2))],.08),{0:'Right'})
        self.assertFalse(track.resolve([('Left',.9,(.5,.5)),('Right',.9,(.53,.51))],.12))
        self.assertFalse(track.resolve([('Right',.55,(.7,.2))],1))

    def test_missing_and_jitter(self):
        r=GestureReader()
        for i in range(8):self.assertIsNone(r.feed('ok',(.3,.3),i*.03))
        for i in range(10):self.assertIsNone(r.feed(None,(0,0),.24+i*.03))
        self.assertFalse(r.chain)
        for i in range(60):self.assertIsNone(r.feed('open',(.5+.003*(-1)**i,.5),1+i*.03))
        self.assertIsNone(r.feed('open',(.9,.5),2.77))

    def test_geometry(self):
        p=[(0,0,0),(-.2,.3,0),(-.4,.5,0),(-.7,.6,0),(-1,.7,0)]
        for x in (-.3,0,.3,.6):
            p.extend((x,y,0) for y in (1,1.4,1.65,1.9))
        for scale in (.04,.2,1.):
            shape=HandShape([(2+y*scale,4-x*scale,0) for x,y,z in p])
            self.assertEqual(shape.pose,'open')
        self.assertIsNone(HandShape([(0,0,0)]*21).pose)


def landmarks(pose):
    """Stylized 3D joints for geometry regressions, never samples from a participant."""
    extended={'open':4,'four':4,'three':3,'v':2,'index':1,'l':1}.get(pose,0)
    p=[(0,0,0),(-.2,.3,0),(-.4,.5,0),(-.7,.6,0),(-1,.7,0)]
    if pose not in ('open','l','claw'):
        p[3:5]=[(-.3,.66,.05),(-.15,.77,.08)]
    for j,x in enumerate((-.3,0,.3,.6)):
        if j<extended or (pose=='ok' and j>0):
            p.extend((x,y,0) for y in (1,1.4,1.65,1.9))
        elif pose=='relaxed':
            p.extend([(x,1,0),(x,1.4,0),(x,1.54,.23),(x,1.45,.45)])
        elif pose=='claw':
            p.extend([(x,1,0),(x,1.4,0),(x,1.45,.25),(x,1.34,.46)])
        else:
            p.extend([(x,1,0),(x,1.32,.04),(x,1.18,.24),(x,.97,.16)])
    if pose in ('ok','pinch'):
        p[4]=(-.28,1.34,.36)
        p[5:9]=[(-.3,1,0),(-.3,1.4,0),(-.3,1.45,.25),(-.3,1.34,.46)]
    return p


class ShapePipelineTests(unittest.TestCase):
    def test_each_shape_and_all_skills(self):
        from game.gestures import POSE_LABELS
        for pose in POSE_LABELS:
            for scale in (.04,.20):
                points=[(scale*y,-scale*x,scale*z) for x,y,z in landmarks(pose)]
                self.assertEqual(HandShape(points).pose,pose)
        for i,steps in STEPS.items():
            r=GestureReader()
            t=0
            hits=[]
            for step in steps:
                if step in MOTION:points=path(step)
                else:
                    joints=landmarks(step)
                    points=[(0,0)]*5
                for x,y in points:
                    raw=HandShape(joints).pose
                    result=r.feed(raw,(.5+x*.15,.5+y*.15),t,.15)
                    if result is not None:
                        hits.append(result)
                        r.confirm()
                    t+=.05
            self.assertEqual(set(hits),{i})

    def test_gap_and_release(self):
        r=GestureReader()
        self.assertEqual(perform(r,1),[1])
        for k in range(16):self.assertIsNone(r.feed('index',(0,0),.3+.05*k))
        for k in range(8):self.assertIsNone(r.feed(None,(0,0),1.1+.05*k))
        self.assertEqual(perform(r,1,start=1.6),[1])
        for i in (3,4,5,9,12):
            r=GestureReader()
            t=0
            for step in STEPS[i]:
                if step in MOTION:continue
                for _ in range(6):
                    self.assertIsNone(r.feed(step,(.5,.5),t))
                    t+=.05
            self.assertIsNone(r.feed(step,(.8,.8),t))

