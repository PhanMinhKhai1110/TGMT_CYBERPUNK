"""Shared, immutable inputs for skill costs, combat tuning and energy drops."""
import random

MAX_ENERGY = 100
REGEN = 5
REGEN_DELAY = 0.8
STAGE_BONUS = 20
BOOST_DURATION = 8
BOOST_RATE = 3
COSTS = {
    'Energy Blast': 2, 'Laser Shot': 2, 'Shock Pulse': 2,
    'Chain Lightning': 13, 'Gravity Pull': 11, 'Plasma Slash': 10,
    'System Override': 14, 'Black Hole': 16, 'EMP Overload': 18,
    'Reflect Shield': 18, 'Time Freeze': 20, 'Thunder Storm': 20,
    'Orbital Strike': 24, 'AI Corruption': 26, 'Neural Overload': 30,
}
DAMAGE = (.90, .90, .85, .85)
COOLDOWN = (1.10, 1.10, 1.15, 1.20)

# The older ENERGY pickup still restores health and shortens active cooldowns.
ENERGY_ITEMS = {
    'Energy Cell': (15, 65),
    'Energy Pack': (30, 25),
    'Energy Booster': (0, 8),
    'Energy Reactor': (50, 2),
}
ENERGY_SHARE = .25
LEGACY_ITEMS = ('HP','CD','ATK','ARMOR','SPD','MAG','SAVER','ENERGY','LUCK','REVIVE')


def roll_item(lucky, rng=random):
    if rng.random() >= (.92 if lucky else .60):
        return None
    if rng.random() < ENERGY_SHARE:
        return rng.choices(tuple(ENERGY_ITEMS),[v[1] for v in ENERGY_ITEMS.values()])[0]
    return rng.choices(LEGACY_ITEMS,[22,14,15,12,13,8,7,6,4,2 if lucky else 1])[0]


def tune(skill):
    name,tier,base,damage,*rest = skill
    cooldown = base if name=='Energy Blast' else round(base*COOLDOWN[tier], 5)
    return (name,tier,cooldown,round(damage*DAMAGE[tier], 3),*rest)

