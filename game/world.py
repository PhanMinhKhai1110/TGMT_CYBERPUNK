"""World-space rules, independent of pygame and webcam."""
import math, random
TIMES = (30, 45, 60, 75, 90)
ENEMY_DAMAGE_MULTIPLIER = 0.90

def warning_seconds(stage):
    return min(10, TIMES[stage] // 6)

# The initial circle is far larger than a 960x550 viewport.
START_RADII=(1400,1600,1800,2000,2200)
END_RADII=(260,250,245,240,235)
RATES=(15,20,25,30,35)
CAPS=(8,11,14,16,18)
PROBS=((85,14,1),(75,22,3),(60,33,7),(45,40,15),(30,45,25))
CORE_LIFE = (17, 16, 15, 14, 12)
CORE_WARNING = 5
CORE_CRITICAL = 3

def core_seconds(remaining):
    # Avoid showing an extra second from accumulated frame-time rounding.
    return max(0,math.ceil(remaining-1e-9))

def radius(stage, elapsed):
    # Shrink continuously through the entire Survival timer.
    p=max(0,min(1,elapsed/TIMES[stage]))
    return START_RADII[stage]+(END_RADII[stage]-START_RADII[stage])*p

# Base health, contact damage, speed in world units/s, contact cooldown in seconds.
ROBOT_STATS = {
    '01_Sentinel':    (64, 16, 83, .64),
    '02_Runner':      (34, 11, 123, .70),
    '03_Titan':       (101, 20, 54, .76),
    '04_Scout_Drone': (35, 11, 118, .69),
    '05_Bomber':      (62, 18, 84, .72),
    '06_Laser_Turret':(61, 15, 78, .72),
    '07_Launcher':    (90, 20, 56, .72),
    '08_Phantom':     (36, 12, 117, .67),
    '09_Repair_Unit': (67, 15, 81, .71),
    '10_Executioner': (96, 22, 61, .65),
}
# Velocity, damage, interval. Preserve slow, dodgeable projectiles.
RANGED = {'06_Laser_Turret': (135, 9 * ENEMY_DAMAGE_MULTIPLIER, 1.9), '07_Launcher': (105, 14 * ENEMY_DAMAGE_MULTIPLIER, 2.6)}


def pressure(stage, elapsed):
    progress = elapsed / TIMES[stage]
    value = 1.
    for boundary, target in ((.25,1.15), (.50,1.35), (.75,1.6), (.90,1.8)):
        # Smoothstep across four percentage points around each threshold.
        t = max(0., min(1., (progress-boundary+.02)/.04))
        value += (target-value)*t*t*(3-2*t)
    return value


def spawn_interval(stage, elapsed):
    return 60 / (RATES[stage]*1.25*pressure(stage,elapsed))


def enemy_cap(stage, elapsed):
    progress = max(0.,min(1.,elapsed/TIMES[stage]))
    limit = round(CAPS[stage]*1.3*(1+1.8*progress))
    # Keep room to dodge near the end. Limit new spawns, never remove existing enemies.
    room = round(math.pi*radius(stage,elapsed)**2 / 3100)
    return min(limit,room)


def camera_origin(player, width=960, height=550):
    return player[0]-width/2,player[1]-height/2

def outside(stage,elapsed,position):
    return math.hypot(*position)>radius(stage,elapsed)

def core_position(stage,elapsed,player,rng=random,clear=None,direct=None):
    """Prefer reachable points near the player and within the current safe zone."""
    # Leave four seconds to reach the pickup before the boundary passes it.
    r=radius(stage,elapsed+4)-20
    detour=None
    for _ in range(100):
        a=rng.uniform(0,math.tau); d=rng.uniform(140,420)
        x=player[0]+math.cos(a)*d; y=player[1]+math.sin(a)*d
        if math.hypot(x,y)<=r and (clear is None or clear((x,y))):
            if direct is None or direct((x,y)):return x,y
            if detour is None or d<math.dist(player,detour):detour=(x,y)
    if detour is not None:return detour
    # Player far outside: use the nearest inward point, not an unreachable random corner.
    a=math.atan2(player[1],player[0]); d=max(0,r-35)
    for step in range(10,-1,-1):
        point=(math.cos(a)*d*step/10,math.sin(a)*d*step/10)
        if clear is None or clear(point):return point
    return 0,0

def core_spawn_time(stage,rng=random):
    return rng.uniform(.20*TIMES[stage], .40*TIMES[stage])


def roll_core_skill(stage, available, rng=random):
    """Roll rarity first, excluding empty pools, then choose a skill uniformly."""
    tiers = [(pool, weight) for pool, weight in zip(available, PROBS[stage]) if pool]
    if not tiers:
        return None
    pools, weights = zip(*tiers)
    return rng.choice(rng.choices(pools, weights=weights, k=1)[0])


def map_buildings(stage, boss=False):
    """Scatter solid buildings with generous gaps and a clear central spawn."""
    if boss:
        return [(-296,-236,65,98),(231,-236,65,98),(-296,138,65,98),(231,138,65,98)]
    rng=random.Random(2077+stage)
    return [(x*340+rng.randint(-48,48)-45,y*340+rng.randint(-48,48)-40,
             rng.randint(82,136),rng.randint(70,110))
            for x in range(-4,5) for y in range(-4,5) if (x,y)!=(0,0)]
