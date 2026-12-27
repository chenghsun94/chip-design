#!/usr/bin/env python3
"""Extract machine-readable baseline QoR without guessing missing stage metrics."""
import argparse
import json
from pathlib import Path

STAGES = (
    ('synth', '1_synth.json', 'synth'),
    ('floorplan', '2_1_floorplan.json', 'floorplan'),
    ('global_place', '3_3_place_gp.json', 'globalplace'),
    ('detailed_place', '3_5_place_dp.json', 'detailedplace'),
    ('cts', '4_1_cts.json', 'cts'),
    ('global_route', '5_1_grt.json', 'globalroute'),
    ('detailed_route', '5_2_route.json', 'detailedroute'),
    ('final', '6_report.json', 'finish'),
)
FIELDS = {
    'stdcell_count': 'design__instance__count__stdcell',
    'stdcell_area_um2': 'design__instance__area__stdcell',
    'setup_worst_slack_ns': 'timing__setup__ws',
    'setup_tns_ns': 'timing__setup__tns',
    'hold_worst_slack_ns': 'timing__hold__ws',
    'hold_tns_ns': 'timing__hold__tns',
    'setup_violations': 'timing__drv__setup_violation_count',
    'hold_violations': 'timing__drv__hold_violation_count',
    'max_slew_violations': 'timing__drv__max_slew',
    'max_cap_violations': 'timing__drv__max_cap',
    'power_w': 'power__total',
    'utilization_fraction': 'design__instance__utilization',
    'fmax_hz': 'timing__fmax',
    'wirelength_um': 'route__wirelength',
    'routing_drc_errors': 'route__drc_errors',
    'route_vias': 'route__vias',
    'flow_errors': 'flow__errors__count',
}

def collect(run_dir: Path, platform: str = 'sky130hd', design: str = 'gcd', variant: str = 'base') -> dict:
    logs = run_dir / 'logs' / platform / design / variant
    reports = run_dir / 'reports' / platform / design / variant
    results = run_dir / 'results' / platform / design / variant
    stages = {}
    for label, filename, prefix in STAGES:
        source = logs / filename
        if not source.is_file():
            stages[label] = {'available': False, 'metrics': {}}
            continue
        raw = json.loads(source.read_text())
        if not isinstance(raw, dict):
            raise ValueError(f'Expected JSON object: {source}')
        stages[label] = {'available': True, 'source': str(source.relative_to(run_dir)),
                         'metrics': {name: raw[prefix + '__' + key] for name, key in FIELDS.items()
                                     if prefix + '__' + key in raw}}
    drc_count_file = reports / '6_drc_count.rpt'
    drc_count = int(drc_count_file.read_text().strip()) if drc_count_file.is_file() else None
    lvs_log = logs / '6_lvs.log'
    lvs_text = lvs_log.read_text() if lvs_log.is_file() else ''
    # Some KLayout/ORFS LVS drivers return exit status zero even on mismatch.
    if "Netlists don't match" in lvs_text:
        lvs = 'fail'
    elif (results / '6_lvs.lvsdb').is_file() and 'Congratulations! Netlists match.' in lvs_text:
        lvs = 'pass'
    else:
        lvs = 'unknown'
    final = stages['final']['metrics']
    timing = {name: ('unknown' if final.get(key) is None else 'pass' if final[key] >= 0 else 'fail')
              for name, key in [('setup_timing', 'setup_worst_slack_ns'), ('hold_timing', 'hold_worst_slack_ns')]}
    return {'schema_version': 1, 'platform': platform, 'design': design, 'variant': variant,
            'stages': stages, 'verification': {'klayout_drc_count': drc_count, 'lvs': lvs,
             'gds_present': (results / '6_final.gds').is_file(), **timing}}

def validate_identity(identity):
    for value in identity:
        if not isinstance(value, str) or not value or Path(value).name != value or value in ('.', '..'):
            raise ValueError('platform, design, and variant must be simple directory names')
    return tuple(identity)


def resolve_identity(run_dir: Path, platform=None, design=None, variant=None):
    """Use v2 run metadata, or discover a unique old ORFS log directory."""
    manifest = run_dir / 'run-manifest.json'
    if manifest.is_file():
        info = json.loads(manifest.read_text()).get('design', {})
        if isinstance(info, dict) and all(info.get(k) for k in ('platform', 'nickname', 'variant')):
            expected = (info['platform'], info['nickname'], info['variant'])
            supplied = (platform, design, variant)
            if any(a is not None and a != b for a, b in zip(supplied, expected)):
                raise ValueError('Explicit report identity differs from the run manifest.')
            return validate_identity(expected)
    candidates = [tuple(path.relative_to(run_dir / 'logs').parts)
                  for path in (run_dir / 'logs').glob('*/*/*') if path.is_dir()]
    supplied = (platform, design, variant)
    matches = [c for c in candidates if all(a is None or a == b for a, b in zip(supplied, c))]
    if len(matches) == 1:
        return validate_identity(matches[0])
    if len(matches) > 1:
        raise ValueError('Multiple designs/variants found; specify --platform, --design and --variant.')
    if candidates:
        raise ValueError('No log directory matches the supplied identity.')
    if all(supplied):
        return validate_identity(supplied)
    raise ValueError('No run metadata or log directory; supply --platform, --design and --variant.')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path, help='ORFS WORK_HOME directory')
    parser.add_argument('--platform')
    parser.add_argument('--design')
    parser.add_argument('--variant')
    args = parser.parse_args()
    if not args.run_dir.is_dir():
        parser.error(f'not a run directory: {args.run_dir}')
    try:
        identity = resolve_identity(args.run_dir, args.platform, args.design, args.variant)
        print(json.dumps(collect(args.run_dir, *identity), indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.error(str(error))

if __name__ == '__main__':
    main()
