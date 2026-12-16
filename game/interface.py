"""Shared pixel interface for the 960 x 680 game canvas."""
import copy
import os
import math
import random
import time
import threading
from game.audio import AudioManager, VOLUMES
from pathlib import Path
from functools import lru_cache

import pygame as pg
from pygame.math import Vector2 as V
from game.arena import Arena, REACH
from game.controls import Controls
from game.joystick import draw_stick
from game.records import Records
from game.verification import SKILL_VERIFICATION, SKILL_RECEIVED, Verification
from game.balance import MAX_ENERGY, STAGE_BONUS
from game.story import BRIDGES, ENDINGS
from game.skills import ENERGY_COST, SKILLS, SKILL_IDS, TIMER_SLOTS, COLORS, RARITY_NAMES, GestureReader
from game.world import TIMES, enemy_cap, warning_seconds, CORE_WARNING, CORE_CRITICAL, core_seconds
from game.modern import halo, quint, spring
from game.config import CONFIG, DEFAULT, load_settings, write_settings
from game.modern import Motion, backdrop, clamp, ease, glass, in_out, mix, reveal, rounded_mask, wash

BG, DARK, PANEL, LINE, CYAN, BLUE, PURPLE, PINK, RED, GREEN, GOLD, WHITE, MUTED = [
    pg.Color('#'+h) for h in '070A12 0D1422 141E2D 314661 00E5FF 448AFF 9D5CFF FF2D95 FF4757 36E6A0 FFD166 F4F7FF A0AEC0'.split()]

MENU = ('BẮT ĐẦU TRÒ CHƠI','HƯỚNG DẪN','DANH SÁCH KỸ NĂNG','DANH SÁCH QUÁI VẬT','CÀI ĐẶT','THOÁT GAME')
PAUSE = ('TIẾP TỤC','HƯỚNG DẪN CỬ CHỈ','CÀI ĐẶT','CHƠI LẠI','VỀ MENU CHÍNH')
ICONS = ('40607078706040','7e424e404e427e','183c7eff7e3c18','42665a7e7e2424','185a7e667e5a18','42662418246642')
SIZES = ((960,540),(1280,720),(1366,768),(1600,900),(1920,1080),(2560,1440),(3840,2160))
MODES = {'window': ('Cửa sổ',0), 'resize': ('Cửa sổ có thể đổi kích thước',pg.RESIZABLE),
         'borderless': ('Cửa sổ không viền',pg.NOFRAME), 'full': ('Toàn màn hình',pg.FULLSCREEN)}
SCALES = (75,100,125,150)
LIMITS = (30,60,120,0)
DISPLAY_KEYS=('width','height','mode','scale','limit')


@lru_cache(None)
def font(size, bold):
    path=pg.font.match_font('bevietnampro,inter,roboto',bold=bold)
    if not path and os.name=='nt':
        file=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('segoeuib.ttf' if bold else 'segoeui.ttf')
        if file.is_file():path=str(file)
    if path:return pg.font.Font(path,size)
    return pg.font.SysFont('segoeui,arial,dejavusans',size,bold=bold)

@lru_cache(512)
def lettering(s, size, bold, color):
    return font(size,bold).render(s,True,color)

@lru_cache(256)
def resized(surface, size):
    return pg.transform.scale(surface,size)


def skyline(layer):
    rng = random.Random(530+layer)
    art = pg.Surface((540,340),pg.SRCALPHA)
    x = 0
    while x<540:
        w = rng.randrange(14,43)
        y = rng.randrange(55+layer*51,160+layer*40)
        base = [(35,40,77),(20,30,55),(10,18,33)][layer]
        light = rng.choice([(53,105,143),(117,55,122),(35,137,151)])
        pg.draw.rect(art,base,(x,y,w,310-y))
        pg.draw.rect(art,base,(x+4,y-6,w//2,7))
        pg.draw.line(art,base,(x+6,y),(x+6,y-20))
        pg.draw.rect(art,PINK,(x+5,y-21,2,2))
        pg.draw.line(art,light,(x,y),(x+w-2,y))
        for yy in range(y+5,275,6):
            for xx in range(x+3,x+w-3,5):
                if rng.random()<.34:
                    pg.draw.rect(art,light,(xx,yy,3,2))
        if layer and w>28:
            pg.draw.rect(art,light,(x+1,y+3,3,36))
            pg.draw.rect(art,base,(x+w-10,y+10,13,31))
            for j in range(4):
                pg.draw.rect(art,CYAN if x%2 else PINK,(x+w-8,y+12+j*7,8,4),1)
        x+=w
    return pg.transform.scale(art,(1080,680))


class Interface(Controls, Arena, Records, Verification):
    def init_ui(self, camera, index):
        font.cache_clear()
        resized.cache_clear()
        lettering.cache_clear()
        self.camera_ids=None
        self.scanner=None
        self.cam_page=0
        self.cfg, raw = load_settings(CONFIG)
        self.auto_size=pg.display.get_surface().get_size()
        self.desktop=pg.display.get_desktop_sizes()[0]
        self.full_modes=pg.display.list_modes()
        if isinstance(raw,dict) and 'width' not in raw:
            legacy=((960,680),(1152,816),(1344,952),(1440,1020))
            old_index=raw.get('size')
            if raw.get('fullscreen') is True:
                self.cfg.update(width=self.desktop[0],height=self.desktop[1],mode='full')
            elif type(old_index) is int and 0<=old_index<len(legacy):
                w,h=legacy[old_index]
                self.cfg.update(width=w,height=h)
        self.display_pending=None
        self.display_draft=None
        self.resize_save_at=None
        for key in VOLUMES:
            self.cfg[key]=max(0,min(100,self.cfg[key]))
        for key,choices in [('scale',SCALES),('limit',LIMITS),('mode',MODES)]:
            if self.cfg[key] not in choices:self.cfg[key]=DEFAULT[key]
        if not 0<=self.cfg['camera']<=255:self.cfg['camera']=0
        if not self.valid_size((self.cfg['width'],self.cfg['height']),self.cfg['mode']):
            self.cfg.update(mode='resize',width=self.auto_size[0],height=self.auto_size[1])
        if not self.set_window(self.cfg):
            self.safe_display()
        self.preview=self.cfg['preview']
        self.focus=self.tab=self.inspect=0
        self.overlay=None
        self.return_to=None
        self.buttons=[]
        self.quit_requested=False
        self.pressed=None
        self.transition=0
        self.previous=None
        self.motion=Motion()
        self.outgoing=None
        self.dropdown=None
        self.dragging=None
        self.tooltip_id=None
        self.modal_at=0
        self.scenes={}
        self.thumbnails={}
        self.rarity=None
        self.logo=[]
        face=pg.font.SysFont('bahnschrift,segoeui,arial',71,bold=True)
        for word,color in [('CYBERPUNK',WHITE),('REBELLION',CYAN)]:
            image=face.render(word,True,color)
            image=pg.transform.smoothscale(image,(409,round(image.get_height()*409/image.get_width())))
            h=image.get_height()
            mark=pg.Surface((430,h),pg.SRCALPHA)
            for y in range(h):
                shift=(h-y)//5+(4 if h*.46<y<h*.51 else 0)
                mark.blit(image,(shift,y),(0,y,409,1))
                mark.fill((*mix(WHITE,(101,148,224),.5*(y/h)**2),255),(0,y,430,1),pg.BLEND_RGBA_MULT)
            self.logo.append(mark)
        self.mouse=(-1,-1)
        self.mouse_moved=False
        self.move_after=0
        self.pending_cam=None
        self.error=''
        self.sky=[skyline(i) for i in range(3)]
        self.shade=pg.Surface((960,550),pg.SRCALPHA)
        self.veil=pg.Surface((960,680))
        self.veil.fill(BG)
        self.audio=AudioManager(self.cfg)
        self.sounds=bool(self.audio.channels)
        if index is not None:
            self.cfg['camera']=index
        self.cfg['camera']=max(0,self.cfg['camera'])
        self.cam_page=self.cfg['camera']//4
        self.hands=self.hand_type(camera,self.cfg['camera'])

    def core_color(self):
        seconds=core_seconds(self.core[1])
        return RED if seconds<=CORE_CRITICAL else GOLD if seconds<=CORE_WARNING else CYAN

    def soundtrack(self):
        self.audio.update(self)

    def cue(self,key):
        group='enemies' if key in ('hurt','shield','break','impact') else 'rewards'
        self.audio.play(group+'/'+key,important=group=='rewards')

    def volume(self):
        self.audio.volume()

    def valid_size(self,size,mode):
        w,h=size
        if not (320<=w<=self.desktop[0] and 240<=h<=self.desktop[1]):return False
        return mode!='full' or self.full_modes==-1 or size in self.full_modes

    def size_choices(self,mode):
        current=(self.cfg['width'],self.cfg['height'])
        sizes=set(SIZES+(current,self.auto_size,self.desktop))
        if mode=='full' and self.full_modes!=-1:sizes.update(self.full_modes)
        return sorted(size for size in sizes if self.valid_size(size,mode))

    def set_window(self,values):
        size=values['width'],values['height']
        if not self.valid_size(size,values['mode']):return False
        try:
            pg.display.set_mode(size,MODES[values['mode']][1])
            return pg.display.get_surface().get_size()==size
        except (pg.error,ValueError,OverflowError):
            return False

    def safe_display(self):
        self.cfg.update(mode='resize',width=self.auto_size[0],height=self.auto_size[1],scale=100,limit=60)
        pg.display.set_mode(self.auto_size,pg.RESIZABLE)

    def save_settings(self):
        if self.display_pending:return
        try:
            write_settings(CONFIG,self.cfg)
            self.error=''
        except OSError:
            self.error='Không lưu được cấu hình'

    def change(self,key,value):
        self.cfg[key]=value
        self.audio.play('interface/apply')
        self.preview=self.cfg['preview']
        self.volume()
        self.save_settings()

    def sync_display(self):
        self.display_draft={k:self.cfg[k] for k in DISPLAY_KEYS}

    def display_step(self,key,step):
        draft=self.display_draft
        if key=='resolution':
            choices=self.size_choices(draft['mode'])
            size=draft['width'],draft['height']
            draft['width'],draft['height']=choices[(choices.index(size)+step)%len(choices)]
            return
        modes=[m for m in MODES if self.size_choices(m)]
        choices={'mode':modes,'scale':SCALES,'limit':LIMITS}[key]
        draft[key]=choices[(choices.index(draft[key])+step)%len(choices)]
        if key=='mode':
            sizes=self.size_choices(draft[key])
            if (draft['width'],draft['height']) not in sizes:
                draft['width'],draft['height']=min(sizes,key=lambda s:abs(s[0]-draft['width']))

    def apply_display(self):
        self.modal_at=self.menu_t
        old={k:self.cfg[k] for k in DISPLAY_KEYS}
        self.resize_save_at=None
        self.cfg.update(self.display_draft)
        self.buttons=[]
        self.display_pending=(old,time.monotonic()+15)
        if not self.set_window(self.cfg):
            self.finish_display(False)
            self.error='Không thể sử dụng chế độ màn hình này.'
        else:
            self.display_pending=(old,time.monotonic()+15)

    def finish_display(self,accept):
        if not self.display_pending:return
        old,deadline=self.display_pending
        self.display_pending=None
        if accept and time.monotonic()<deadline:self.audio.play('interface/apply')
        size=pg.display.get_surface().get_size()
        if accept and self.cfg['mode']=='resize' and self.valid_size(size,'resize'):
            self.cfg.update(width=size[0],height=size[1])
        if not accept or time.monotonic()>=deadline:
            self.cfg.update(old)
            if not self.set_window(self.cfg):self.safe_display()
        self.sync_display()
        self.save_settings()
        self.buttons=[]

    def display_tick(self):
        now=time.monotonic()
        if self.display_pending and now>=self.display_pending[1]:
            self.finish_display(False)
        if self.resize_save_at and now>=self.resize_save_at:
            self.resize_save_at=None
            self.save_settings()

    def window_resized(self):
        if self.display_pending or self.cfg['mode']!='resize':return
        w,h=pg.display.get_surface().get_size()
        if self.valid_size((w,h),'resize') and (w,h)!=(self.cfg['width'],self.cfg['height']):
            self.cfg.update(width=w,height=h)
            self.sync_display()
            self.resize_save_at=time.monotonic()+.4

    def display_tab(self):
        if not self.display_draft:self.sync_display()
        draft=self.display_draft
        rows=(('resolution','Độ phân giải',f"{draft['width']} × {draft['height']}"),
              ('mode','Chế độ hiển thị',MODES[draft['mode']][0]),
              ('scale','Tỷ lệ giao diện',f"{draft['scale']}%"),
              ('limit','Giới hạn khung hình mỗi giây',str(draft['limit']) if draft['limit'] else 'Không giới hạn'))
        for i,(key,title,value) in enumerate(rows):
            y=158+76*i
            self.panel((223,y,695,64))
            self.label(title,236,y+18,WHITE,17,182)
            if i<2:
                self.button((433,y+10,463,44),value,('dropdown',key),selected=self.dropdown==key)
                pg.draw.lines(self.screen,BG if self.dropdown==key else CYAN,False,[(858,y+29),(864,y+35),(870,y+29)],2)
            else:
                for j,choice in enumerate(SCALES if key=='scale' else LIMITS):
                    name=f'{choice}%' if key=='scale' else str(choice) if choice else 'Không giới hạn'
                    self.button((433+j*117,y+10,111,44),name,('segment',key,choice),selected=choice==draft[key])
        self.label('Thay đổi sẽ tự hoàn tác sau 15 giây nếu bạn chưa xác nhận.',225,485,MUTED)
        self.button((224,545,154,56),'QUAY LẠI',('back',))
        self.button((391,545,257,56),'KHÔI PHỤC MẶC ĐỊNH',('defaults',),GOLD)
        self.button((661,545,257,56),'ÁP DỤNG',('apply',),GREEN,True)
        if self.dropdown:
            key=self.dropdown
            sizes=self.size_choices(draft['mode'])
            values=sizes if key=='resolution' else [m for m in MODES if self.size_choices(m)]
            page_size=8
            total=math.ceil(len(values)/page_size)
            self.drop_page%=total
            offset=self.drop_page*page_size
            options=values[offset:offset+page_size]
            y=216 if key=='resolution' else 292
            self.buttons=[]
            height=16+len(options)*42+(44 if total>1 else 0)
            rect=pg.Rect(424,y,482,height)
            before=self.screen.subsurface(rect).copy() if self.menu_t-self.drop_time<.19 else None
            pg.draw.rect(self.screen,DARK,rect,border_radius=14)
            self.panel(rect,LINE,DARK)
            for j,choice in enumerate(options):
                if key=='resolution':
                    text='%d × %d'%choice
                    current=(draft['width'],draft['height'])
                else:
                    text=MODES[choice][0]
                    current=draft['mode']
                self.button((435,y+8+j*42,460,38),text,('option',key,choice),selected=choice==current)
            if total>1:
                for j,step in enumerate((-1,1)):
                    self.button((435+j*232,rect.bottom-47,226,38),'Trang trước' if j==0 else 'Trang sau',('drop_page',step))
            self.buttons.append((pg.Rect(0,0,960,680),('dismiss',)))
            reveal(self.screen,before,rect,(self.menu_t-self.drop_time)/.19,.01,0)
        if self.display_pending:
            self.buttons=[]
            self.veil.set_alpha(218)
            self.screen.blit(self.veil,(0,0))
            modal=pg.Rect(162,200,636,280)
            before=self.screen.subsurface(modal).copy() if self.menu_t-self.modal_at<.22 else None
            self.panel((172,210,616,260),CYAN)
            self.label('GIỮ THIẾT LẬP MÀN HÌNH?',480,254,CYAN,26,560,True,True)
            seconds=max(0,math.ceil(self.display_pending[1]-time.monotonic()))
            self.label(f'Tự khôi phục sau {seconds} giây',480,311,WHITE,20,546,False,True)
            self.button((201,379,257,52),'Esc   HOÀN TÁC',('revert',),GOLD)
            self.button((490,379,267,52),'Enter   XÁC NHẬN',('accept',),GREEN,True)
            reveal(self.screen,before,modal,(self.menu_t-self.modal_at)/.22,.035,0)

    def label(self,s,x,y,c=WHITE,size=17,width=930,bold=False,center=False):
        image=lettering(str(s),size,bold,tuple(c))
        if image.get_width()>width:
            height=image.get_height()
            fitted=max(10,int(size*width/image.get_width()))
            image=lettering(str(s),fitted,bold,tuple(c))
            if image.get_width()>width:
                image=pg.transform.scale(image,(width,round(image.get_height()*width/image.get_width())))
            y+=(height-image.get_height())//2
        self.screen.blit(image,(round(x-image.get_width()/2 if center else x),round(y)))

    def panel(self,rect,color=LINE,fill=PANEL):
        r=pg.Rect(rect)
        rim=tuple(color[:3])
        base=tuple(fill[:3])
        self.screen.blit(glass(r.w,r.h,base,rim),(r.x-6,r.y-4))

    def button(self,rect,title,action,color=CYAN,selected=False,enabled=True,icon=None):
        r=pg.Rect(rect)
        hover=enabled and r.collidepoint(self.mouse)
        key=(self.overlay or self.state,action,r.x,r.y)
        t=self.motion.value(key,self.menu_t,int(hover))
        press=0.
        if self.pressed and r.collidepoint(self.pressed[1]):
            press=1-abs(2*clamp((self.menu_t-self.pressed[0])/.10)-1)
        zoom=.025*t-.035*press
        r.inflate_ip(round(r.w*zoom),round(r.h*zoom))
        if enabled and action is not None:self.buttons.append((r.copy(),action))
        active=enabled and selected
        base=mix(color,WHITE,.12*t) if active else mix(DARK,color,.04+.15*t if enabled else 0)
        edge=mix(LINE,color,.2+.8*t) if enabled and not active else color if active else LINE
        self.panel(r,edge,base)
        ink=BG if active else mix(WHITE,color,t) if enabled else MUTED
        if color==PINK and not active and enabled:ink=(255,143,189)
        if icon is not None:
            if t>.02 and not active:
                pg.draw.rect(self.screen,CYAN,(r.x+5,r.centery-10,3,20),border_radius=2)
            for j,bits in enumerate(bytes.fromhex(ICONS[icon])):
                for i in range(8):
                    if bits & (128>>i):
                        pg.draw.rect(self.screen,ink,(r.x+18+i*2,r.centery-7+j*2,2,2))
            size=min(22,round(17*self.cfg['scale']/100))
            self.label(title,r.x+51,r.centery-font(size,True).get_height()//2,ink,size,r.w-89,True)
            if active or hover:
                x,y=r.right-25,r.centery
                pg.draw.lines(self.screen,ink,False,[(x-4,y-5),(x+1,y),(x-4,y+5)],2)
        else:
            size=min(r.h-13,21,round(16*self.cfg['scale']/100))
            self.label(title,r.centerx,r.centery-font(size,True).get_height()//2,ink,size,r.w-16,True,True)

    def bar(self,rect,fraction,c,track=LINE):
        r=pg.Rect(rect)
        if track is not None:pg.draw.rect(self.screen,track,r,border_radius=r.h//2)
        r.w=round(r.w*clamp(fraction))
        if r.w:pg.draw.rect(self.screen,c,r,border_radius=r.h//2)

    def toggle(self,key,value,x,y):
        r=pg.Rect(x,y,54,28)
        self.buttons.append((r.inflate(28,16),('toggle',key)))
        t=self.motion.value(('toggle',key),self.menu_t,int(value),.14,int(value))
        pg.draw.rect(self.screen,mix(LINE,CYAN,t),r,border_radius=14)
        pg.draw.circle(self.screen,mix(WHITE,BG,t),(x+14+round(26*t),y+14),10)

    def slider_move(self,x):
        if self.dragging is None:return
        key,left,width=self.dragging
        self.cfg[key]=round(100*clamp((x-left)/width))
        self.volume()

    def slider_end(self):
        if self.dragging is not None:
            self.audio.preview(self.dragging[0])
            self.dragging=None
            self.save_settings()

    def particles(self,center,c,count=10,radius=40,phase=None):
        if not self.cfg['fx']:return
        for i in range(count):
            t=(self.menu_t*.48+i*.618)%1 if phase is None else phase
            p=V(center)+V(radius*t,0).rotate(i*137+self.menu_t*20)
            pg.draw.rect(self.screen,c,(p.x,p.y,3,3))

    def city(self):
        self.screen.fill((19,25,53))
        for y in range(18,390,6):
            pg.draw.line(self.screen,(34,35,71),(0,y),(960,y))
        self.light((710,170),PINK,320)
        pg.draw.circle(self.screen,(197,69,134),(710,166),110)
        for y in range(-109,110):
            dx=int(math.sqrt(12100-y*y))
            pg.draw.line(self.screen,mix((255,161,105),PINK,(y+109)/164),(710-dx,166+y),(710+dx,166+y))
        for y in range(155,278,9):
            pg.draw.line(self.screen,(19,25,53),(580,y),(830,y),2+(y-155)//27)
        for i,layer in enumerate(self.sky):
            self.screen.blit(layer,(-55+int(math.sin(self.menu_t*.18 if self.cfg["fx"] else 0)*(i+1)*12),0))
        pg.draw.rect(self.screen,DARK,(0,534,960,146))
        for x in range(-400,1500,109):
            pg.draw.line(self.screen,LINE,(650+(x-650)*.35,534),(x,680),2)
        for y in (534,543,562,601,669):
            pg.draw.line(self.screen,LINE,(0,y),(960,y),2)
        for x in range(0,960,64):
            pg.draw.rect(self.screen,CYAN if x%3 else PINK,(x,539,43,3))
        if self.cfg['fx']:
            for x,y,s,ph,_ in self.sparks:
                pg.draw.rect(self.screen,CYAN if ph>3 else PINK,(x,(y-self.menu_t*s*.5)%540,3,4))

    def home(self):
        self.city()
        self.screen.blit(wash(),(0,0))
        self.light((721,394),BLUE,245)
        for j in range(3):
            r=157+j*9
            a=j*2.1+(self.menu_t*.21 if self.cfg['fx'] else 0)
            pg.draw.arc(self.screen,CYAN if j==0 else (71,93,142),(721-r,392-r,r*2,r*2),a,a+1.6,2)
        self.draw_sprite_frame(self.ghost_sprites,'Idle',-1,V(722,389),int(self.menu_t*5),6.9,115)
        self.label('G H O S T',720,584,WHITE,15,200,True,True)
        self.label('N E O   C I T Y      /      2 0 7 7',54,26,MUTED,14,bold=True)
        for j,image in enumerate(self.logo):
            x=40-round(460*(1-quint((self.age-.07*j)/.47)))
            y=51+j*69
            self.screen.blit(image,(x,y))
            if self.cfg['flash'] and self.cfg['fx'] and self.menu_t%6<.09:
                self.screen.blit(image,(x+9,y+39),(0,39,430,4))
        for i in range(4):
            x=55+12*i
            pg.draw.polygon(self.screen,PINK,[(x,222),(x+6,208),(x+14,208),(x+8,222)])
        self.label('C U Ộ C   N Ổ I   D Ậ Y',119,203,WHITE,16,bold=True)
        self.button((403,562,174,42),'Hồ sơ Neo City',('records',0))
        self.button((49,562,189,42),'Phòng luyện tập',('lab_start',False),GREEN)
        self.button((248,562,144,42),'Học cách chơi',('lab_start',True),GOLD)
        self.button((772,22,150,38),'MENU ADMIN',('admin',),GOLD)
        for i,title in enumerate(MENU):
            r=pg.Rect(49,245+i*50+(17 if i else 0),395 if not i else 341,59 if not i else 44)
            if self.mouse_moved and r.collidepoint(self.mouse):self.focus=i
            if i==0:
                self.light((198,278),BLUE,154)
                if self.focus==0:pg.draw.line(self.screen,WHITE,(41,255),(41,308),3)
            self.button(r,title,('home',i),PINK if i==5 else CYAN,self.focus==i or i==0,icon=i)
        pg.draw.line(self.screen,LINE,(48,620),(917,620))
        pg.draw.circle(self.screen,GREEN if self.hands.frame else CYAN,(58,644),4)
        self.label(self.hands.status,72,632,WHITE,16,477)
        self.label('Phiên bản 0.2',828,632,MUTED,15,118)

    def scan_cameras(self):
        # Probe only on explicit request. Keep the active device open and skip its index.
        if self.scanner and self.scanner.is_alive():return
        active=self.hands.index if self.hands.frame else None
        def scan():
            found=[]
            try:
                import cv2
                for i in range(8):
                    if self.quit_requested:break
                    if i==active:
                        found.append(i)
                        continue
                    cap=cv2.VideoCapture(i,cv2.CAP_DSHOW if hasattr(cv2,'CAP_DSHOW') and os.name=='nt' else cv2.CAP_ANY)
                    try:
                        if cap.isOpened():found.append(i)
                    finally:
                        cap.release()
                self.camera_ids=found
            except Exception:
                self.camera_ids=[]
        self.scanner=threading.Thread(target=scan,daemon=True)
        self.scanner.start()

    def switch_camera(self,index):
        self.hands.running=False
        self.move_after=time.monotonic()
        self.gestures=GestureReader(self.controls)
        self.pending_cam=index
        if index>=0:self.change('camera',index)

    def poll_camera(self):
        if self.pending_cam is not None and not self.hands.thread.is_alive():
            index=self.pending_cam
            self.pending_cam=None
            self.hands=self.hand_type(index>=0,max(0,index))
            self.select_stick(self.cfg['camera'])
            self.hands.options=self.controls.copy()
            self.gestures=GestureReader(self.controls)

    def webcam(self,rect,data=None,proposal=None):
        # The packed RGB buffer is 480x360. Restore the sensor aspect before drawing.
        with self.hands.lock:
            if data is None:data=self.hands.frame
            aspect=self.hands.aspect
            fresh=data is not None and time.monotonic()-self.hands.last<self.controls['gap']
            point=self.hands.left_point if fresh else None
            speed=self.hands.move.length() if fresh else 0.
        box=pg.Rect(0,0,round(10000*aspect),10000).fit(pg.Rect(rect))
        if data:
            frame=pg.image.frombuffer(data,(480,360),'RGB')
            image=pg.transform.smoothscale(frame,box.size).convert_alpha()
        else:
            image=pg.Surface(box.size,pg.SRCALPHA)
            image.fill(DARK)
        if self.guides or self.stick_cal or (self.training and self.lesson==1):
            draw_stick(image,self.controls,point,proposal)
        image.blit(rounded_mask(box.size),(0,0),special_flags=pg.BLEND_RGBA_MULT)
        self.screen.blit(image,box)
        if box.w>=160:
            self.label(f'{speed:.0%}',box.right-48,box.y+5,GREEN,15,44,True)

    def settings(self):
        if self.stick_cal:
            self.stick_dialog()
            return
        self.label('HIỆU CHỈNH CAMERA' if self.overlay=='setup' else 'CÀI ĐẶT',40,27,CYAN,32,bold=True)
        if self.tab!=4:self.button((752,25,165,40),'Esc  Quay lại',('back',))
        if self.overlay!='setup':
            for j,(i,name) in enumerate(((4,'Màn hình'),(0,'Đồ họa'),(1,'Âm thanh'),(2,'Camera'),(3,'Điều khiển'),(5,'Cử chỉ'))):
                self.button((26,149+j*65,168,51),name,('tab',i),selected=i==self.tab)
        if self.overlay!='setup':
            if self.tab!=3:self.label(('Đồ họa','Âm thanh','Camera','Điều khiển','Màn hình','Cử chỉ')[self.tab],223,88,WHITE,24,bold=True)
            pg.draw.line(self.screen,LINE,(207,136),(207,611))
        if self.overlay=='setup':
            self.draw_sprite_frame(self.ghost_sprites,'Idle',1,V(116,260),2,2.7,33)
            self.label('Tay trái',118,386,CYAN,17,170,True,True)
            self.label('Di chuyển',118,410,MUTED,16,170,False,True)
            self.label('Tay phải',118,454,GOLD,17,170,True,True)
            self.label('Dùng kỹ năng',118,478,MUTED,16,170,False,True)
        if self.tab==4:
            self.display_tab()
        elif self.tab==2:
            self.panel((223,151,320,244),CYAN)
            if self.pending_cam is not None:
                self.label('Đang đổi thiết bị…',258,253)
            elif self.hands.frame:
                self.webcam((231,159,304,228))

            else:
                self.label('Chưa có tín hiệu',308,252,MUTED)
            self.label(self.hands.status,224,411,GREEN if self.hands.frame else GOLD,16,319)
            self.button((224,452,310,42),'HIỆU CHỈNH TAY TRÁI',('stick','start'),CYAN,enabled=self.pending_cam is None)
            self.label('CHỌN CHỈ SỐ CAMERA',565,162,CYAN,19,bold=True)
            scanning=self.scanner and self.scanner.is_alive()
            base=self.cam_page*4
            for j in range(4):
                i=base+j
                self.button((566+j*88,206,78,42),str(i),('camera',i),selected=i==self.cfg['camera'] and self.hands.running,enabled=not scanning)
            self.button((566,259,161,38),'‹ Nhóm trước',('group',-1),enabled=base>0)
            self.button((739,259,169,38),'Nhóm sau ›',('group',1))
            self.button((566,317,342,43),'THỬ LẠI CAMERA',('camera',self.cfg['camera']),enabled=not scanning)
            self.button((566,373,342,43),'TẮT CAMERA  /  DÙNG BÀN PHÍM',('camera',-1),GOLD)
            self.label('Camera trong trận',568,434,WHITE,16)
            self.toggle('preview',self.preview,842,431)
            self.label('Thu nhỏ khung camera',568,475,WHITE,16)
            self.toggle('small_camera',self.cfg['small_camera'],842,472)
            self.label(self.gesture_hint,566,515,GREEN,16,343)
            self.button((224,516,310,40),'Đang quét…' if scanning else 'QUÉT CAMERA 0 – 7',('scan',),
                        enabled=not scanning and self.pending_cam is None and (not self.hands.running or bool(self.hands.frame)))
            if self.camera_ids is not None:
                self.label('Tìm thấy '+', '.join(map(str,self.camera_ids)) if self.camera_ids else 'Chưa tìm thấy camera',229,572,CYAN,16,263)
            self.button((566,553,342,54),'XÁC NHẬN VÀ BẮT ĐẦU' if self.overlay=='setup' else 'XÁC NHẬN',('confirm',),GREEN,True)
        elif self.tab==5:self.controls_view()
        elif self.tab==3:self.stick_view()
        else:
            rows=[('fx','Chuyển động và hiệu ứng chi tiết'),('fps','Hiển thị số khung hình mỗi giây'),
                  ('shake','Rung khi mất máu'),('flash','Hiệu ứng nháy sáng'),('preview','Xem trước hình ảnh camera')]
            if self.tab==1:
                labels=('Tổng','Nhạc nền','Kỹ năng','Vật phẩm','Giao diện','Môi trường','Cảnh báo','Cử chỉ')
                if not self.sounds:self.label('Không tìm thấy thiết bị âm thanh',500,91,GOLD,16,410)
                for j,(key,title) in enumerate(zip(VOLUMES,labels)):
                    y=137+j*50
                    value=self.cfg[key]
                    self.panel((222,y,692,45))
                    self.label(title,236,y+11,WHITE,16,94)
                    self.buttons.append((pg.Rect(320,y+3,421,39),('slider',key,330,400)))
                    c=GOLD if key=='alerts' else CYAN
                    self.bar((330,y+19,400,7),value/100,c)
                    pg.draw.circle(self.screen,WHITE,(330+4*value,y+22),8)
                    self.label(f'{value}%',829,y+10,c,17,100,True,True)
                for j,(key,title) in enumerate((('critical','Nhạc cao trào'),('gesture_audio','Phản hồi cử chỉ'),('mute','Tắt tất cả'))):
                    x=222+j*233
                    self.panel((x,547,225,58))
                    self.label(title,x+11,565,WHITE,15,141)
                    self.toggle(key,self.cfg[key],x+155,562)
                self.label('Kéo rồi thả để nghe thử   ·   Đặt Cảnh báo về 0% để tắt riêng',228,620,MUTED,15,676)
            else:
                for j,(key,title) in enumerate(rows):
                    y=164+j*73
                    self.panel((222,y,689,59))
                    self.label(title,235,y+17,WHITE,17,520)
                    self.toggle(key,self.cfg[key],808,y+15)
        self.label(self.error,45,655,RED)

    def skill_detail(self,i,x,y,w):
        name,tier,cd,damage,gesture,_,desc=SKILLS[i]
        c=COLORS[tier]
        if self.tooltip_id!=i:
            self.tooltip_id=i
            self.tooltip_at=self.menu_t
        age=self.menu_t-self.tooltip_at if self.cfg['fx'] else 1.
        area=pg.Rect(x-7,y-5,w+14,421)
        before=self.screen.subsurface(area).copy() if age<.19 else None
        self.panel((x,y,w,406),c,mix(DARK,c,.055))
        self.light((x+180,y+65),c,93)
        self.draw_skill_icon(i,V(x+72,y+67),c,83)
        phase=age%1.65/1.65 if self.cfg['fx'] else .55
        frame=next(iter(self.enemy_frames.values()))[1+int(phase*6)%3]
        self.screen.blit(resized(frame,(58,58)),(x+210,y+39))
        pg.draw.circle(self.screen,c,(x+211,y+67),max(1,round(47*phase)),1)
        self.blit_art(self.skill_art['effects'].get(name),(x+165+round(75*phase),y+67),round(42+48*math.sin(math.pi*phase)))
        reach=REACH.get(i)
        if reach:self.label(f'Phạm vi {reach}',x+143,y+102,MUTED,13,149)
        self.label(name,x+w//2,y+122,WHITE,23,w-20,True,True)
        status='Đã chọn' if self.state=='loadout' and i in self.selected else 'Đã sở hữu' if i in self.inventory else 'Chưa mở khóa'
        self.label(RARITY_NAMES[tier]+'    ·    '+status,x+w//2,y+153,c,15,w-32,True,True)
        self.label(self.practice_status(i),x+w//2,y+174,GREEN if self.verified(i) else MUTED,14,w-32,False,True)
        self.reward_text(desc,x+20,y+198,w-40)
        self.label(f'Thời gian hồi chiêu   {cd:g} giây',x+20,y+263,WHITE,16,w-40)
        self.label(f'Tiêu hao {ENERGY_COST[i]} năng lượng',x+20,y+287,CYAN,15,w-164)
        if damage:self.label(f'Sát thương {damage:g}',x+w-125,y+287,WHITE,15,111)
        pg.draw.line(self.screen,LINE,(x+19,y+320),(x+w-19,y+320))
        self.label(gesture,x+20,y+330,c,16,w-40)
        self.draw_gesture_steps(i,x+26,y+382,c)
        reveal(self.screen,before,area,age/.19,.025,8)

    def collection(self):
        return sorted((i for i,s in SKILLS.items() if self.rarity in (None,s[1])),key=lambda i:SKILLS[i][1])

    def inventory_view(self,loadout):
        ids=self.inventory if loadout else self.collection()
        if loadout:
            self.scenery(len(TIMES),(0,0,960,680))
            self.draw_sprite_frame(self.nexus_sprites,'Idle',-1,V(480,301),int(self.menu_t*5),4,90)
            self.veil.set_alpha(149)
            self.screen.blit(self.veil,(0,0))
            self.label(f'Máu {math.ceil(self.hp)} / 100     Năng lượng {int(self.energy)} / {MAX_ENERGY}',328,513,CYAN,16,271,True)
        else:
            for j,label in enumerate(('Tất cả',*RARITY_NAMES)):
                tier=j-1 if j else None
                self.button((32+j*114,76,108,35),label,('rarity',tier),COLORS[tier] if j else CYAN,self.rarity==tier)
        self.label('CHUẨN BỊ ĐỐI ĐẦU NEXUS' if loadout else 'KHO KỸ NĂNG',34,26,CYAN,30,bold=True)
        self.button((760,22,170,43),'Esc  Quay lại',('back',))
        if loadout:self.label('↑ ↓ Di chuyển    Space Chọn hoặc bỏ    Enter Xác nhận',35,80,MUTED)
        else:self.label(f'Đã sở hữu {len(self.inventory)} / {len(SKILLS)}',620,82,MUTED)
        index=self.cursor if loadout else self.inspect
        cards=[pg.Rect(32,121+j*34,270,32) if loadout else pg.Rect(32+j%3*191,124+j//3*104,181,94)
               for j in range(len(ids))]
        if self.mouse_moved:
            index=next((j for j,r in enumerate(cards) if r.collidepoint(self.mouse)),index)
        for j,(i,r) in enumerate(zip(ids,cards)):
            active=index==j
            lift=self.motion.value(('pick',i),self.menu_t,int(active))
            r.move_ip(round(5*lift) if loadout else 0,0 if loadout else -round(4*lift))
            self.buttons.append((r,('pick',j)))
            name,tier=SKILLS[i][:2]
            c=COLORS[tier]
            locked=i not in self.inventory
            chosen=loadout and i in self.selected
            self.panel(r,c if active or chosen else LINE,mix(DARK,c,.16 if active or chosen else .04))
            if active or chosen:
                pg.draw.rect(self.screen,c,r,1,border_radius=12)
            if loadout:
                self.draw_skill_icon(i,V(r.x+20,r.y+16),c,26)
                self.label(name,r.x+41,r.y+4,WHITE if active else mix(WHITE,c,.34),16,196)
                if i in self.selected:pg.draw.lines(self.screen,GREEN,False,[(r.right-26,r.y+15),(r.right-20,r.y+21),(r.right-9,r.y+9)],3)
            else:
                self.draw_skill_icon(i,V(r.x+31,r.y+31),c,48)
                if locked:
                    self.veil.set_alpha(160)
                    self.screen.blit(self.veil,(r.x+6,r.y+6),(0,0,50,50))
                    pg.draw.rect(self.screen,MUTED,(r.x+25,r.y+26,12,10),2)
                    pg.draw.rect(self.screen,MUTED,(r.x+27,r.y+20,8,8),2)
                self.label(RARITY_NAMES[tier],r.x+65,r.y+9,mix(c,WHITE,.24),15,109,True)
                self.label('Chưa mở' if locked else 'Đã có',r.x+65,r.y+31,MUTED if locked else GREEN,14)
                self.label(name,r.x+10,r.y+60,WHITE if active or not locked else (197,207,223),16,161,True)
        self.skill_detail(ids[index],618,124,312)
        if loadout:
            self.cursor=index
            full=len(self.selected)==3
            self.label(f'BỘ KỸ NĂNG   {len(self.selected)} / 3',328,125,GOLD,20,bold=True)
            for j in range(3):
                y=169+j*95
                if j<len(self.selected):
                    i=self.selected[j]
                    c=COLORS[SKILLS[i][1]]
                    self.button((320,y,276,78),'',('pick',ids.index(i)),c)
                    self.label(SKILLS[i][0],386,y+26,WHITE,17,196,True)
                    pop=spring((self.menu_t-getattr(self,'pick_time',-1))/.32) if self.cfg['fx'] else 1
                    self.draw_skill_icon(i,V(354,y+38),c,round(32+12*pop))
                    if self.cfg['flash'] and self.menu_t-getattr(self,'pick_time',-1)<.18:
                        pg.draw.rect(self.screen,c,(321,y+73,273,3))
                else:
                    self.panel((320,y,276,78))
                    self.label(f'Ô {j+1}   /   Chưa chọn',352,y+29,MUTED)
            self.label(self.loadout_msg or ('Sẵn sàng' if full else 'Chọn đủ 3 kỹ năng'),321,482,GREEN if full else GOLD,16,275)
            self.button((320,553,610,65),'Bắt đầu Commander Hunt',('key',pg.K_RETURN),PINK,full,full)
        else:
            self.inspect=index
            self.button((618,540,312,45),'LUYỆN TẬP',('practice',ids[index]),CYAN,True)
            self.button((618,593,312,43),'HƯỚNG DẪN CỬ CHỈ',('guide',1))

    def light(self,point,c,r):
        layer=halo(r,tuple(c[:3]))
        self.screen.blit(layer,layer.get_rect(center=point))

    def scenery(self,stage,rect):
        # Render a separate view so a preview cannot move the live camera.
        if stage not in self.scenes:
            view=copy.copy(self)
            view.screen=pg.Surface((960,550))
            view.state='boss' if stage==len(TIMES) else 'play'
            view.stage=stage
            view.cam=V(-480,-275)
            view.draw_map_background()
            self.scenes[stage]=view.screen
        box=pg.Rect(rect)
        image=self.scenes[stage]
        key=stage,box.size
        if key not in self.thumbnails:
            source=box.fit(image.get_rect())
            self.thumbnails[key]=pg.transform.scale(image.subsurface(source),box.size)
        self.screen.blit(self.thumbnails[key],box)

    def journey(self):
        stage=self.stage
        self.scenery(stage,(0,0,960,148))
        self.screen.blit(wash(),(0,0),(0,0,960,148))
        self.light((84,66),GREEN,152)
        t=spring(self.age/.55)
        for radius in (38,45):
            pg.draw.circle(self.screen,GREEN,(83,64),round(radius*t),2)
        pg.draw.lines(self.screen,WHITE,False,[(65,64),(78,77),(102,50)],5)
        self.label('Hoàn thành màn chơi',150,9,WHITE,39,600,True)
        self.label(f'MÀN {stage+1:02}    /    '+self.themes[stage]['name'],153,70,GREEN,18,570,True)
        self.button((729,38,195,46),'Kho kỹ năng',('inventory',),GREEN)
        for j in range(len(TIMES)):
            self.bar((36+j*179,121,170,6),quint((self.age-.06*j)/.5) if j<self.completed else 0,GREEN)
        self.panel((34,163,351,276),LINE,DARK)
        self.label('BÁO CÁO CHIẾN ĐẤU',54,178,GREEN,18,bold=True)
        metrics=[('Sinh tồn',round(self.elapsed),' giây'),('Màn hoàn thành',self.completed,f' / {len(TIMES)}'),
                 ('Máu còn lại',math.ceil(max(self.hp,0)),' / 100'),('Năng lượng',int(self.energy),f' / {MAX_ENERGY}'),
                 ('Quái đã hạ',self.kills-self.before_kills,''),('Neural Core',self.totalcores-self.before_cores,'')]
        for j,(label,value,unit) in enumerate(metrics):
            x,y=55+j%2*162,218+j//2*70
            self.label(label,x,y,MUTED,15)
            self.label(str(round(value*ease((self.age-j*.036)/.59)))+unit,x,y+19,
                       (WHITE,WHITE,GREEN,CYAN,WHITE,GOLD)[j],23,147,True)
        rewards=sorted(self.inventory[self.before_skills:],key=lambda i:-SKILLS[i][1])
        if not rewards:
            self.light((675,285),BLUE,170)
            self.blit_art(self.item_sprites.get('CORE'),(659,259),78)
            self.label('Không có kỹ năng mới trong màn này',659,334,MUTED,18,495,True,True)
        for j,i in enumerate(rewards[:2]):
            name,tier,cd,_,pose,_,desc=SKILLS[i]
            c=COLORS[tier]
            w=521 if len(rewards)==1 else 255
            x=402+j*266
            box=pg.Rect(x,163,w,276)
            area=box.inflate(14,16)
            local=self.age-.09*j
            before=self.screen.subsurface(area).copy() if local<.48 else None
            self.panel(box,c,mix(DARK,c,.13 if not j else .065))
            self.light((x+w//2,232),c,143 if not j else 90)
            self.label('MỚI   /   '+RARITY_NAMES[tier],x+15,172,c,15,w-30,True)
            self.draw_skill_icon(i,V(x+w//2,236),c,78 if not j else 64)
            if tier==3:self.particles((x+w//2,235),GOLD,16,61)
            self.label(name,x+w//2,278,WHITE,21,w-22,True,True)
            self.reward_text(desc,x+14,312,w-28)
            self.label(pose,x+14,376,c,15,w-28,True)
            self.label(f'{ENERGY_COST[i]} năng lượng  ·  Hồi {cd:g} giây',x+14,404,WHITE,15,w-28)
            reveal(self.screen,before,area,local/.48,.09,8)
        self.label(BRIDGES[stage],36,454,WHITE,17,890)
        more=stage+1<len(TIMES)
        for boss,x,enabled,key,c in [(False,34,more,pg.K_n,CYAN),(True,489,stage>=1,pg.K_b,PINK)]:
            r=pg.Rect(x,499,436,149)
            hover=enabled and r.collidepoint(self.mouse)
            col=c if enabled else MUTED
            self.panel(r,col,mix(DARK,c,.24 if hover else .08))
            if enabled:self.buttons.append((r,('key',key)))
            thumb=pg.Rect(x+9,509,112,129)
            self.scenery(len(TIMES) if boss else min(stage+1,len(TIMES)-1),thumb)
            if boss:
                self.draw_sprite_frame(self.nexus_sprites,'Idle',-1,V(thumb.center),int(self.menu_t*5),1.08,21)
            if not enabled:
                self.veil.set_alpha(186)
                self.screen.blit(self.veil,thumb,(0,0,*thumb.size))
                if boss:
                    pg.draw.rect(self.screen,MUTED,(x+56,556,18,22),3,8)
                    pg.draw.rect(self.screen,MUTED,(x+50,567,30,21),0,4)
            self.label('B   Đối đầu NEXUS' if boss else 'N   Tiếp tục hành trình',x+136,511,col,22,286,True)
            if boss:
                lines=['Commander Hunt','Đã mở khóa' if enabled else f'Mở sau màn 2 · {sum(TIMES[:2])} giây','Chọn 3 kỹ năng để chiến đấu']
            elif more:
                n=stage+1
                lines=[self.themes[n]['name'],f'{TIMES[n]} giây  ·  Giới hạn đầu màn {enemy_cap(n,0)} quái',f'Hồi 20 máu và {STAGE_BONUS} năng lượng']
            else:lines=['Đã hoàn thành tất cả khu vực']
            for k,line in enumerate(lines):
                self.label(line,x+136,552+k*26,WHITE if not k else MUTED,15,285,k==0)

    def report(self):
        if self.state=='choice':
            self.journey()
            return
        won=self.state=='win'
        c=GREEN if won else RED
        if won:
            self.city()
            self.screen.blit(wash(),(0,0))
            self.light((686,308),CYAN,280)
            self.draw_sprite_frame(self.nexus_sprites,'Defeat',-1,V(807,442),min(3,int(self.end_t*5)),1.85,44)
            self.draw_sprite_frame(self.ghost_sprites,'Idle',1,V(645,397),int(self.menu_t*6),3.8,48)
            self.particles((676,355),GOLD,28,215)
        else:
            self.light((715,315),PURPLE,345)
            self.draw_sprite_frame(self.ghost_sprites,'Defeat',1,V(715,314),min(3,int(self.end_t*5)),4,63)
            for j in range(17):
                x=560+int((j*89+self.age*120)%290)
                pg.draw.line(self.screen,(113,36,75),(x,155+j*21),(x+73,155+j*21),2)
        self.label('NEO CITY    /    NEXUS ĐÃ NGỪNG HOẠT ĐỘNG' if won else 'NEURAL INTERFACE    /    MẤT KẾT NỐI',42,35,c,17,683,True)
        self.label('Chiến thắng' if won else 'Nhiệm vụ thất bại',38,63,WHITE,51,700,True)
        if not won:self.label(self.failure,42,136,RED,19,650,True)
        stats=[('Màn hoàn thành',self.completed),('Thời gian',round(self.run_time if won else self.elapsed)),('Quái đã hạ',self.kills-(0 if won else self.before_kills)),('Neural Core',self.totalcores-(0 if won else self.before_cores))]
        for j,(title,value) in enumerate(stats):
            x,y=(44+j*138,184) if won else (44,190+j*47)
            self.label(title,x,y,MUTED,16,132)
            self.label(str(round(value*ease(self.age/.68)))+(' giây' if j==1 else ''),x if won else 254,y+24 if won else y-6,c,23,144,True)
        y=302 if won else 378
        self.label('KỸ NĂNG ĐÃ THU THẬP',42,y,GOLD,17,bold=True)
        for j,i in enumerate(self.inventory):
            x,top=44+j%8*61,y+40+j//8*54
            self.draw_skill_icon(i,V(x+21,top+21),COLORS[SKILLS[i][1]],43)
            if pg.Rect(x,top,46,46).collidepoint(self.mouse):self.label(SKILLS[i][0],270,y,WHITE)
        self.panel((31,533,896,40),LINE,DARK)
        self.label(ENDINGS[self.state],44,542,WHITE,16,865)
        for i,label in enumerate(('CHƠI LẠI','VỀ MENU CHÍNH','THOÁT GAME')):
            self.button((40+i*298,590,276,55),label,('end',i),c,i==0)

    def decorate(self,r,stage,c):
        x,y=r.x+9,r.y+15
        if self.cfg['fx']:
            phase=(self.anim_t*.65+(r.x+self.cam.x)*.023)%1
            pg.draw.line(self.screen,mix(c,WHITE,phase),(x,r.y+3),(x+round((r.w-18)*phase),r.y+3),2)
            if stage in (0,2):
                pg.draw.circle(self.screen,mix(BG,c,1-phase),(r.right-9,r.y-round(phase*31)),2+round(phase*3))
        if stage==0:
            pg.draw.rect(self.screen,BG,(x,y,46,30))
            for i in range(3):
                pg.draw.rect(self.screen,c,(x+5,y+5+6*i,31-i*7,3))
                pg.draw.lines(self.screen,DARK,False,[(x+15+i*7,y+30),(x+15+i*7,r.bottom-13),(r.right-6,r.bottom-13+i*3)],3)
        elif stage==1:
            for j in range(y,r.bottom-8,14):
                for i in range(x,r.right-10,13):
                    pg.draw.rect(self.screen,c if (j+i)%4 else PINK,(i,j,8,5))
            pg.draw.rect(self.screen,BG,(x,y,48,20))
            self.label('NEO',x+6,y,c,16)
        elif stage==2:
            for i in range(x,r.right-33,35):
                pg.draw.rect(self.screen,DARK,(i,y,31,32))
                pg.draw.line(self.screen,c,(i+3,y+4),(i+27,y+27),3)
                pg.draw.line(self.screen,c,(i+27,y+4),(i+3,y+27),3)
            for i in range(x,r.right-12,11):
                pg.draw.line(self.screen,GOLD,(i,r.bottom-5),(i+5,r.bottom-11),3)
        elif stage==3:
            for j in range(y,r.bottom-12,12):
                pg.draw.rect(self.screen,BG,(x,j,r.w-18,10))
                for k in range(3):pg.draw.rect(self.screen,c,(x+6+k*8,j+3,4,4))
        else:
            for k in (-6,6):
                pg.draw.line(self.screen,DARK,(r.left,r.centery+k),(r.right,r.centery+k),8)
                pg.draw.line(self.screen,c,(r.left,r.centery+k),(r.right,r.centery+k),2)
            pg.draw.circle(self.screen,BG,r.center,22)
            pg.draw.circle(self.screen,c,r.center,18,3)
            pg.draw.circle(self.screen,PINK if stage==5 else GOLD,r.center,9)

    def lockdown(self):
        center=self.screenpos((0,0))
        r=round(self.r())
        if self.training and self.lesson!=7:return
        if self.p.length()+556<r:return
        self.shade.fill((160,18,48,65))
        if self.cfg['fx']:
            for j in range(32):
                pg.draw.rect(self.shade,(242,57,86,80),((j*157+int(self.anim_t*24))%960,j*18,45,2))
        pg.draw.circle(self.shade,(0,0,0,0),center,r)
        self.screen.blit(self.shade,(0,0))
        pg.draw.circle(self.screen,GREEN if self.training else RED,center,r,4)
        for j in range(40):
            a=j*9+self.anim_t*8
            p=center+V(r,0).rotate(a)
            if -90<p.x<1050 and -90<p.y<640:
                pg.draw.line(self.screen,PINK,p,center+V(r,0).rotate(a+2),6)

    def boss_warning(self):
        phase=1 if self.boss_hp>540 else 2 if self.boss_hp>270 else 3
        if phase!=self.phase:
            self.phase=phase
            self.phase_at=self.elapsed
        pos=self.screenpos(self.boss_p)
        if self.cfg['flash'] and self.elapsed-self.phase_at<.45:
            pg.draw.circle(self.screen,PINK,pos,round(60+340*(self.elapsed-self.phase_at)),2)
        if self.boss_fire<=.55 and not self.freeze:
            delay=self.boss_fire/(.45 if self.disrupt else 1)
            count=5+phase*3
            for j in range(count):
                ray=V(1,0).rotate_rad(j*math.tau/count+(self.elapsed+delay)*.3)
                for d in range(48,480,36):
                    pg.draw.line(self.screen,(154,54,89),pos+ray*d,pos+ray*(d+16),2)

    def hud(self):
        self.screen.set_clip((0,0,960,550))
        self.draw_world()
        self.screen.set_clip(None)
        if self.hp<26:pg.draw.rect(self.screen,RED,(0,0,960,550),3)
        zoom=self.cfg['scale']/100
        avatar=round(42*zoom)
        health_x=avatar+28
        self.panel((10,10,health_x+193,100),CYAN if self.hp>=26 else RED,DARK)
        self.light((16+avatar//2,53),CYAN,avatar//2+8)
        self.draw_sprite_frame(self.ghost_sprites,'Idle',1,V(16+avatar/2,50),0,min(1.12,.84*zoom),0)
        self.label(f'GHOST · Máu {math.ceil(max(0,self.hp))}/100',health_x,20,WHITE,round(16*zoom),169,True)
        hp_box=(health_x,50,166,round(9*zoom))
        self.bar(hp_box,self.trailing/100,GOLD)
        shown=self.motion.value('health',self.menu_t,self.hp,.14,self.hp)
        self.bar(hp_box,shown/100,RED if self.hp<26 else GREEN,None)
        for k in range(1,10):
            x=health_x+round(16.6*k)
            pg.draw.line(self.screen,DARK,(x,50),(x,49+hp_box[3]))
        charge=self.energy  # Fractional gameplay value already advances with dt.
        shine=1-ease((self.elapsed-self.energy_flash)/.8)
        low=not self.admin_energy and self.energy<20
        self.label('Năng lượng không giới hạn' if (self.training or self.admin_energy) else f'Năng lượng: {math.floor(self.energy+1e-9)} / {MAX_ENERGY}',health_x,64,
                   GOLD if low else CYAN,16,180,True)
        meter=pg.Rect(health_x,91,166,9)
        self.bar(meter,charge/MAX_ENERGY,mix(CYAN,WHITE,shine))
        if shine and self.cfg['fx']:
            pg.draw.rect(self.screen,mix(LINE,CYAN,shine),meter.inflate(6,6),1,border_radius=7)
        fill=round(meter.w*charge/MAX_ENERGY)
        for dx in range(13,fill-6,25):
            pg.draw.line(self.screen,(111,232,253),(meter.x+dx,98),(meter.x+dx+5,92),2)
        if self.elapsed-self.energy_warning<1.15:
            self.label('KHÔNG ĐỦ NĂNG LƯỢNG',480,111,GOLD,18,355,True,True)
        elif low:
            self.label('Năng lượng thấp',480,111,GOLD,16,335,True,True)
        if self.elapsed-self.energy_flash<1.45:
            self.label(self.energy_message,480,415,CYAN,17,660,True,True)
        self.draw_buff_hud()
        self.minimap()
        boss=self.state=='boss'
        self.panel((298,9,364,68),PINK if boss else LINE,(37,13,42) if boss else DARK)
        note=''
        if self.training:self.lab_hud()
        elif self.state=='play':
            total=TIMES[self.stage]
            left=math.ceil(total-self.elapsed)
            remaining=total-self.elapsed
            warning=warning_seconds(self.stage)
            color=mix(mix(CYAN,GOLD,2-remaining/warning),RED,(warning-remaining)/(.6*warning))
            self.label('SINH TỒN',316,19,MUTED,13,87,True)
            self.label(f'MÀN {self.stage+1:02}',578,19,MUTED,13,70,True)
            self.label(f'{left//60:02}:{left%60:02}',480,6,color,min(30,round(28*zoom)),110,True,True)
            self.label(self.themes[self.stage]['name'],480,43,WHITE,13,314,True,True)
            self.bar((321,64,318,4),self.elapsed/total,color)
            if self.p.length()>self.r():
                note='VÒNG BO THU HẸP   /   TRỞ VỀ VÙNG AN TOÀN'
                self.arrow(V(),RED,'AN TOÀN')
            if self.core:
                self.arrow(self.core[0],self.core_color(),f'LÕI KỸ NĂNG {core_seconds(self.core[1])} GIÂY')
        else:
            self.label(f'NEXUS   /   Pha {self.phase}',312,11,PINK,22,181,True)
            self.label(f'Máu {math.ceil(self.boss_hp)} / {int(self.boss_max)}',507,18,WHITE,16,143)
            self.bar((310,48,339,15),self.motion.value('boss',self.menu_t,self.boss_hp,.12,self.boss_hp)/self.boss_max,PINK)
            for ratio in (.30,.60):
                x=310+round(ratio*339)
                pg.draw.line(self.screen,DARK,(x,48),(x,63),3)
            self.arrow(self.boss_p,PINK,'NEXUS')
            if self.elapsed<1.8:note='PHÁT HIỆN NEXUS   /   BẮT ĐẦU TRẬN ĐẤU'
            elif self.elapsed-self.phase_at<1.1:note=f'NEXUS   /   GIAI ĐOẠN {self.phase}'
            elif self.boss_fire<.55 and not self.freeze:note='CẢNH BÁO   /   ĐẠN TỎA TRÒN'
        if note:
            self.panel((300,141,360,34),PINK,(49,11,32))
            self.label(note,480,146,WHITE,16,345,True,True)
        if self.elapsed-self.cast_time<.48:
            self.label(self.cast_name,480,451,CYAN,16,410,True,True)
        if self.notice_t>0:
            self.label(self.notice,480,502,GOLD,17,590,True,True)
        pg.draw.rect(self.screen,BG,(0,550,960,130))
        for j,i in enumerate(self.slots):
            x=8+194*j
            name,tier=SKILLS[i][:2]
            c=COLORS[tier]
            remain=self.cd[i]
            needed=ENERGY_COST[i]
            short=not self.admin_energy and self.energy+1e-9<needed
            flash=1-ease((self.elapsed-self.flash_at.get(i,-1))/.26) if self.cfg['flash'] else 0
            self.panel((x,555,187,96),mix(c,WHITE,flash),mix(PANEL,c,.08+.24*flash))
            pg.draw.line(self.screen,c,(x+7,556),(x+62,556),2)
            icon=min(47,round(36*zoom+flash*5))
            self.draw_skill_icon(i,V(x+29,603),c,icon)
            if short:
                self.veil.set_alpha(180)
                self.screen.blit(self.veil,(x+2,557),(0,0,183,87))
            if remain:
                self.veil.set_alpha(172)
                covered=math.ceil(icon*clamp(remain/self.cd_max[i]))
                self.screen.blit(self.veil,(x+29-icon//2,603-icon//2),(0,0,icon,covered))
            self.label(f'{j+1}  {name}',x+8,559,MUTED if short else c,min(19,round(16*zoom)),171,True)
            self.draw_gesture_steps(i,x+54,596,c)
            self.label(f'Trong trận: {needed} NL · Tập miễn phí' if self.training else 'Năng lượng vô hạn' if self.admin_energy else f'{needed} năng lượng  ·  Hồi {SKILLS[i][2]:g} giây',x+8,628,CYAN if not short else GOLD,13,172)
            status=f'Còn {math.ceil(remain*100-1e-9)/100:g} giây' if remain else 'Sẵn sàng sử dụng'
            if short and not remain:status=f'Cần {needed} năng lượng'
            self.label(status,x+54,609,GOLD if short else WHITE if remain else GREEN,14,126)
            self.bar((x+7,647,173,3),1-remain/self.cd_max[i],LINE if short else c)
        group=f'Tab  Nhóm {self.skill_page+1}/{(len(self.inventory)+3)//4}' if self.state=='play' else 'ĐỐI ĐẦU NEXUS'
        hint='' if self.training else '  ·  I  Kho'
        self.label(f'{group}  ·  P  Tạm dừng  ·  C  Camera{hint}',12,651,MUTED,15,370)
        if self.gesture_hint and self.feedback and not (self.hands.running or self.training):
            self.label(self.gesture_hint,392,651,GREEN if self.gesture_hint.startswith('Đã') else GOLD,15,377,True)
        with self.hands.lock:
            frame,status=self.hands.frame,self.hands.status
        if (self.preview or self.training and self.lesson==1) and frame:
            small=self.cfg['small_camera'] and not (self.training and self.lesson==1)
            width=64 if small else 100
            self.panel((788,554,166,123),CYAN,DARK)
            pg.draw.circle(self.screen,GREEN,(799,568),4)
            speed=self.hands.move.length() if time.monotonic()-self.hands.last<self.controls['gap'] else 0
            self.label(f'Di chuyển   ·   {speed:.0%}',810,557,WHITE,14,140,True)
            self.webcam((870-width//2,577,width,width*3//4),frame)
            status=status.replace('Webcam: ','')
            self.label(status,871,652,MUTED,13,156,False,True)
            if not self.paused:
                self.buttons.append((pg.Rect(788,554,166,123),('toggle','small_camera')))
            if small:self.label('Nhấn để mở rộng',871,629,CYAN,13,151,False,True)
        else:
            self.label('Số quái đã tiêu diệt',789,559,MUTED,15,161)
            self.label(self.kills,789,582,WHITE,18)
            self.label('Neural Core',789,608,MUTED,15)
            self.label(self.totalcores,789,628,GOLD,18)
        self.feedback_view()
        if self.paused:
            self.veil.set_alpha(197)
            self.screen.blit(self.veil,(0,0))
            area=pg.Rect(250,90,460,490)
            before=self.screen.subsurface(area).copy() if self.age<.22 else None
            self.buttons=[]
            self.panel((261,101,438,468),LINE,DARK)
            self.label('TẠM DỪNG',480,141,CYAN,32,360,True,True)
            for j,title in enumerate(PAUSE):
                self.button((310,212+j*62,340,47),title,('pause',j),PINK if j==4 else CYAN,j==0)
            self.button((310,518,340,36),'MENU ADMIN · F4',('admin',),GOLD)

            reveal(self.screen,before,area,self.age/.22,.04,0)

    def pause_toggle(self):
        if self.training:self.trial_start=None
        self.paused=not self.paused
        self.gestures=GestureReader(self.controls)
        self.move_after=time.monotonic()
        with self.hands.lock:
            self.hands.move=V()
        self.gesture_hint=''

    def admin_action(self,op,arg=None):
        if op=='admin':
            self.overlay='admin'
        elif op=='admin_stage':
            idx=max(0,min(len(TIMES)-1,arg))
            self.training=False
            self.sandbox=False
            self.verification=None
            self.received=None
            self.wheel_result=None
            self.stage=idx
            self.completed=idx
            self.hp=100.
            self.energy=float(MAX_ENERGY)
            self.energy_stage=(idx,False)
            self.overlay=None
            self.paused=False
            self.show_skill_page()
            self.start_map(False)
            self.resume_input()
            self.message(f'Admin: Đã vào Màn {idx+1}')
        elif op=='admin_boss':
            self.training=False
            self.sandbox=False
            self.verification=None
            self.received=None
            self.wheel_result=None
            self.stage=len(TIMES)-1
            self.completed=max(self.completed,2)
            self.hp=100.
            self.energy=float(MAX_ENERGY)
            self.overlay=None
            self.paused=False
            if arg:
                self.show_skill_page()
                if not self.slots:self.slots=self.inventory[:3]
                elif len(self.slots)>3:self.slots=self.slots[:3]
                self.energy_stage=(self.stage,True)
                self.start_map(True)
                self.resume_input()
                self.message('Admin: Đối đầu NEXUS')
            else:
                for k in range(3):
                    if len(self.inventory)<3 and k not in self.inventory:
                        self.inventory.append(k)
                self.show_skill_page()
                self.state='loadout'
                self.selected=[s for s in self.slots[:3] if s in self.inventory]
                self.cursor=0
                self.loadout_msg=''
        elif op=='admin_skill':
            if arg not in SKILLS:return
            if arg not in self.inventory:
                self.inventory.append(arg)
                self.skill_page=(len(self.inventory)-1)//4
                self.show_skill_page()
            elif len(self.inventory)>1:
                self.inventory.remove(arg)
                pages=max(1,(len(self.inventory)+3)//4)
                self.skill_page=min(self.skill_page,pages-1)
                self.show_skill_page()
            if self.state=='boss':self.slots=self.slots[:3]
        elif op=='admin_all':
            if arg:
                for idx in SKILLS:
                    if idx not in self.inventory:self.inventory.append(idx)
            else:
                self.inventory=[0]
                self.skill_page=0
            self.show_skill_page()
            if self.state=='boss':self.slots=self.slots[:3]
        elif op=='admin_page':
            pages=max(1,(len(self.inventory)+3)//4)
            self.skill_page=(self.skill_page+1)%pages
            self.show_skill_page()
            if self.state=='boss':self.slots=self.slots[:3]
        elif op=='admin_heal':
            self.hp=100.
            self.trailing=100.
            self.energy=float(MAX_ENERGY)
            self.cd=[0.]*TIMER_SLOTS
            self.message('Admin: Đã hồi đầy Máu & Năng lượng')
        elif op=='admin_armor':
            self.admin_armor=(not self.admin_armor) if arg is None else bool(arg)
            self.shield=max(self.shield,3.) if self.admin_armor else 0.
            self.message('Admin: Bật Bất tử Giáp' if self.admin_armor else 'Admin: Tắt Bất tử Giáp')
        elif op=='admin_energy':
            self.admin_energy=(not self.admin_energy) if arg is None else bool(arg)
            if self.admin_energy:
                self.energy=float(MAX_ENERGY)
                self.energy_delay=0.
                self.energy_warning=-10.
            self.message('Admin: Bật Bất tử Năng lượng' if self.admin_energy else 'Admin: Tắt Bất tử Năng lượng')

    def admin_view(self):
        self.label('MENU ADMIN   /   CHỌN MÀN & KỸ NĂNG TÙY THÍCH',32,20,GOLD,27,705,True)
        self.button((760,18,170,42),'Esc  Quay lại',('back',))
        self.panel((28,74,324,580),CYAN,DARK)
        self.label('CHỌN MÀN CHƠI',44,88,CYAN,18,292,True)
        for j in range(len(TIMES)):
            y=114+j*42
            active=not self.training and self.state=='play' and self.stage==j
            self.button((42,y,296,37),f'Màn {j+1}: {self.themes[j]["name"]}',('admin_stage',j),CYAN,active)
        self.button((42,327,296,40),'ĐẤU TRÙM NEXUS (NGAY)',('admin_boss',True),PINK,not self.training and self.state=='boss')
        self.button((42,373,296,36),'Chọn 3 chiêu đấu NEXUS',('admin_boss',False),PURPLE)
        self.label('THAO TÁC NHANH',44,422,GOLD,16,292,True)
        self.button((42,450,296,35),f'Mở tất cả {len(SKILLS)} kỹ năng',('admin_all',True),GREEN)
        self.button((42,490,296,35),'Chỉ giữ Energy Blast',('admin_all',False),MUTED)
        self.button((42,530,296,35),'Hồi đầy Máu & Năng lượng',('admin_heal',),CYAN)
        self.button((42,570,296,35),f'Bất tử Giáp: {"BẬT" if self.admin_armor else "TẮT"}',('admin_armor',),GOLD,self.admin_armor)
        self.button((42,610,296,35),f'Bất tử Năng lượng: {"BẬT" if self.admin_energy else "TẮT"}',('admin_energy',),CYAN,self.admin_energy)
        self.panel((366,74,566,580),CYAN,DARK)
        self.label(f'LẤY KỸ NĂNG TÙY THÍCH  ({len(self.inventory)} / {len(SKILLS)})',382,88,CYAN,18,365,True)
        self.label('Nhấp kỹ năng để lấy hoặc bỏ',725,90,MUTED,14,195)
        for pos,(i,skill) in enumerate(SKILLS.items()):
            col,row=pos%3,pos//3
            rx,ry,rw,rh=380+col*181,124+row*90,173,82
            owned=i in self.inventory
            equipped=i in self.slots
            c=COLORS[skill[1]]
            self.panel((rx,ry,rw,rh),c if owned else LINE,mix(DARK,c,.18 if owned else .03))
            if owned:pg.draw.rect(self.screen,c,(rx,ry,rw,rh),1,border_radius=8)
            self.buttons.append((pg.Rect(rx,ry,rw,rh),('admin_skill',i)))
            self.draw_skill_icon(i,V(rx+25,ry+28),c,36)
            badge=f'Ô {self.slots.index(i)+1}' if equipped else 'ĐÃ CÓ' if owned else 'CHƯA CÓ'
            bcol=CYAN if equipped else GREEN if owned else MUTED
            self.label(badge,rx+50,ry+8,bcol,13,115,True)
            self.label(RARITY_NAMES[skill[1]],rx+50,ry+27,mix(c,WHITE,.25),13,115)
            self.label(skill[0],rx+10,ry+53,WHITE if owned else MUTED,15,153,True)
        slots_txt='  ·  '.join(f'{k+1}: {SKILLS[s][0]}' for k,s in enumerate(self.slots))
        self.label(f'Ô phím: {slots_txt}',382,584,CYAN,14,534,True)
        pages=max(1,(len(self.inventory)+3)//4)
        self.label('Có thể đổi trang ô phím 1–4 hoặc dùng cử chỉ mọi chiêu đã lấy.',382,614,MUTED,14,395)
        if pages>1:
            self.button((784,606,134,36),f'Đổi nhóm {self.skill_page+1}/{pages}',('admin_page',),CYAN)

    def back(self):
        if self.training and not self.overlay:self.leave_lab();return
        if self.overlay=='guide':
            self.overlay=self.return_to
            self.return_to=None
        elif self.overlay:
            inventory=self.overlay in ('inventory','admin')
            self.overlay=None
            if self.verification:self.reset_input()
            elif inventory and self.state in ('play','boss'):self.resume_input()
        elif self.state=='loadout':self.state='choice'
        elif self.state in ('play','boss'):self.pause_toggle()
        elif self.state=='menu':self.quit_requested=True
        elif self.state in ('story','guide','win','lose'):self.reset()

    def action(self,action):
        if self.display_pending and action[0] not in ('accept','revert'):return
        if self.dropdown and action[0] not in ('option','drop_page','dismiss'):return
        if self.dragging:self.slider_end()
        self.audio.play('interface/click',.05)
        op,*args=action
        i=args[0] if args else None
        if self.state==SKILL_RECEIVED:
            if op in ('reward','skip_reward'):self.choose_training(op=='reward')
            return
        if self.state==SKILL_VERIFICATION and not self.overlay:
            if op=='check':self.check_action(i)
            return
        if op=='stick':self.stick_action(*args)
        elif op in ('admin','admin_stage','admin_boss','admin_skill','admin_all','admin_page','admin_heal','admin_armor','admin_energy'):self.admin_action(op,i)
        elif op=='practice' and self.overlay=='inventory':self.begin_check(i,'practice')
        elif op=='records':self.record_tab=i;self.overlay='records'
        elif op=='lab_start':self.enter_lab(i)
        elif op=='lab':self.lab_action(*args)
        elif op in ('preset','auto','feedback','debug','calibrate','sample','control','control_reset'):self.control_action(op,args)
        elif op=='rarity':self.rarity=i;self.inspect=0
        elif op=='key':self.key(i)
        elif op=='home':
            if i==0:
                self.begin_story()
                if self.camera_enabled:self.tab=2;self.overlay='setup'
                elif self.directory and not self.book.get('tutorial'):self.enter_lab(True,True)
            elif i in (1,3):self.action(('guide',0 if i==1 else 4))
            elif i==2:self.overlay='inventory';self.inspect=0
            elif i==4:self.overlay='settings';self.tab=0
            else:self.quit_requested=True
        elif op=='guide':
            self.return_to=self.overlay
            self.overlay='guide'
            self.guide_page=i
            self.gestures=GestureReader(self.controls)
            self.gesture_hint=''
        elif op=='pause':
            if self.training and i>=3:
                if i==4:self.leave_lab()
                else:self.enter_lab(self.lesson is not None,self.after_lesson)
            elif i==0:self.pause_toggle()
            elif i==1:self.action(('guide',1))
            elif i==2:self.tab=0;self.overlay='settings'
            else:
                self.reset()
                if i==3:self.begin_story()
        elif op=='end':
            if i==2:self.quit_requested=True
            else:
                self.reset()
                if i==0:self.begin_story()
        elif op=='inventory':self.overlay='inventory';self.inspect=0
        elif op=='pick':
            if self.overlay=='inventory':self.inspect=i
            else:self.cursor=i;self.key(pg.K_SPACE)
        elif op=='dropdown':
            self.buttons=[]
            self.dropdown=i
            self.drop_time=self.menu_t
            self.drop_page=0
            if i=='resolution':
                size=self.display_draft['width'],self.display_draft['height']
                self.drop_page=self.size_choices(self.display_draft['mode']).index(size)//8
        elif op=='dismiss':self.dropdown=None;self.buttons=[]
        elif op=='drop_page':self.drop_page+=i
        elif op in ('segment','option'):
            self.buttons=[]
            self.dropdown=None
            if i=='resolution':self.display_draft['width'],self.display_draft['height']=args[1]
            else:
                self.display_draft[i]=args[1]
                if i=='mode':self.display_step('mode',0)
        elif op=='slider':
            self.dragging=tuple(args)
            self.slider_move(self.pressed[1][0] if self.pressed else self.mouse[0])
        elif op=='toggle':self.change(i,not self.cfg[i])
        elif op=='adjust':
            self.change(i,min(100,max(0,self.cfg[i]+args[1]*10)))
        elif op=='tab':
            self.cal_step=None
            self.buttons=[]
            self.tab=i
            self.sync_display()
        elif op=='screen_step':self.display_step(*args)
        elif op=='defaults':
            self.display_draft={k:DEFAULT[k] for k in DISPLAY_KEYS}
            self.display_draft.update(width=self.auto_size[0],height=self.auto_size[1])
        elif op=='apply':self.apply_display()
        elif op in ('accept','revert'):self.finish_display(op=='accept')
        elif op=='camera':self.switch_camera(i)
        elif op=='scan':self.scan_cameras()
        elif op=='group':self.cam_page=max(0,self.cam_page+i)
        elif op=='confirm':
            setup=self.overlay=='setup'
            self.overlay=None
            if self.verification:self.reset_input()
            if setup and self.directory and not self.book.get('tutorial'):self.enter_lab(True,True)
        elif op=='back':
            self.cal_step=None
            if self.overlay=='setup':self.state='menu'
            self.back()
        elif op=='page':self.guide_page=i
        elif op=='story':self.advance_story()
        elif op=='skip':self.advance_story(True)


    def key(self,k):
        if self.stick_cal:
            if k in (pg.K_ESCAPE,pg.K_BACKSPACE):self.stick_action('cancel')
            elif k==pg.K_RETURN:self.stick_action('save')
            return
        if self.state=='wheel':self.settle_core()
        if self.state==SKILL_RECEIVED:
            if k in (pg.K_TAB,pg.K_ESCAPE):self.choose_training(False)
            elif k==pg.K_RETURN:self.choose_training(True)
            return
        if self.state==SKILL_VERIFICATION and not self.overlay:
            if k in (pg.K_ESCAPE,pg.K_TAB):self.finish_check(skip=True)
            elif k==pg.K_RETURN:self.finish_check()
            return
        if self.training and not self.overlay:
            if self.paused and k==pg.K_ESCAPE:self.pause_toggle();return
            if k==pg.K_ESCAPE:self.leave_lab();return
            if self.lesson==9 and k==pg.K_RETURN:self.lab_action('complete');return
            if self.lesson is None and not self.paused:
                if k in (pg.K_LEFTBRACKET,pg.K_RIGHTBRACKET):
                    pos=SKILL_IDS.index(self.practice_id)+(1 if k==pg.K_RIGHTBRACKET else -1)
                    self.lab_action('select',SKILL_IDS[pos%len(SKILL_IDS)])
                    return
                if k in (pg.K_t,pg.K_r):
                    self.lab_action('measure' if k==pg.K_t else 'reset')
                    return
        if k in (pg.K_F2,pg.K_F3):
            self.control_action('debug' if k==pg.K_F3 else 'feedback',[])
            return
        if k==pg.K_F4 and not self.dropdown and not self.display_pending and not self.stick_cal:
            if self.overlay=='admin':self.back()
            elif self.state in ('menu','play','boss','choice'):self.action(('admin',))
            return
        if self.state=='story' and not self.overlay and k in (pg.K_s,pg.K_ESCAPE):
            self.advance_story(True)
            return
        if self.dropdown:
            if k in (pg.K_ESCAPE,pg.K_BACKSPACE):self.dropdown=None
            return
        if self.display_pending:
            if k in (pg.K_ESCAPE,pg.K_RETURN):self.finish_display(k==pg.K_RETURN)
            return
        if k in (pg.K_ESCAPE,pg.K_BACKSPACE):
            if k==pg.K_BACKSPACE and self.state=='menu' and not self.overlay:return
            self.action(('back',))
        elif self.overlay=='guide':
            if k in (pg.K_RIGHT,pg.K_RETURN,pg.K_LEFT):
                self.guide_page=max(0,min(self.pages-1,self.guide_page+(-1 if k==pg.K_LEFT else 1)))
        elif self.overlay:
            if self.overlay=='setup' and k==pg.K_RETURN:self.action(('confirm',))
            elif self.overlay=='inventory':
                if k==pg.K_i:self.back();return
                if k==pg.K_RETURN:self.action(('practice',self.collection()[self.inspect]));return
                self.inspect=(self.inspect+{pg.K_UP:-3,pg.K_DOWN:3,pg.K_LEFT:-1,pg.K_RIGHT:1}.get(k,0))%len(self.collection())
        elif self.state=='menu':
            if k==pg.K_RETURN:self.action(('home',self.focus))
            elif k==pg.K_t:self.enter_lab()
            elif k==pg.K_g:self.enter_lab(True)
            elif k==pg.K_j:self.action(('records',0))
            elif k==pg.K_h:self.action(('guide',0))
            elif k in (pg.K_UP,pg.K_DOWN):self.focus=(self.focus+(-1 if k==pg.K_UP else 1))%len(MENU)
        elif self.state=='story' and k in (pg.K_RETURN,pg.K_SPACE):self.advance_story()
        elif self.state in ('play','boss'):
            if k==pg.K_p:self.pause_toggle()
            elif k==pg.K_i and not self.training and not self.paused:self.action(('inventory',))
            elif k==pg.K_c:self.change('preview',not self.preview)
            elif not self.paused and self.state=='play' and k==pg.K_TAB:
                self.skill_page=(self.skill_page+1)%((len(self.inventory)+3)//4)
                self.show_skill_page()
        elif self.state=='choice':
            if k==pg.K_n and self.stage<len(TIMES)-1:
                self.stage+=1
                self.hp=min(100,self.hp+20)
                self.begin_story()
            elif k==pg.K_b and self.stage>=1:
                self.state='loadout'
                self.selected=[]
                self.cursor=0
                self.loadout_msg=''
        elif self.state=='loadout':
            if k in (pg.K_UP,pg.K_DOWN):
                self.cursor=(self.cursor+(-1 if k==pg.K_UP else 1))%len(self.inventory)
            elif k==pg.K_SPACE:
                i=self.inventory[self.cursor]
                self.pick_time=self.menu_t
                self.loadout_msg=''
                if i in self.selected:self.selected.remove(i);self.audio.play('interface/deselect')
                elif len(self.selected)<3:self.selected.append(i);self.audio.play('interface/select')
                else:self.loadout_msg='Chỉ được chọn tối đa 3 kỹ năng!'
            elif k==pg.K_RETURN:
                if len(self.selected)==3:
                    self.slots=self.selected.copy()
                    self.begin_story(True)
                else:self.loadout_msg='Cần chọn đủ 3 kỹ năng!'
        elif self.state in ('win','lose') and k==pg.K_r:self.reset()

    def draw(self):
        if self.state=='wheel':self.settle_core()
        self.buttons=[]
        mouse=self.logical_mouse(pg.mouse.get_pos())
        self.mouse_moved=mouse!=self.mouse
        self.mouse=mouse
        view=self.overlay or self.state
        mode=(view,self.paused)
        if mode!=self.previous:
            self.outgoing=self.screen.copy() if self.previous and self.cfg['fx'] else None
            self.previous=mode
            self.transition=self.menu_t
            self.motion=Motion()
            self.dropdown=None
            self.tooltip_id=None
            self.slider_end()
        self.age=self.menu_t-self.transition if self.cfg['fx'] else 1.
        tint=RED if view=='lose' else GREEN if view=='choice' else PURPLE if view in ('wheel','loadout') else CYAN
        if view not in ('play','boss','menu','story','win'):
            self.screen.blit(backdrop(tuple(tint)),(0,0))
            if self.cfg['fx']:
                for x,y,s,ph,_ in self.sparks[:18]:
                    pg.draw.line(self.screen,mix(BG,tint,.33),(x,(y-self.menu_t*s*.32)%680),(x+3,(y-self.menu_t*s*.32)%680))
        elif view in ('play','boss'):
            self.screen.fill(BG)
        if view in ('settings','setup'):self.settings()
        elif view=='admin':self.admin_view()
        elif view=='records':self.records_view()
        elif view=='results':self.results_view()
        elif view=='menu':self.home()
        elif view=='story':self.draw_lobby()
        elif view=='guide':self.draw_guide()
        elif view==SKILL_VERIFICATION:self.draw_check()
        elif view==SKILL_RECEIVED and self.wheel_result is None:self.draw_received()
        elif view in ('wheel',SKILL_RECEIVED):self.draw_core_wheel()
        elif view in ('play','boss'):self.hud()
        elif view in ('inventory','loadout'):self.inventory_view(view=='loadout')
        else:self.report()
        if self.outgoing:
            t=in_out(self.age/.28)
            if t>=1:self.outgoing=None
            else:
                self.outgoing.set_alpha(round(215*(1-t)))
                self.screen.blit(self.outgoing,(-round(22*t),0))
        if self.cfg['fps']:
            self.label(f'{self.clock.get_fps():.0f} khung hình mỗi giây',480,
                       79 if view in ('play','boss') else 1,GREEN,14,207,False,True)
        self.soundtrack()
        hover=next((a for rect,a in self.buttons if rect.collidepoint(mouse)),None)
        if self.mouse_moved and hover and hover!=self.audio.hover:self.audio.play('interface/hover',.075)
        self.audio.hover=hover
        self.present()

