import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

import merge_local_vars as merge


class TestMergeLocalVars(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.local = root / 'local_vars.yml'
        defaults = root / 'default_vars.yml'
        defaults.write_text('language: en\n', encoding='utf-8')
        self.source = root / 'source.yml'
        self.source.write_text('language: pt\n', encoding='utf-8')
        paths = patch.multiple(merge, iiab_local_vars_file=str(self.local),
                               default_vars_file=str(defaults), delta_vars={})
        paths.start()
        self.addCleanup(paths.stop)

    def run_merge(self, *options):
        with patch('sys.argv', ['merge_local_vars.py', str(self.source), *options]):
            merge.main()
        return self.local.read_text(encoding='utf-8')

    def test_missing_file(self):
        self.assertEqual(yaml.safe_load(self.run_merge()), {'language': 'pt'})

    def test_comments_only(self):
        self.local.write_text('# Local settings\n', encoding='utf-8')
        result = self.run_merge('--preserve')
        self.assertIn('# Local settings', result)
        self.assertEqual(yaml.safe_load(result), {'language': 'pt'})

    def test_preserve_existing_value(self):
        self.local.write_text('language: es\n', encoding='utf-8')
        self.assertEqual(yaml.safe_load(self.run_merge('--preserve')), {'language': 'es'})

    def test_invalid_yaml_is_not_overwritten(self):
        self.local.write_text('language: [\n', encoding='utf-8')
        with self.assertRaises(yaml.YAMLError):
            self.run_merge()
        self.assertEqual(self.local.read_text(encoding='utf-8'), 'language: [\n')
