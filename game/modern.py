"""Presentation-only helpers for the Pygame interface."""
from functools import lru_cache
import math
import pygame as pg


def clamp(x):
    return min(1., max(0., x))


def ease(t):
    return 1 - (1-clamp(t))**3


def in_out(t):
    t = clamp(t)
    return 4*t**3 if t < .5 else 1-4*(1-t)**3


def mix(a,b,t):
    return tuple(round(x+(y-x)*clamp(t)) for x,y in zip(a[:3],b[:3]))


def quint(t):
    return 1-(1-clamp(t))**5


def spring(t):
    t=clamp(t)
    return 1-(1-t)**3*math.cos(7*t)


@lru_cache(48)
def halo(radius,color):
    layer=pg.Surface((radius*2,radius*2),pg.SRCALPHA)
    for r in range(radius,0,-3):
        pg.draw.circle(layer,(*color[:3],round(150*(1-r/radius)**2)),(radius,radius),r)
    return layer


class Motion:
    """Reversible tweens evaluated using the game's accumulated frame time."""
    def __init__(self):
        self.tracks = {}

    def value(self,key,now,target,duration=.13,initial=0.):
        start,old,end=self.tracks.get(key,(now,initial,initial))
        value=old+(end-old)*(1-(1-clamp((now-start)/duration))**2)
        if target!=end:
            self.tracks[key]=(now,value,target)
        return value


@lru_cache(128)
def glass(w,h,fill,rim,alpha=224,radius=7):
    radius=min(radius,h//2,w//2)
    s=pg.Surface((w+12,h+14),pg.SRCALPHA)
    r=pg.Rect(6,4,w,h)
    for spread in (5,3,1):
        pg.draw.rect(s,(0,3,12,32-spread*4),r.move(0,3).inflate(2*spread,2*spread),
                     border_radius=radius+spread)
    body=pg.Surface((w,h),pg.SRCALPHA)
    pg.draw.rect(body,(255,255,255,255),body.get_rect(),border_radius=radius)
    top=mix(fill,(214,230,255),.042)
    for y in range(h):
        body.fill((*mix(top,fill,y/h),alpha),(0,y,w,1),pg.BLEND_RGBA_MULT)
    pg.draw.rect(body,(*rim,115),body.get_rect(),1,border_radius=radius)
    if w>130 and h>38:
        for x in range(9,w-9,3):
            pg.draw.line(body,(*mix(rim,(219,246,255),.29),round(175*(1-x/w)**2)),(x,0),(x+2,0))
        pg.draw.lines(body,(*rim,205),False,[(w-23,h-1),(w-10,h-1),(w-1,h-10),(w-1,h-18)],2)
    s.blit(body,r)
    return s


@lru_cache(12)
def wash(right=False):
    s=pg.Surface((960,680),pg.SRCALPHA)
    for x in range(960):
        t=clamp((x-215)/540)
        alpha=round(235*(1-in_out(t))) if not right else round(140*in_out(t))
        pg.draw.line(s,(6,10,21,alpha),(x,0),(x,680))
    return s


@lru_cache(8)
def backdrop(tint):
    s=pg.Surface((960,680))
    s.fill((7,10,18))
    for i in range(84,0,-1):
        pg.draw.circle(s,mix((8,12,22),tint,.14*(1-i/84)**2),(123,12),i*10)
    for i in range(53,0,-1):
        pg.draw.circle(s,mix((8,12,22),(139,92,246),.10*(1-i/53)**2),(917,660),i*10)
    for x in range(12,960,32):
        for y in range(12,680,32):
            pg.draw.line(s,mix(s.get_at((x,y)),tint,.14),(x,y),(x+2,y))
    for j in range(5):
        x=640+j*19
        pg.draw.lines(s,mix((7,10,18),tint,.13),False,[(x,0),(x+72,72),(x+136,72),(960,896-x)])
    return s


@lru_cache(12)
def rounded_mask(size):
    s=pg.Surface(size,pg.SRCALPHA)
    pg.draw.rect(s,'white',s.get_rect(),border_radius=12)
    return s


@lru_cache(4)
def side_art(width,height,accent):
    """Peripheral light and circuitry for wide displays, outside the input area."""
    strip=pg.Surface((width,height))
    strip.fill((5,8,15))
    for x in range(width):
        pg.draw.line(strip,mix((5,8,15),accent,.12*(x/width)**2),(x,0),(x,height))
    for y in range(0,height,36):
        for x in range(0,width,36):
            pg.draw.circle(strip,mix((5,8,15),accent,.2),(x,y),1)
    for j in range(4):
        x=width-14-j*10
        y=height//5+j*24
        color=mix((5,8,15),accent,.24 if j else .48)
        for sign in (-1,1):
            base=height if sign==-1 else 0
            pg.draw.lines(strip,color,False,[(x,base),(x,base+sign*y),
                          (x-38,base+sign*(y+38)),(x-38,base+sign*(y+79))])
            pg.draw.circle(strip,color,(x-38,base+sign*(y+79)),3,1)
    return strip,pg.transform.flip(strip,True,False)


def reveal(screen,before,rect,t,scale=.06,slide=10):
    """Animate only the card region, preserving the backdrop underneath."""
    if before is None:return
    t=ease(t)
    box=pg.Rect(rect)
    card=screen.subsurface(box).copy()
    screen.blit(before,box)
    if t<=0:return
    factor=1-scale*(1-t)
    surface=pg.transform.smoothscale(card,(round(box.w*factor),round(box.h*factor)))
    surface.set_alpha(round(t*255))
    screen.blit(surface,surface.get_rect(center=(box.centerx,box.centery+round(slide*(1-t)))))

