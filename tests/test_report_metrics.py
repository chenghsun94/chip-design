import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('report_metrics', Path(__file__).resolve().parents[1] / 'scripts/report_metrics.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class MetricsTests(unittest.TestCase):
    def test_missing_stages_are_not_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            value = module.collect(Path(temp))
            self.assertFalse(value['stages']['final']['available'])
            self.assertEqual(value['verification']['setup_timing'], 'unknown')
            self.assertIsNone(value['verification']['klayout_drc_count'])
            self.assertEqual(value['verification']['lvs'], 'unknown')

    def test_setup_failure_and_zero_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); base=Path('sky130hd/gcd/base')
            logs=root/'logs'/base; logs.mkdir(parents=True)
            reports=root/'reports'/base; reports.mkdir(parents=True)
            results=root/'results'/base; results.mkdir(parents=True)
            (logs/'6_report.json').write_text(json.dumps({'finish__timing__setup__ws': -1.25, 'finish__timing__hold__ws': 0.427, 'finish__timing__hold__tns': 0, 'finish__design__instance__count__stdcell':499}))
            (reports/'6_drc_count.rpt').write_text('0\n')
            (logs/'6_lvs.log').write_text('INFO : Congratulations! Netlists match.\n')
            (results/'6_lvs.lvsdb').touch(); (results/'6_final.gds').touch()
            value = module.collect(root)
            self.assertEqual(value['stages']['final']['metrics']['hold_tns_ns'], 0)
            self.assertEqual(value['stages']['final']['metrics']['stdcell_count'], 499)
            self.assertEqual(value['verification'], {'klayout_drc_count':0, 'lvs':'pass','gds_present':True,'setup_timing':'fail','hold_timing':'pass'})

    def test_lvs_mismatch_is_failure_even_if_report_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = Path('sky130hd/gcd/base')
            logs = root/'logs'/base; logs.mkdir(parents=True)
            results = root/'results'/base; results.mkdir(parents=True)
            (logs/'6_lvs.log').write_text("ERROR : Netlists don't match.\n")
            (results/'6_lvs.lvsdb').touch()
            self.assertEqual(module.collect(root)['verification']['lvs'], 'fail')

if __name__ == '__main__':
    unittest.main()
