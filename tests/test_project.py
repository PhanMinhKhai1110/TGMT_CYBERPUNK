"""Verify the project layout and the files distributed with the game."""
import ast
import json
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from game.config import ASSETS, DEFAULT, ROOT, load_settings, write_settings
from tools.sync import sync


class ProjectTests(unittest.TestCase):
    def test_documentation_is_current(self):
        self.assertEqual(sync(check=True), [], 'Run python -B -m tools.sync')
        for path in [ROOT/'README.md', ROOT/'docs/balance.md', *ASSETS.glob('*/README.md')]:
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf8')):
                if '://' not in link:
                    self.assertTrue((path.parent/link).exists(), f'{path}: {link}')

    def test_requirements_cover_game_imports(self):
        modules = set()
        for path in [ROOT/'main.py', *(ROOT/'game').glob('*.py')]:
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules.update(alias.name.split('.')[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    modules.add(node.module.split('.')[0])
        packages = {'cv2': 'opencv-contrib-python'}
        external = modules - sys.stdlib_module_names - {'game'}
        required = {packages.get(name, name) for name in external}
        lines = (ROOT/'requirements.txt').read_text().splitlines()
        pins = [line.strip().split('==')[0] for line in lines if line.strip() and not line.startswith('#')]
        self.assertEqual(len(pins), len(set(pins)))
        self.assertTrue(required.issubset(pins), required.difference(pins))
        self.assertNotIn('opencv-python', pins)

    def test_settings_merge_and_failed_save(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'config'/'settings.json'
            write_settings(path, {'camera': 2, 'scale': 'bad'})
            merged, _ = load_settings(path)
            self.assertEqual(merged, {**DEFAULT, 'camera': 2})
            before = path.read_bytes()
            with patch.object(Path, 'replace', side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    write_settings(path, DEFAULT)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_asset_manifests(self):
        skills = ASSETS/'skills'
        for data in json.loads((skills/'manifest.json').read_text()).values():
            for key in ('icon', 'effect'):
                self.assertTrue((skills/data[key]).is_file())
        enemies = ASSETS/'enemies'
        for name in json.loads((enemies/'manifest.json').read_text())['enemies']:
            self.assertTrue((enemies/'sprites'/name/'walk_sheet.png').is_file())

