import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import backend_registry as br
import chip

class RegistryTests(unittest.TestCase):
    def test_reference_plan_uses_only_reference_backends(self):
        p = br.plan()
        self.assertEqual(p["execution"], "planning_only")
        self.assertEqual(p["stages"][0]["backend"], "yosys")
        self.assertTrue(all(s["status"] == "reference" for s in p["stages"]))

    def test_planned_backend_cannot_be_selected_by_default(self):
        path = ROOT / "flows/experimental-synthesis.backends.json"
        with self.assertRaisesRegex(ValueError, "planned, not runnable"):
            br.plan(path)
        result = br.plan(path, allow_planned=True)
        self.assertEqual(result["stages"][0]["status"], "planned")
        self.assertEqual(result["execution"], "planning_only")

    def test_bad_assignments(self):
        ref = json.loads(br.REFERENCE_PLAN.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "plan.json"
            for name, backend in (("synth", "openroad"), ("synth", "not-real")):
                p.write_text(json.dumps(dict(ref, stages=dict(ref["stages"], **{name:backend}))))
                with self.assertRaisesRegex(ValueError, "does not support|Unknown backend"):
                    br.plan(p)
            p.write_text(json.dumps(dict(ref, stages={"synth":"yosys"})))
            with self.assertRaisesRegex(ValueError, "Stage mismatch"):
                br.plan(p)

    def test_cli_show(self):
        r = subprocess.run([str(ROOT / "scripts/chip"),"backend","show","custom_synth"], capture_output=True,text=True,check=True)
        obj = json.loads(r.stdout)
        self.assertEqual(obj["status"],"planned")
        self.assertIn("mapped_verilog",obj["interfaces"][0]["outputs"])

class NetlistHandoffTests(unittest.TestCase):
    def test_handoff_is_fingerprinted_and_order_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orfs = root / 'orfs'
            (orfs / 'flow').mkdir(parents=True)
            run = root / 'run'; run.mkdir()
            config = root / 'design.mk'; config.write_text('test')
            a = root / 'a.v'; a.write_text('A')
            b = root / 'b.v'; b.write_text('B')
            def manifest(paths):
                v = {'PLATFORM':'sky130hd','DESIGN_NAME':'test','DESIGN_NICKNAME':'test',
                     'FLOW_VARIANT':'base','SYNTH_NETLIST_FILES':' '.join(map(str,paths))}
                return chip.manifest_for(config,v,{},orfs,run,4,[],'test')
            original = manifest([a,b])
            changed_order = manifest([b,a])
            self.assertEqual(original['input_sha256'],changed_order['input_sha256'])
            self.assertNotEqual(original['settings'],changed_order['settings'])
            b.write_text('changed')
            self.assertNotEqual(original['input_sha256'],manifest([a,b])['input_sha256'])
            b.unlink()
            with self.assertRaisesRegex(ValueError,'must exist'):
                manifest([a,b])
            inside=run/'generated.v'; inside.write_text('bad')
            with self.assertRaisesRegex(ValueError,'outside'):
                manifest([inside])
            self.assertNotIn('SYNTH_NETLIST_FILES',manifest([])['settings'])
            self.assertIn(f'SYNTH_NETLIST_FILES={a}',chip.make_args(orfs,config,run,'base',4,[a]))

if __name__ == '__main__':
    unittest.main()
