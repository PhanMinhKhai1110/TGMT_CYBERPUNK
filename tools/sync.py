"""Run with python -B -m tools.sync [--check]. No packages are installed."""
import argparse
import json

from game import balance, skills, world
from game.config import DEFAULT, ROOT


def number(value):
    return f'{value:g}'.replace('.', ',')


def overview():
    pins = [line.strip() for line in (ROOT / 'requirements.txt').read_text(encoding='utf8').splitlines()
            if line.strip() and not line.lstrip().startswith('#')]
    libraries = ', '.join(f'`{pin}`' for pin in pins)
    times = ', '.join(map(str, world.TIMES))
    return f"""## Thông số hiện tại

- {len(world.TIMES)} màn sinh tồn kéo dài lần lượt {times} giây.
- {len(skills.SKILLS)} kỹ năng, {len(world.ROBOT_STATS)} loại robot và {len(balance.ENERGY_ITEMS)} vật phẩm năng lượng.
- GHOST có {balance.MAX_ENERGY} năng lượng. Sau {number(balance.REGEN_DELAY)} giây ngừng ra chiêu, hồi {balance.REGEN} điểm mỗi giây. Sang màn mới được cộng tối đa {balance.STAGE_BONUS} điểm.
- Môi trường cài đặt dùng {libraries}."""


def skill_rows():
    rows = []
    for i,new in skills.SKILLS.items():
        old, cost = skills.PREVIOUS_SKILLS[i], skills.ENERGY_COST[i]
        damage = f'{number(old[3])} → {number(new[3])}'
        cooldown = f'{number(old[2])} → {number(new[2])}'
        rows.append(f'| {new[0]} | {cost} | {damage} | {cooldown} |')
    return '\n'.join(rows)


def generated():
    readme = ROOT / 'README.md'
    text = readme.read_text(encoding='utf8')
    first, rest = text.split('<!-- sync:start -->', 1)
    _, last = rest.split('<!-- sync:end -->', 1)
    yield readme, first + '<!-- sync:start -->\n' + overview() + '\n<!-- sync:end -->' + last

    report = ROOT / 'docs' / 'balance.md'
    text = report.read_text(encoding='utf8')
    start = text.index('|---', text.index('| Kỹ năng |'))
    start = text.index('\n', start) + 1
    end = text.index('\n\n', start)
    yield report, text[:start] + skill_rows() + text[end:]
    yield ROOT / 'config' / 'settings.example.json', json.dumps(DEFAULT, indent=2) + '\n'


def sync(check=False):
    changed = []
    for path, content in generated():
        if path.exists() and path.read_text(encoding='utf8') == content:
            continue
        changed.append(path.relative_to(ROOT))
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf8')
    return changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    changed = sync(args.check)
    for path in changed:
        print('Out of date:' if args.check else 'Updated:', path)
    if not changed:
        print('Up to date.')
    raise SystemExit(int(args.check and bool(changed)))

