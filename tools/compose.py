"""Offline score for Neo City. Render with python -m tools.compose (NumPy + SoundFile)."""
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT=Path(__file__).resolve().parents[1]/'assets'/'audio'
R=24000
TAU=2*np.pi
# BPM, MIDI tonic, chord roots, melodic cells (hex semitones), kick mask, timbre
SCORE={
 'lobby':(88,38,[0,-4,3,-2],'7..c.a..573...a.',0x8082,'glass'),
 'training':(78,41,[0,5,-2,3],'3.7...a.5..7....',0x8210,'soft'),
 'story':(68,33,[0,3,5,-4],'c.....7...a...3.',0x8000,'veil'),
 'map_01_normal':(96,36,[0,-2,0,-5],'0..7..3.2...7.a.',0x8820,'machine'),
 'map_01_critical':(116,36,[0,3,-5,-2],'c.7.03.7a.73.2.5',0x8a8a,'machine'),
 'map_02_normal':(109,40,[0,3,-2,5],'..37.a.7..c..a7.',0x9290,'glass'),
 'map_02_critical':(126,40,[0,-2,3,7],'7c.7a.35.7a.c.73',0x888a,'saw'),
 'map_03_normal':(122,34,[0,1,0,-2],'0.0..7.01..0..6.',0x8888,'steel'),
 'map_03_critical':(138,34,[0,-2,1,6],'0.7.06.7c01.7.06',0xa8aa,'steel'),
 'map_04_normal':(112,37,[0,5,1,-2],'3..1.7..c.76..0.',0x8621,'glitch'),
 'map_04_critical':(141,37,[0,1,-2,3],'cc.17.661.a7.c30',0x94ca,'glitch'),
 'map_05_normal':(128,32,[0,7,-4,-2],'0.7.0.a.3.7.c.7.',0x8889,'reactor'),
 'map_05_critical':(150,32,[0,1,3,-2],'0c77.a771c.70673',0xaaaa,'reactor'),
 'boss_phase_01':(98,33,[0,0,1,-2],'0...7.6.0..3.1..',0xc888,'iron'),
 'boss_phase_02':(124,33,[0,1,-4,-2],'07.60.3.c.7.6.13',0xca8a,'iron'),
 'boss_phase_03':(146,33,[0,3,-4,1],'c.76c.37ac76.310',0xcaca,'iron'),
 'neural_roulette':(118,43,[0,5,3,7],'0.37.a.c7.a.c.f.',0x8288,'glass'),
 'mission_complete':(99,38,[0,5,7,0],'047.c...7.9.c...',0x8080,'soft'),
 'victory':(114,41,[0,7,9,5],'0.47.c.9e.c.7.4.',0x8882,'glass'),
 'game_over':(66,35,[0,-2,-4,-5],'a...7...3..2..0.',0x8020,'veil'),
}

def save(group,name,data):
    folder=ROOT/group
    folder.mkdir(parents=True,exist_ok=True)
    ext='.ogg' if group in ('music','environment') else '.wav'
    with sf.SoundFile(folder/(name+ext),'w',R,channels=data.shape[1] if data.ndim==2 else 1) as stream:
        for i in range(0,len(data),4096):stream.write(data[i:i+4096])

def render(name,score,seed):
    bpm,key,roots,cell,kicks,style=score
    rng=np.random.default_rng(seed)
    step=round(R*15/bpm)
    hot='critical' in name or name.endswith(('phase_02','phase_03'))
    quiet=name in ('lobby','story','game_over','training')
    bars=16 if name.startswith(('map','boss','lobby','training')) else 8
    out=np.zeros((bars*16*step,2))
    def put(pos,sig,pan=0):
        start=int(pos*step)%len(out)
        x=sig[:,None]*np.sqrt([1-pan,1+pan])
        n=min(len(x),len(out)-start)
        out[start:start+n]+=x[:n]
        out[:len(x)-n]+=x[n:]

    def note(pos,pitch,length,kind,level,pan=0):
        t=np.arange(int(step*length))/R
        u=t/(step*length/R)
        f=440*2**((pitch-69)/12)
        p=TAU*f*t
        if kind=='pad':
            x=np.sin(p)+.55*np.sin(p*1.004)+.23*np.sin(2*p+.4*np.sin(5*t))
            env=np.sin(np.pi*u)**1.5
        elif kind=='bass':
            x=np.tanh(1.6*np.sin(p)+.55*np.sin(2*p)+.26*np.sin(3*p))
            env=np.minimum(1,t*320)*(1-u)**.6
        elif kind=='rock':
            x=np.tanh(3*(np.sin(p)+.7*np.sin(p*1.498)+.38*np.sin(2.01*p)))
            env=np.minimum(1,t*220)*(1-u)**.42
        else:
            mod={'steel':2.71,'machine':3.1,'glitch':4.13,'iron':2.02}.get(style,2)
            depth=.28 if quiet else 1.35 if style in ('steel','glitch','machine') else .68
            x=np.sin(p+depth*np.exp(-10*t)*np.sin(mod*p))+.25*np.sin(p*1.006)
            if style in ('saw','reactor','iron'):x+=.34*np.sin(2*p)+.22*np.sin(3*p)+.12*np.sin(4*p)
            env=np.minimum(1,t*160)*(1-u)**2
        put(pos,x*env*level,pan)

    t=np.arange(int(.38*R))/R
    kick=np.sin(TAU*(49*t+3.2*(1-np.exp(-48*t))))*np.exp(-13*t)
    for bar in range(bars):
        root=key+roots[(bar//2)%4]
        major=name in ('victory','mission_complete') or root-key in (-4,3,-2)
        offset=bar*16
        for j,n in enumerate((0,4 if major else 3,7,11 if major else 10)):
            note(offset-2,root+12+n,21,'pad',.095 if quiet else .055,(j-1.5)*.35)
        for i in range(16):
            pos=offset+i
            if kicks & (1<<(15-i)):
                put(pos,kick*(.36 if quiet else .68))
            if i in (4,12) or hot and bar%4==3 and i in (13,15):
                noise=rng.normal(size=len(t))
                x=(.33*noise+.55*np.sin(TAU*185*t))*np.exp(-22*t)
                put(pos,x*(.15 if quiet else .39),.1)
            if (i%2 or hot) and style!='veil':
                hat=np.diff(rng.normal(size=len(t)+1))*np.exp(-(34 if i==14 else 95)*t)
                put(pos,hat*(.018 if quiet else .04),.35*(-1)**bar)
            if i in ((0,6,10) if quiet else (0,3,6,8,11,14) if not hot else range(0,16,2)):
                note(pos,root+(12 if i in (6,14) else 0),4 if quiet else 1.95,'bass',.35)
            if style=='iron' and i in ((0,6,10) if not hot else (0,2,6,8,10,14)):
                note(pos,root+12,1.8 if hot else 3,'rock',.19,(-1)**i*.23)
            if style in ('machine','steel','reactor') and i in (2,7,11):
                x=np.sin(TAU*(421+i*51)*t+2*np.sin(TAU*837*t))*np.exp(-24*t)
                put(pos,.08*x,(-1)**i*.6)
            n=cell[(i+(4 if bar%4==3 else 0))%16]
            if n=='.' or (bar%8==6 and i>=8):continue
            pitch=root+24+int(n,16)+(12 if bar%8==5 else 0)
            for delay,amp in ((0,1),(3,.23),(6,.11)):
                note(pos+delay,pitch,4 if quiet else 2.1,'lead',.157*amp,(-1)**delay*.32)
            if style=='glitch' and i%3==0:
                for j in (1,2,3):note(pos+j/4,pitch+12,.23,'lead',.08,.6)
    out=np.tanh(out)
    save('music',name,out*min(.92/np.max(abs(out)),.19/np.std(out)))


# Start/end Hz, seconds, noise mix, modulation cycles
SKILLS=[
 (680,90,.21,.04,1),(1550,150,.17,.02,0),(120,480,.45,.15,5),
 (880,260,.49,.45,4),(85,440,.58,.1,7),(1200,160,.25,.48,1),
 (410,1330,.42,.05,6),(116,39,1.05,.08,9),(440,55,.63,.36,3),
 (325,975,.54,.02,2),(1740,860,.8,.13,9),(230,48,1.1,.66,5),
 (1260,68,.94,.3,2),(760,330,.64,.34,11),(172,41,1.22,.45,3)]
TONES={
 'items':{'hp':[523,659,784],'cd':[1100,660,1100],'atk':[220,440,659],
          'armor':[392,587,784],'spd':[480,720,960,1200],'mag':[540,360,540],
          'saver':[640,854,1280],'luck':[770,1155,924,1540],'energy':[500,750,625],
          'revive':[330,494,660,830],'energy_cell':[740,1110],'energy_pack':[740,1110,1480],
          'energy_booster':[740,880,1110,1320],'energy_reactor':[370,740,1110,1480,1850]},
 'interface':{'hover':[750],'click':[660,990],'menu':[494,740],'inventory':[554,830,1108],
              'select':[784,1046],'deselect':[784,523],'dialog':[392,587],'apply':[880,1175],
              'ready':[640,960]},
 'gestures':{'pose':[640],'first':[490,735],'step':[735,980],'complete':[660,880,1320],
             'rearm':[540],'sync':[440,659,880,1108,1318]},
 'alerts':{'outside':[248,196],'low_energy':[385,330],'low_hp':[166,165,131],
           'ten':[830,622,830],'expire':[1046,784,523],'phase':[146,293,146,440]},
 'rewards':{'core':[494,740,988,1480],'tick':[1050],'rarity0':[523,784],
            'rarity1':[392,587,784,988],'rarity2':[330,494,659,830,988],
            'rarity3':[293,440,587,740,880,1108,1175,1760],
            'clear':[392,494,587,784,988],'win':[392,494,587,784,988,1175,1568],
            'lose':[294,220,147,110],'boss':[147,110,73],'unlock':[440,554,660,880]}}

def effects():
    rng=np.random.default_rng(2077)
    for group,bank in TONES.items():
        for name,notes in bank.items():
            dur=.028 if name in ('tick','hover') else {'rewards':.125,'alerts':.14,'items':.078}.get(group,.056)
            n=int(R*dur)
            x=np.zeros(n*(len(notes)+2))
            t=np.arange(3*n)/R
            for i,hz in enumerate(notes):
                p=TAU*hz*t
                x[i*n:i*n+3*n]+=(np.sin(p)+.17*np.sin(2.003*p))*np.minimum(1,t*400)*np.exp(-t*2.8/dur)
            save(group,name,x*(.19 if group=='gestures' or name=='hover' else .36))
    for name,spec in [(f'skill_{i:02}',s) for i,s in enumerate(SKILLS)]+[
        ('impact',(190,45,.14,.35,0)),('hurt',(160,66,.28,.15,2)),('shield',(850,390,.22,.03,2)),
        ('break',(920,134,.44,.58,5)),('absorb',(92,1160,.76,.07,10)),('end',(580,198,.31,.04,2))]:
        a,b,d,noise,pulses=spec
        t=np.arange(int(R*d))/R
        u=t/d
        p=TAU*(a*t+(b-a)*t*u/2)
        env=np.minimum(1,t*260)*(1-u)**1.2*(.7+.3*np.cos(TAU*u*pulses))
        tone=np.sin(p+1.2*np.sin(p*1.51)*u)+.42*np.sin(.5*p)
        hiss=np.convolve(rng.normal(size=len(t)),np.ones(5)/3,'same')
        x=env*((1-noise)*tone+noise*hiss)
        group='rewards' if name=='absorb' else 'skills' if name.startswith('skill') or name=='end' else 'enemies'
        save(group,name,.64*np.tanh(x))
    for i,f in enumerate((60,48,75,92,43,36)):
        t=np.arange(R*12)/R
        x=np.sin(TAU*f*t+.5*np.sin(TAU*t/3))*(.5+.25*np.sin(TAU*t*(i+1)/6))
        x+=.25*np.sin(TAU*(f*2+1)*t)
        noise=rng.normal(size=len(t))
        x+=np.convolve(noise,np.ones(16)/4,'same')*(.55 if i==1 else .11)
        if i==2:x+=.5*np.sin(TAU*321*t)*np.exp(-12*(t%.75))
        if i in (0,3):x+=.15*np.sin(TAU*(920+i*100)*t)*np.sin(TAU*t/4)**32
        save('environment',f'zone_{i+1:02}',.18*np.tanh(x))

if __name__=='__main__':
    for j,(name,score) in enumerate(SCORE.items()):render(name,score,j)
    effects()
