import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import chip
from report_metrics import resolve_identity


class RunMetadataTests(unittest.TestCase):
    def test_hash_inputs_and_dont_hash_generated_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orfs = root / 'orfs'
            flow = orfs / 'flow'
            flow.mkdir(parents=True)
            run = root / 'runs'
            run.mkdir()
            config = root / 'design.mk'
            rtl = root / 'example.v'
            sdc = root / 'example.sdc'
            for path in (config, rtl, sdc):
                path.write_text(path.name)
            generated = run / 'auto.v'
            values = {'VERILOG_FILES': f'{rtl} {generated}', 'SDC_FILE': str(sdc)}
            before = chip.inputs(config, values, orfs, run, [])
            generated.write_text('generated')
            self.assertEqual(chip.inputs(config, values, orfs, run, []), before)
            rtl.write_text('changed RTL')
            self.assertNotEqual(chip.inputs(config, values, orfs, run, []), before)

    def test_manifest_rejects_stale_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'run-manifest.json'
            original = {'schema_version': 2, 'design': {'variant': 'base'}, 'input_sha256': {'rtl': 'old'}, 'num_cores': 4}
            chip.save_manifest(path, original, {}, False)
            chip.save_manifest(path, original, {}, False)
            with self.assertRaisesRegex(ValueError, 'Run inputs/settings changed'):
                chip.save_manifest(path, dict(original, input_sha256={'rtl': 'new'}), {}, False)
            self.assertEqual(json.loads(path.read_text()), original)

    def test_no_manifest_with_existing_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'results').mkdir()
            with self.assertRaisesRegex(ValueError, 'no run manifest'):
                chip.save_manifest(root / 'run-manifest.json', {}, {}, False)

    def test_reference_migration_only_for_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'run-manifest.json'
            lock = {'schema_version': 1, 'num_cores': 4}
            path.write_text(json.dumps(lock))
            upgraded = {'schema_version': 2, 'design': {'variant': 'base'}, 'num_cores': 4}
            chip.save_manifest(path, upgraded, lock, True)
            self.assertEqual(json.loads(path.read_text()), upgraded)

    def test_report_manifest_and_legacy_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logdir = root / 'logs' / 'gf180' / 'new_design' / 'experiment'
            logdir.mkdir(parents=True)
            self.assertEqual(resolve_identity(root), ('gf180', 'new_design', 'experiment'))
            (root / 'run-manifest.json').write_text(json.dumps({'design': {
                'platform': 'sky130hd', 'nickname': 'counter', 'variant': 'demo'}}))
            self.assertEqual(resolve_identity(root), ('sky130hd', 'counter', 'demo'))
            with self.assertRaisesRegex(ValueError, 'differs'):
                resolve_identity(root, platform='gf180')

    def test_config_resolution_and_variant_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / 'designs' / 'example' / 'config' / 'orfs.mk'
            config.parent.mkdir(parents=True)
            config.write_text('export DESIGN_NAME = example\n')
            with patch.object(chip, 'ROOT', root):
                args = type('Options', (), {'design_config': None, 'design': 'example'})
                self.assertEqual(chip.config_path(args, root, {}), config)
            with self.assertRaises(ValueError):
                chip.component('../other', 'variant')


if __name__ == '__main__':
    unittest.main()
