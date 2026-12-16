"""Headless regression checks for the game interface."""
import os
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')

from game import interface
from tests.test_verification import complete
from main import Game, SKILLS, V, pg, TIMES, RANGED


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.config = patch.object(interface, 'CONFIG', Path(cls.temp.name)/'settings.json')
        cls.config.start()
        cls.game = Game(False)

    @classmethod
    def tearDownClass(cls):
        pg.quit()
        cls.config.stop()
        cls.temp.cleanup()

    def setUp(self):
        self.game.reset()

    def click(self, action):
        g = self.game
        g.draw()
        rect = next(r for r,a in g.buttons if a == action)
        x,y = rect.center
        view = g.viewport()
        pos = g.logical_mouse((view.x + view.w*x/960,view.y + view.h*y/680))
        match = next(a for r,a in g.buttons if r.collidepoint(pos))
        self.assertEqual(match,action)
        g.action(match)

    def test_rarity_and_camera_widget(self):
        g=self.game
        self.click(('home',2))
        for tier in (0,1,2,3,None):
            self.click(('rarity',tier))
            ids=g.collection()
            self.assertEqual(ids,[i for i,s in SKILLS.items() if tier in (None,s[1])])
            g.key(pg.K_LEFT)
            self.assertEqual(g.inspect,len(ids)-1)
            g.draw()
        self.click(('back',))
        g.start_map()
        with patch.object(g.hands,'frame',bytes(480*360*3)), patch.object(g,'preview',True):
            old=g.cfg['small_camera']
            self.click(('toggle','small_camera'))
            self.assertNotEqual(g.cfg['small_camera'],old)
            self.click(('toggle','small_camera'))

    def test_preview_does_not_move_world(self):
        g=self.game
        g.start_map()
        g.state='choice'
        camera=g.cam.copy()
        for stage in range(len(TIMES)):
            g.stage=stage
            g.inventory=[0,1,14]
            g.before_skills=1
            g.draw()
            self.assertEqual(g.cam,camera)
            self.assertEqual(g.inventory,[0,1,14])
            self.assertEqual(g.stage,stage)
            actions=[action for _,action in g.buttons]
            self.assertEqual(('key',pg.K_b) in actions,stage>=1)
            self.assertEqual(('key',pg.K_n) in actions,stage<len(TIMES)-1)

    def test_lab_selection_skips_retired_id(self):
        g=self.game
        g.enter_lab()
        self.assertEqual(g.inventory,list(SKILLS))
        g.lab_action('select',7)
        g.key(pg.K_RIGHTBRACKET)
        self.assertEqual((g.practice_id,g.slots[0]),(9,9))
        g.key(pg.K_LEFTBRACKET)
        self.assertEqual(g.practice_id,7)
        g.lab_action('select',8)
        self.assertEqual(g.practice_id,7)
        g.leave_lab()

    def test_legacy_mastery(self):
        g=self.game
        with tempfile.TemporaryDirectory() as folder:
            data={f'gesture{i}':1 for i in SKILLS}
            data.update(casts8=999,casts9=10)
            (Path(folder)/'profile.json').write_text(json.dumps(data))
            try:
                g.load_records(Path(folder))
                self.assertIn(5,g.medals)
                self.assertEqual(g.book['casts9'],10)
                g.action(('records',2))
                with patch.object(g,'label',wraps=g.label) as labels:g.draw()
                self.assertTrue(any('Reflect Shield' in c.args[0] for c in labels.call_args_list))
            finally:
                g.load_records(None)

    def test_all_arena_skills_and_return(self):
        g=self.game
        g.action(('lab_start',False))
        g.options[1]=True
        for i in SKILLS:
            g.lab_action('select',i)
            g.targets()
            self.assertTrue(g.cast(i))
            g.update(.04)
            g.draw()
            self.assertEqual(g.energy,100)
            self.assertEqual(g.cd[i],0)
        self.assertFalse(g.trials)
        g.elapsed=500
        g.update(.1)
        self.assertTrue(g.training)
        g.key(pg.K_ESCAPE)
        self.assertFalse(g.training)
        self.assertEqual(g.inventory,[0])
        self.assertEqual(g.state,'menu')

    def test_every_skill_denial(self):
        g=self.game
        for i in SKILLS:
            g.start_map()
            g.inventory=[]
            self.assertFalse(g.cast(i))
            self.assertEqual(g.rejection,'Chưa sở hữu')
            g.inventory=[i]
            g.enemies=[dict(p=V(50,0),hp=30,friendly=0,kind=0,hit=0)]
            g.energy=0
            self.assertFalse(g.cast(i))
            self.assertEqual(g.rejection,'Không đủ năng lượng')
            self.assertEqual(g.cd[i],0)
            g.energy=100
            g.cd[i]=1
            self.assertFalse(g.cast(i))
            self.assertEqual(g.energy,100)
            g.state='boss'
            g.slots=[]
            g.cd[i]=0
            self.assertFalse(g.cast(i))
            self.assertEqual(g.rejection,'Chưa trang bị')

    def test_local_records_and_measured_trial(self):
        g=self.game
        with tempfile.TemporaryDirectory() as folder, patch('game.arena.ROOT',Path(folder)):
            g.load_records(Path(folder))
            try:
                g.enter_lab()
                g.lab_action('measure')
                self.assertIsNone(g.trial_start)
                with patch.object(g.hands,'frame',bytes(480*360*3)):
                    for j in range(10):
                        t=time.monotonic()+j
                        with patch('main.time.monotonic',return_value=t):
                            g.hands.last=t
                            for k in range(8):
                                stamp=t-.42+k*.06
                                g.hands.sample=(None,(0,0),stamp)
                                with patch('main.time.monotonic',return_value=stamp):g.read_gesture()
                            g.lab_action('measure')
                            for k in range(9):
                                g.hands.sample=('fist',(.5,.5),t+.01+k*.05)
                                g.read_gesture()
                self.assertEqual(g.summary(0)[:2],(10,10))
                self.assertEqual(g.overlay,'results')
                g.draw()
                g.export()
                self.assertEqual(len(list((Path(folder)/'reports').glob('*.csv'))),1)
                g.leave_lab()
                g.start_map()
                g.elapsed=TIMES[0]
                g.update(.01)
                g.load_records(Path(folder))
                self.assertIn(0,g.medals)
                self.assertNotIn('cleared1',g.book)
                self.assertNotIn('casts0',g.book)
                for j in range(3):
                    g.action(('records',j))
                    g.draw()
            finally:
                g.load_records(None)
                g.hands.last=0
                g.hands.sample=(None,(0,0),0)

    def test_tutorial_and_calibration(self):
        from types import SimpleNamespace
        g=self.game
        with tempfile.TemporaryDirectory() as folder, patch('game.controls.CONTROL_FILE',Path(folder)/'gestures.json'):
            g.overlay='settings'
            g.tab=5
            from game.gestures import HandShape
            from tests.test_vision import landmarks
            g.control_action('calibrate',['both'])
            for j,pose in enumerate((None,'open','pinch','fist','index','v','relaxed')):
                values=HandShape(landmarks(pose)).features if pose else None
                g.control_action('sample',[])
                for k in range(25):
                    g.capture_calibration(SimpleNamespace(features=values),(.31,.52),j+k*.06)
            self.assertIsNone(g.cal_step)
            self.assertEqual(g.stick_cal.proposal,(.31,.52))
            g.action(('stick','save'))
            self.assertAlmostEqual(g.controls['cx'],.31)
            g.draw()
            g.enter_lab(True)
            g.update(.1)
            self.assertEqual(g.lesson,0)
            g.leave_lab()
            self.assertNotIn('tutorial',g.book)
            g.control_action('control_reset',[])

    def test_right_wizard_via_live_samples(self):
        from game.gestures import HandShape, PRESETS
        from tests.test_vision import landmarks
        g=self.game
        with tempfile.TemporaryDirectory() as folder, patch('game.controls.CONTROL_FILE',Path(folder)/'gestures.json'):
            g.overlay='settings'
            g.action(('tab',5))
            for title,options in PRESETS.items():
                g.action(('preset',title))
                for k,v in options.items():self.assertEqual(g.controls[k],v)
            g.action(('auto',))
            g.action(('calibrate',))
            t=time.monotonic()+1
            with patch.multiple(g.hands,shape=None,sample=(None,(0,0),0)):
                for i,p in enumerate(('open','pinch','fist','index','v','relaxed'),1):
                    self.assertEqual(g.cal_step,i)
                    g.draw()
                    g.action(('sample',))
                    g.hands.shape=HandShape(landmarks(p))
                    for _ in range(14):
                        t+=.05
                        g.hands.sample=(p,(.5,.5),t)
                        with patch('main.time.monotonic',return_value=t):g.read_gesture()
            self.assertIsNone(g.cal_step)
            self.assertIsNone(g.stick_cal)
            self.assertEqual(g.cal_message,'Đã lưu hiệu chỉnh tay phải')
            g.control_init()
            self.assertGreater(g.controls['pinch'],.2)
            g.control_action('control_reset',[])
            g.overlay=None

    def test_landmarks_through_activation(self):
        from game.gestures import HandShape, MOTION, STEPS
        from tests.test_vision import landmarks, path
        g=self.game
        with patch.object(g,'book',{}), patch.object(g,'medals',set()), patch.object(g.hands,'sample',None):
            for i,steps in STEPS.items():
                g.enter_lab()
                g.lab_action('select',i)
                t=time.monotonic()+.02
                for step in steps:
                    if step in MOTION:points=path(step)
                    else:
                        raw=HandShape(landmarks(step)).pose
                        points=[(0,0)]*5
                    for x,y in points:
                        g.hands.sample=(raw,(.5+x*.17,.5+y*.17),t)
                        with patch('main.time.monotonic',return_value=t):g.read_gesture()
                        t+=.05
                self.assertEqual(g.used,{i},SKILLS[i][0])
            self.assertIn(5,g.medals)
            g.leave_lab()

    def test_tutorial_end_to_end(self):
        from game.gestures import HandShape
        from tests.test_vision import landmarks
        g=self.game
        with tempfile.TemporaryDirectory() as folder, patch('game.controls.CONTROL_FILE',Path(folder)/'gestures.json'), patch.object(g,'book',{}):
            g.enter_lab(True,True)
            t=time.monotonic()+.1
            def samples(pose,count):
                nonlocal t
                for j in range(count):
                    g.hands.last=t
                    g.hands.sample=(pose,(.5,.5),t)
                    g.hands.shape=HandShape(landmarks(pose)) if pose else None
                    with patch('main.time.monotonic',return_value=t):g.update(.05)
                    t+=.05
            with patch.multiple(g.hands,frame=bytes(480*360*3),left_point=(g.controls['cx'],g.controls['cy']),last=0,shape=None,sample=(None,(0,0),0)):
                samples(None,16)
                self.assertEqual(g.lesson,2)
                g.p+=V(90,0)
                samples('open',15)
                self.assertEqual(g.lesson,4)
                samples('fist',6)
                self.assertEqual(g.lesson,5)
                g.p=g.items[0][0].copy()
                samples(None,80)
                self.assertEqual(g.lesson,7)
                g.p=V()
                samples(None,1)
                g.p=g.core[0].copy()
                samples(None,1)
                self.assertEqual(g.lesson,9)
                g.key(pg.K_RETURN)
                self.assertTrue(g.book['tutorial'])
                self.assertFalse(g.training)
                self.assertEqual(g.state,'story')
            g.control_action('control_reset',[])

    def test_modern_controls(self):
        g=self.game
        self.click(('home',4))
        self.click(('tab',4))
        self.click(('dropdown','mode'))
        self.click(('option','mode','window'))
        self.click(('dropdown','resolution'))
        size=g.size_choices('window')[0]
        self.click(('option','resolution',size))
        self.click(('segment','scale',125))
        self.click(('segment','limit',120))
        self.assertEqual(g.display_draft,dict(mode='window',width=size[0],height=size[1],limit=120,scale=125))
        self.click(('apply',))
        self.click(('revert',))
        self.click(('tab',1))
        if g.sounds:
            self.click(('slider','master',330,400))
            g.slider_move(430)
            g.slider_end()
            self.assertEqual(g.cfg['master'],25)
            self.assertEqual(json.loads(interface.CONFIG.read_text())['master'],25)
        self.click(('tab',2))
        prev=g.cfg['small_camera']
        self.click(('toggle','small_camera'))
        self.assertNotEqual(g.cfg['small_camera'],prev)
        self.click(('toggle','small_camera'))

    def test_transitions_are_presentation_only(self):
        g=self.game
        g.start_map()
        g.draw()
        g.key(pg.K_p)
        g.draw()
        snapshot=g.hp,g.elapsed,g.cd.copy(),g.p.copy()
        for dt in (.01,.1,.18,.25):
            g.menu_t+=dt
            g.draw()
        self.assertIsNone(g.outgoing)
        self.assertEqual(snapshot,(g.hp,g.elapsed,g.cd,g.p))
        g.key(pg.K_p)
        g.open_core_wheel()
        result=g.wheel_result
        for t in (0.,.5,2.39,2.4,2.6,3.1):
            g.menu_t+=.2
            g.wheel_time=t
            g.draw()
            self.assertEqual(g.wheel_result,result)
        self.click(('reward',))
        complete(g)
        self.assertEqual(g.inventory[-1],result)

    def test_menu_and_camera_setup(self):
        g = self.game
        self.click(('home',2))
        self.click(('pick',len(SKILLS)-1))
        self.click(('guide',1))
        self.click(('back',))
        self.assertEqual(g.overlay,'inventory')
        self.click(('back',))
        self.click(('home',3))
        self.assertEqual(g.guide_page,4)
        for i in range(g.pages):
            self.click(('page',i))
        self.click(('back',))
        with patch.object(g,'camera_enabled',True):
            self.click(('home',0))
            self.assertEqual(g.overlay,'setup')
            self.click(('confirm',))
            for _ in range(4):
                self.click(('story',))
            self.assertEqual(g.state,'play')

    def test_pause_settings_and_stale_input(self):
        g = self.game
        g.start_map()
        g.cast(0)
        g.hands.last = time.monotonic()
        g.hands.move = V(1,0)
        g.key(pg.K_p)
        before = g.elapsed,g.cd.copy(),g.r(),g.p.copy()
        self.click(('pause',2))
        for tab in range(4):
            self.click(('tab',tab))
            g.update(.2)
        self.click(('tab',0))
        self.click(('toggle','fps'))
        self.assertEqual(json.loads(interface.CONFIG.read_text())['fps'],g.cfg['fps'])
        self.click(('back',))
        self.click(('pause',1))
        self.click(('back',))
        self.assertTrue(g.paused)
        self.assertEqual(before,(g.elapsed,g.cd,g.r(),g.p))
        self.click(('pause',0))
        g.update(.02)
        self.assertEqual(g.p,V())
        self.assertGreater(g.elapsed,0)

    def test_device_switch_waits_for_previous_thread(self):
        g = self.game
        with patch.object(g,'hand_type') as factory, patch.object(g,'hands') as old:
            old.thread.is_alive.side_effect = [True,False]
            g.switch_camera(2)
            self.assertFalse(old.running)
            g.poll_camera()
            factory.assert_not_called()
            g.poll_camera()
            factory.assert_called_once_with(True,2)

    def test_viewports_and_preview(self):
        g = self.game
        original = pg.display.get_surface().get_size()
        try:
            with patch.object(g.hands,'frame',bytes(480*360*3)):
                for size in [(640,480),(1280,720),(1024,900)]:
                    pg.display.set_mode(size)
                    g.overlay='settings'
                    g.tab=2
                    self.click(('back',))
                    g.start_map()
                    g.draw()
                    self.assertEqual(g.logical_mouse(g.viewport().topleft),(0,0))
                    g.reset()
        finally:
            pg.display.set_mode(original)

    def test_journey_mouse(self):
        g = self.game
        g.start_map()
        for stage in range(len(TIMES)):
            g.elapsed = TIMES[stage]
            g.update(.01)
            complete(g)
            self.assertEqual(g.state,'choice')
            self.click(('inventory',))
            self.click(('back',))
            if stage+1<len(TIMES):
                self.click(('key',pg.K_n))
                self.assertEqual(g.state,'story')
                self.click(('skip',))
        self.click(('key',pg.K_b))
        for j in range(3):
            self.click(('pick',j))
        self.click(('pick',1))
        g.draw()
        self.assertNotIn(('key',pg.K_RETURN),[a for r,a in g.buttons])
        self.click(('pick',1))
        self.click(('key',pg.K_RETURN))
        self.assertEqual(g.state,'story')
        self.click(('skip',))
        self.assertEqual(g.state,'boss')
        for hp,phase in [(900,1),(540,2),(270,3)]:
            g.boss_hp=hp
            g.boss_fire=.3
            g.draw()
            self.assertEqual(g.phase,phase)
        g.boss_hp=0
        g.update(.01)
        self.click(('end',1))
        self.assertEqual(g.state,'menu')

    def test_all_skills_and_rewards(self):
        g = self.game
        for i,(name,tier,*_) in SKILLS.items():
            g.reset()
            g.start_map()
            self.assertIn(name,g.skill_art['icons'])
            if tier:
                with patch('main.roll_core_skill',return_value=i):
                    g.open_core_wheel()
                g.wheel_time=.3
                g.draw()
                self.assertNotIn(('reward',),[a for r,a in g.buttons])
                g.wheel_time=2.4
                self.click(('reward',))
                complete(g)
                self.assertEqual(g.inventory[-1],i)
            elif i:
                g.unlock_skill(i)
            if i==6:
                g.enemies=[dict(hp=100,p=V(50,0),friendly=0,kind=0,hit=0)]
            self.assertTrue(g.cast(i))
            g.update(.01)
            g.draw()
            self.assertIn(i,g.used)

    def test_robot_shots_and_defeat(self):
        g = self.game
        for name,(_,damage,_) in RANGED.items():
            for mode in ('hit','dodge','shield','wall'):
                g.reset()
                g.start_map()
                g.spawn=100
                g.buildings=[]
                g.enemies=[dict(p=V(200,0),kind=1,model=name,hp=100,hit=0,friendly=0)]
                for _ in range(60):g.update(1/60)
                self.assertEqual(len(g.shots),1)
                if mode=='dodge':g.p.y=80
                if mode=='shield':g.shield=4
                if mode=='wall':g.buildings=[pg.Rect(90,-40,20,80)]
                for _ in range(120):g.update(1/60)
                self.assertEqual(g.hp,100-damage if mode=='hit' else 100)
        g.hp=.01
        g.p=V(5000,0)
        g.update(.02)
        self.assertEqual(g.state,'lose')
        self.click(('end',0))
        self.assertEqual(g.state,'story')

    def test_admin_menu_stages_and_skills(self):
        g = self.game
        self.click(('admin',))
        self.assertEqual(g.overlay,'admin')
        # Pick arbitrary skills individually, then jump straight to stage 4.
        self.click(('admin_skill',14))
        self.click(('admin_skill',10))
        self.assertEqual(g.inventory,[0,14,10])
        self.click(('admin_stage',3))
        self.assertIsNone(g.overlay)
        self.assertEqual((g.state,g.stage,g.inventory),('play',3,[0,14,10]))
        self.assertTrue(g.cast(10))
        # Open via F4 mid-run, unlock all skills, heal, and jump to Boss directly.
        g.key(pg.K_F4)
        self.assertEqual(g.overlay,'admin')
        self.click(('admin_all',True))
        self.assertEqual(len(g.inventory),len(SKILLS))
        g.hp,g.energy=12,5
        self.click(('admin_heal',))
        self.assertEqual((g.hp,g.energy),(100,100))
        self.click(('admin_boss',True))
        self.assertIsNone(g.overlay)
        self.assertEqual(g.state,'boss')
        self.assertLessEqual(len(g.slots),3)
        self.assertTrue(all(s in g.inventory for s in g.slots))
        # Reset to 1 skill and test loadout entry from Admin Menu.
        g.key(pg.K_F4)
        self.click(('admin_all',False))
        self.assertEqual(g.inventory,[0])
        self.click(('admin_boss',False))
        self.assertEqual(g.state,'loadout')
        self.assertGreaterEqual(len(g.inventory),3)

    def test_admin_immortal_armor_and_energy(self):
        g = self.game
        self.click(('admin',))
        self.assertEqual(g.overlay,'admin')
        # Toggle immortal armor and infinite energy ON in Admin Menu.
        self.click(('admin_armor',))
        self.click(('admin_energy',))
        self.assertTrue((g.admin_armor,g.admin_energy)==(True,True))
        self.assertGreaterEqual(g.shield,3)
        self.assertEqual(g.energy,100)
        # Enter stage 1 and verify shield, outside-zone immunity, and zero energy drain.
        self.click(('admin_stage',0))
        self.assertEqual(g.state,'play')
        self.assertGreaterEqual(g.shield,3)
        g.inventory=list(SKILLS)
        g.show_skill_page()
        self.assertTrue(g.cast(0))
        self.assertEqual(g.energy,100)
        # Simulate incoming enemy shot, melee contact, and outside-zone damage for > 4s.
        g.spawn=100
        g.buildings=[]
        g.p=V(5000,0)
        g.enemies=[dict(p=V(5000,0),kind=0,model='01_Sentinel',hp=50,hit=0,friendly=0)]
        g.shots=[dict(p=V(5000,0),v=V(0,0),d=25,life=1,enemy=True,col=(255,0,0),pierce=False,hits=set())]
        for _ in range(240):
            g.update(1/60)
        self.assertEqual(g.hp,100)
        self.assertGreaterEqual(g.shield,3)
        self.assertEqual(g.energy,100)
        g.draw()
        # Toggle both OFF via F4 Admin Menu and verify normal behavior resumes.
        g.key(pg.K_F4)
        self.click(('admin_armor',))
        self.click(('admin_energy',))
        self.assertFalse(g.admin_armor)
        self.assertFalse(g.admin_energy)
        self.assertEqual(g.shield,0)
        g.key(pg.K_ESCAPE)
        self.assertTrue(g.cast(1))
        self.assertLess(g.energy,100)
        g.update(.5)
        self.assertLess(g.hp,100)


if __name__=='__main__':
    unittest.main()
