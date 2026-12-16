"""Game-thread soundtrack director and bounded SDL mixer buses."""
import logging
import time
import pygame as pg
from game.config import ASSETS
from game.world import TIMES, warning_seconds, CORE_CRITICAL, core_seconds
from game.gestures import STEPS

VOLUMES=('master','music','skill','items','ui','environment','alerts','gestures')
BUS={'skills':('skill',range(4,8)), 'enemies':('skill',range(8,10)),
     'items':('items',range(10,12)), 'interface':('ui',range(12,14)),
     'gestures':('gestures',range(14,16)), 'alerts':('alerts',range(16,19)),
     'rewards':('ui',range(19,22))}
PREVIEW={'master':'interface/apply','music':'rewards/clear','skill':'skills/skill_00',
         'items':'items/hp','ui':'interface/click','environment':'environment/zone_02',
         'alerts':'alerts/ten','gestures':'gestures/complete'}


def theme(g):
    calibrating=g.overlay=='setup' or (g.overlay=='settings' and (g.cal_step is not None or g.stick_cal))
    if g.training or g.state=='skill_verification' or calibrating:
        return 'training'
    if g.state=='skill_received':return 'neural_roulette' if g.received[1]=='core' else 'mission_complete'
    if g.state=='play':
        hot=g.cfg['critical'] and g.elapsed>=TIMES[g.stage]*.75
        return f'map_{g.stage+1:02}_'+('critical' if hot else 'normal')
    if g.state=='boss':return f'boss_phase_{g.phase:02}'
    return {'story':'story','wheel':'neural_roulette','choice':'mission_complete',
            'loadout':'mission_complete','win':'victory','lose':'game_over'}.get(g.state,'lobby')


class AudioManager:
    def __init__(self,cfg,root=ASSETS/'audio'):
        self.cfg=cfg
        self.root=root
        self.cache={}
        self.last={}
        self.voices={}
        self.channels=[]
        self.names=[None,None]
        self.gains=[0.,0.]
        self.target=None
        self.hover=None
        self.view=None
        self.dialog=False
        self.duck=self.pause=1.
        self.priority_until=0.
        self.last_time=time.monotonic()
        self.fade=1.
        self.preview_key=None
        self.reset_map()
        if pg.mixer.get_init():
            pg.mixer.set_num_channels(23)
            pg.mixer.set_reserved(23)
            self.channels=[pg.mixer.Channel(i) for i in range(23)]

    def reset_map(self):
        self.warned=set()
        self.phase=1

    def load(self,key):
        if key not in self.cache:
            ext='.ogg' if key.startswith(('music/','environment/')) else '.wav'
            try:
                self.cache[key]=pg.mixer.Sound(str(self.root/(key+ext)))
                if key=='alerts/expire':self.cache[key].set_volume(.55)
            except (OSError,pg.error) as error:
                logging.warning('Audio %s: %s',key,error)
                self.cache[key]=None
        return self.cache[key]

    def preload(self):
        if self.channels:
            for p in self.root.glob('*/*'):
                if p.suffix in ('.wav','.ogg'):self.load(p.parent.name+'/'+p.stem)

    def level(self,key):
        if self.cfg['mute'] or key=='gestures' and not self.cfg['gesture_audio']:return 0.
        return self.cfg['master']*self.cfg[key]/10000

    def play(self,key,interval=.09,important=False):
        if not self.channels:return False
        now=time.monotonic()
        if now-self.last.get(key,-1e6)<interval:return False
        group=key.split('/')[0]
        volume,pool=BUS[group]
        sound=self.load(key)
        if sound is None or not self.level(volume):return False
        available=next((i for i in pool if not self.channels[i].get_busy()),None)
        if available is None:
            if (group=='skills' or key=='enemies/impact') and not important:return False
            available=min(pool,key=lambda i:self.voices.get(i,('',0))[1])
        channel=self.channels[available]
        channel.set_volume(self.level(volume))
        channel.play(sound)
        self.last[key]=now
        self.voices[available]=(volume,now)
        if important:self.priority_until=max(self.priority_until,now+sound.get_length())
        return True

    def preview(self,key):
        if not self.channels:return
        self.preview_key=key
        c=self.channels[22]
        c.stop()
        c.set_volume(self.preview_level())
        sound=self.load(PREVIEW[key])
        if sound:c.play(sound,maxtime=650,fade_ms=20)

    def volume(self):
        if not self.channels:return
        for i,gain in enumerate(self.gains):
            self.channels[i].set_volume(self.level('music')*gain*self.duck*self.pause)
            self.channels[i+2].set_volume(self.level('environment')*gain*self.pause*.25)
        for i,(key,_) in self.voices.items():
            if self.channels[i].get_busy():self.channels[i].set_volume(self.level(key))
        if self.preview_key:
            self.channels[22].set_volume(self.preview_level())

    def preview_level(self):
        if self.preview_key=='master':return 0. if self.cfg['mute'] else self.cfg['master']/200
        return self.level(self.preview_key)

    def switch(self,name):
        if name==self.target or not self.channels:return
        old=self.target
        self.target=name
        self.fade=.75 if 'neural_roulette' in (old,name) else 1. if name.startswith('boss') else 1.45
        if name in self.names:return
        i=0 if self.gains[0]<self.gains[1] else 1
        self.names[i]=name
        self.gains[i]=0.
        zone=name[4:6] if name.startswith('map_') else '06' if name.startswith('boss') else None
        for slot,key in ((i,'music/'+name),(i+2,'environment/zone_'+zone if zone else None)):
            c=self.channels[slot]
            c.stop()
            c.set_volume(0)
            sound=self.load(key) if key else None
            if sound:c.play(sound,loops=-1)

    def tick(self,dt,paused=False,dialog=False):
        if not self.channels:return
        dt=max(0.,dt)
        for i,name in enumerate(self.names):
            if name is None:continue
            if name==self.target:self.gains[i]=min(1.,self.gains[i]+dt/self.fade)
            else:
                self.gains[i]=max(0.,self.gains[i]-dt/self.fade)
                if not self.gains[i]:
                    self.channels[i].stop()
                    self.channels[i+2].stop()
                    self.names[i]=None
        duck=.48 if dialog or time.monotonic()<self.priority_until else 1.
        self.duck+=(duck-self.duck)*min(1.,dt*(12 if duck<self.duck else 3))
        self.pause+=((.36 if paused else 1.)-self.pause)*min(1.,dt*6)
        self.volume()

    def update(self,g):
        if not self.channels:return
        now=time.monotonic()
        dt=now-self.last_time
        self.last_time=now
        name=theme(g)
        if name!=self.target:self.switch(name)
        view=(g.overlay or g.state,g.paused)
        dialog=bool(g.display_pending or g.state=='skill_received')
        if dialog and not self.dialog:self.play('interface/dialog')
        elif self.view and view!=self.view:
            if g.paused and not self.view[1]:self.play('interface/dialog')
            elif g.overlay=='inventory':self.play('interface/inventory')
            elif g.overlay or g.state=='menu':self.play('interface/menu')
        self.dialog=dialog
        self.view=view
        if not (g.training or g.paused or g.overlay) and g.state in ('play','boss'):
            if g.state=='play':
                if TIMES[g.stage]-g.elapsed<=warning_seconds(g.stage) and 'ten' not in self.warned:
                    self.warned.add('ten')
                    self.play('alerts/ten',important=True)
                if g.core and core_seconds(g.core[1])<=CORE_CRITICAL and 'expire' not in self.warned:
                    self.warned.add('expire')
                    self.play('alerts/expire',important=True)
                if g.p.length()>g.r():self.play('alerts/outside',3.5)
            elif g.phase!=self.phase:
                self.phase=g.phase
                self.play('alerts/phase',important=True)
            if g.hp<=25:self.play('alerts/low_hp',6)
            if g.energy<=10:self.play('alerts/low_energy',5)
        self.tick(dt,g.paused,g.state=='story' or dialog)

    def gesture(self,r,before,skill):
        if skill is not None and r.completed!=skill:
            self.play('gestures/'+('complete' if len(STEPS[skill])>1 else 'pose'))
        elif r.chain and r.chain!=before and skill is None:
            self.play('gestures/'+('first' if len(r.chain)==1 else 'step'))
        elif not r.used and r.pending=='relaxed' and r.state=='Sẵn sàng' and before==('fist',):
            self.play('gestures/rearm')

