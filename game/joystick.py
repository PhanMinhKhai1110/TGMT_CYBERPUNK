"""Mirrored camera coordinates in, unit-length game movement out."""
from statistics import median
import pygame as pg
from pygame.math import Vector2 as V

# default, minimum, maximum, increment
STICK={
    'cx':(.28,0.,1.,.01), 'cy':(.56,0.,1.,.01),
    'dead':(.05,.01,.1,.005), 'radius':(.15,.09,.25,.01),
    'left':(1.,.5,2.,.1), 'left_smooth':(.35,0.,.8,.05),
}
PALM=(0,5,9,13,17)


def palm_center(landmarks):
    return tuple(sum(getattr(landmarks[i],axis) for i in PALM)/len(PALM) for axis in ('x','y'))


def offset(a,b,aspect):
    return V((a[0]-b[0])*max(1,aspect),(a[1]-b[1])*max(1,1/aspect))


def has_room(point,radius,aspect):
    x,y=point
    return min(x,1-x)*max(1,aspect)>=radius and min(y,1-y)*max(1,1/aspect)>=radius


def movement(point,aspect,cfg,previous,dt):
    if point is None:return V()
    delta=offset(point,(cfg['cx'],cfg['cy']),aspect)
    distance=delta.length()
    if distance<=cfg['dead']+1e-9:return V()
    distance_fraction=min(1.,(distance-cfg['dead'])/(cfg['radius']-cfg['dead']))
    target=delta.normalize()*(distance_fraction**(1/cfg['left']))
    if 0<dt<cfg['gap'] and previous.dot(target)>0:
        weight=cfg['left_smooth']**(dt*30)
        target=target.lerp(previous,weight)
        if distance_fraction>=1-1e-9:target.normalize_ip()
    return target


class Calibration:
    def __init__(self):
        self.samples=[]
        self.proposal=None
        self.message='Đặt tay trái ở vị trí nghỉ thoải mái'
        self.progress=0.

    def feed(self,point,stamp,aspect,radius):
        if self.proposal:return
        if self.samples and stamp<=self.samples[-1][0]:return
        if point is None or not has_room(point,radius+.02,aspect):
            self.samples.clear()
            self.progress=0.
            self.message='Đang tìm tay trái' if point is None else 'Quá sát mép · đưa tay vào trong khung'
            return
        if self.samples and (stamp-self.samples[-1][0]>.22 or
                             offset(point,self.samples[0][1],aspect).length()>.035):
            self.samples.clear()
        self.samples.append((stamp,point))
        self.progress=min(1.,(stamp-self.samples[0][0])/1.3,len(self.samples)/10)
        self.message='Giữ yên tay trái khoảng 1,3 giây'
        if self.progress>=1:
            self.proposal=tuple(map(median,zip(*(p for _,p in self.samples))))
            self.message='Kiểm tra tâm mới rồi nhấn Xác nhận'


def draw_stick(surface,cfg,point,center=None):
    w,h=surface.get_size()
    def pixel(p):return round(p[0]*w),round(p[1]*h)
    origin=pixel(center or (cfg['cx'],cfg['cy']))
    for key,color in [('radius',(0,229,255)),('dead',(255,209,66))]:
        pg.draw.circle(surface,color,origin,max(1,round(min(w,h)*cfg[key])),2 if h>150 else 1)
    pg.draw.circle(surface,(255,209,66),origin,2)
    if point is not None:
        end=pixel(point)
        pg.draw.line(surface,(54,230,160),origin,end,2)
        pg.draw.circle(surface,(5,10,19),end,6 if h>150 else 3)
        pg.draw.circle(surface,(54,255,144),end,4 if h>150 else 2)

