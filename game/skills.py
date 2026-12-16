"""Skill catalog and right-hand gesture recognition."""
from game.gestures import GestureReader, hand_pose, STEPS
from game.balance import COSTS, tune


# Catalog IDs are shared by the guide, combat, loot and webcam.
# ID 8 is retired. Never reuse it for a different save, sprite or sound.
_ORIGINAL = {
    0: ('Energy Blast', 0, .4, 18, 'Nắm tay', '1/5', 'Bắn đạn năng lượng về phía mục tiêu gần nhất.'),
    1: ('Laser Shot', 0, 1.2, 32, 'Giơ ngón trỏ', '1/5', 'Bắn tia xuyên qua nhiều robot trên một đường.'),
    2: ('Shock Pulse', 0, 2, 25, 'Giơ hai ngón chữ V', '1/5', 'Gây sát thương, đẩy lùi và làm choáng robot.'),
    3: ('Chain Lightning', 1, 2, 42, 'Giơ ba ngón + vuốt ngang', '3/5', 'Sét nảy qua tối đa 4 mục tiêu gần nhau.'),
    4: ('Gravity Pull', 1, 4, 12, 'Chụm ngón + kéo xuống', '3/5', 'Kéo robot về phía Ghost và gây sát thương.'),
    5: ('Plasma Slash', 1, 2, 48, 'Xòe tay + vuốt ngang', '3/5', 'Chém theo hướng mục tiêu gần nhất.'),
    6: ('System Override', 1, 5, 0, 'Chữ L → chụm ngón', '3/5', 'Chiếm quyền một robot gần Ghost trong 7 giây.'),
    7: ('Black Hole', 2, 5, 60, 'Chụm ngón → Xòe tay tự nhiên', '4/5', 'Hút và gây sát thương liên tục quanh mục tiêu.'),
    9: ('Reflect Shield', 2, 5, 0, 'Xòe tay + đẩy lên trên', '3/5', 'Chặn và phản đòn trong 2,6 giây.'),
    10: ('Time Freeze', 2, 6, 0, 'Xòe tay + kéo xuống', '2/5', 'Dừng robot và đạn địch trong 3 giây.'),
    11: ('Thunder Storm', 3, 6, 95, 'OK → Hai ngón chữ V', '5/5', 'Gọi bão sét gây sát thương ba lần quanh Ghost.'),
    12: ('Orbital Strike', 3, 7, 125, 'OK → ngón trỏ → kéo xuống', '4/5', 'Oanh kích vùng quanh mục tiêu.'),
    13: ('AI Corruption', 3, 7, 85, 'OK → chữ L → chụm → xòe', '5/5', 'Gây sát thương và đổi phe robot sống sót trong vùng.'),
    14: ('Neural Overload', 3, 8, 160, 'OK → nắm → xòe → nắm', '5/5', 'Phát sóng quá tải gây sát thương trong vùng lớn.'),
}
COOLDOWN_FACTORS = (.70, .75, .80, .85)
PREVIOUS_SKILLS = {
    i:(name,tier,round(base*COOLDOWN_FACTORS[tier],3),*rest)
    for i,(name,tier,base,*rest) in _ORIGINAL.items()
}
SKILLS = {i:tune(skill) for i,skill in PREVIOUS_SKILLS.items()}
SKILL_IDS = tuple(SKILLS)
CORE_IDS = tuple(i for i,skill in SKILLS.items() if skill[1]>0)
# Combat timers remain indexed by stable IDs, including the unused slot.
TIMER_SLOTS = max(SKILL_IDS)+1
ENERGY_COST = {i:COSTS[skill[0]] for i,skill in SKILLS.items()}

# Leave a reaction window after a defensive effect, even with stacked pickups.
DEFENSIVE_DURATION = {9: 2.6, 10: 3.0}
DEFENSIVE_GAP = .4

RARITY_NAMES = ('Phổ thông', 'Hiếm', 'Sử thi', 'Huyền thoại')
COLORS = ((190, 201, 218), (59, 130, 246), (168, 85, 247), (251, 191, 36))


assert STEPS.keys()==SKILLS.keys()
