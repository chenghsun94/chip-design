"""Schematic-based, single-corner inverter timing surface; not signoff PEX."""
import argparse, json, re, subprocess
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--ngspice',required=True)
parser.add_argument('--model',required=True,type=Path)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--spec',type=Path,help='JSON cell names, pin names, area and drawn-device geometry; default is original reference')
args=parser.parse_args()
out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
model=args.model.resolve()
default_device = dict(width_um=1, length_um=.20, diffusion_area_um2=1.9, diffusion_perimeter_um=5.8)
spec = json.loads(args.spec.read_text()) if args.spec else {
    'cell':'custom_inv', 'area_um2':1152, 'power_pin':'VDD', 'ground_pin':'VSS',
    'nmos':dict(default_device,model='nfet_01v8'),
    'pmos':dict(default_device,model='pfet_01v8'),
}
cell_name=spec['cell']; power=spec['power_pin']; ground=spec['ground_pin']
def device(kind):
    d=spec[kind]
    a=d['diffusion_area_um2']; p=d['diffusion_perimeter_um']
    return f"sky130_fd_pr__{d['model']} W={d['width_um']} L={d['length_um']} AD={a} AS={a} PD={p} PS={p}"
body_pins=''.join(
    f' pg_pin({spec[k]}) {{ pg_type : {typ}; voltage_name : {spec[k]}; }}\n'
    for k,typ in [('n_body_pin','pwell'),('p_body_pin','nwell')] if k in spec)

slews=[.03,.06,.18,.6] # input transition, ns (20%-80%)
loads=[.002,.005,.01,.02] # external capacitive load, pF
lines=['Custom inverter characterization: SKY130A, TT, 1.8V, 25C',f'.lib "{model}" tt','.temp 25','Vdd vdd 0 1.8']
for i,slew in enumerate(slews):
 for j,load in enumerate(loads):
  q=f'{i}{j}'; ramp=slew/.6
  lines.extend([f'Vin{q} in{q} 0 PULSE(0 1.8 1n {ramp}n {ramp}n 3n 8n)',
    f"Xn{q} out{q} in{q} 0 0 {device('nmos')}",
    f"Xp{q} out{q} in{q} vdd vdd {device('pmos')}",
    f'Cload{q} out{q} 0 {load}p'])
lines.append('.tran 1p 8n')
for i,slew in enumerate(slews):
 for j,load in enumerate(loads):
  q=f'{i}{j}'
  lines.extend([f'.meas tran tphl{q} TRIG v(in{q}) VAL=0.9 RISE=1 TARG v(out{q}) VAL=0.9 FALL=1',
    f'.meas tran tplh{q} TRIG v(in{q}) VAL=0.9 FALL=1 TARG v(out{q}) VAL=0.9 RISE=1',
    f'.meas tran tfall{q} TRIG v(out{q}) VAL=1.44 FALL=1 TARG v(out{q}) VAL=0.36 FALL=1',
    f'.meas tran trise{q} TRIG v(out{q}) VAL=0.36 RISE=1 TARG v(out{q}) VAL=1.44 RISE=1',
    f'.meas tran voh{q} FIND v(out{q}) AT=0.8n',f'.meas tran vol{q} FIND v(out{q}) AT=3n',
    f'.meas tran qin{q} INTEG i(Vin{q}) FROM=0.9n TO=2.5n'])
lines.append('.end')
deck=out/'characterize.cir';deck.write_text('\n'.join(lines)+'\n')
r=subprocess.run([args.ngspice,'-b',str(deck)],cwd=out,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(out/'characterize.log').write_text(r.stdout)
if r.returncode:raise SystemExit(f'ngspice failed: {r.returncode}; see {out}/characterize.log')
data={key:float(val) for key,val in re.findall(r'^\s*(\w+)\s*=\s*([-+\d.eE]+)(?:\s|$)',r.stdout,re.M)}
measures={}
for name in ('tphl','tplh','tfall','trise','voh','vol','qin'):
 measures[name]=[[data[f'{name}{i}{j}'] for j in range(len(loads))] for i in range(len(slews))]
if not all(1.79<x<1.81 for row in measures['voh'] for x in row): raise ValueError('Inverter VOH failed')
if not all(abs(x)<.01 for row in measures['vol'] for x in row): raise ValueError('Inverter VOL failed')
# Propagation delay can be negative for very slow input slews and a
# midpoint threshold; preserve measured values rather than inventing them.
if not all(x>0 for k in ('trise','tfall') for row in measures[k] for x in row): raise ValueError('Invalid measured transition')
cap_pf=abs(measures['qin'][1][1])/1.8*1e12
result={'corner':'tt','voltage_v':1.8,'temperature_c':25,'slews_ns':slews,'loads_pf':loads,
        'input_capacitance_pf':cap_pf,'measurements_si':measures,'device_spec':spec,'method':'schematic transistor models with drawn diffusion geometry; no extracted interconnect RC'}
(out/'characterization.json').write_text(json.dumps(result,indent=2)+'\n')
def table(kind,source):
    rows=',\n        '.join('"'+', '.join(f'{v*1e9:.8f}' for v in row)+'"' for row in measures[source])
    return f'{kind} (timing_template) {{ values ({rows}); }}'
def arr(x):return ', '.join(map(str,x))
lib=f"""library ({cell_name}_tt) {{
 delay_model : table_lookup;
 time_unit : "1ns";
 voltage_unit : "1V";
 current_unit : "1mA";
 leakage_power_unit : "1nW";
 capacitive_load_unit (1,pf);
 nom_voltage : 1.8;
 nom_temperature : 25;
 nom_process : 1;
 operating_conditions(tt) {{ process : 1; voltage : 1.8; temperature : 25; }}
 default_operating_conditions : tt;
 input_threshold_pct_rise : 50;
 input_threshold_pct_fall : 50;
 output_threshold_pct_rise : 50;
 output_threshold_pct_fall : 50;
 slew_lower_threshold_pct_rise : 20;
 slew_upper_threshold_pct_rise : 80;
 slew_lower_threshold_pct_fall : 20;
 slew_upper_threshold_pct_fall : 80;
 slew_derate_from_library : 1.0;
 lu_table_template (timing_template) {{
 variable_1 : input_net_transition;
 variable_2 : total_output_net_capacitance;
 index_1 ("{arr(slews)}");
 index_2 ("{arr(loads)}");
 }}
 cell ({cell_name}) {{
 area : {spec['area_um2']};
 pg_pin({power}) {{ pg_type : primary_power; voltage_name : {power}; }}
 pg_pin({ground}) {{ pg_type : primary_ground; voltage_name : {ground}; }}
{body_pins}
 pin (A) {{ direction : input; capacitance : {cap_pf:.8f}; related_power_pin : {power}; related_ground_pin : {ground}; }}
 pin (Y) {{
 direction : output;
 function : "!A";
 max_capacitance : {max(loads)};
 related_power_pin : {power}; related_ground_pin : {ground};
 timing () {{
 related_pin : "A";
 timing_sense : negative_unate;
 timing_type : combinational;
 {table('cell_rise','tplh')}
 {table('cell_fall','tphl')}
 {table('rise_transition','trise')}
 {table('fall_transition','tfall')}
 }}
 }}
 }}
}}
"""
(out/f'{cell_name}.lib').write_text(lib)
print('Characterized',len(slews)*len(loads),'slew/load points; input capacitance',cap_pf,'pF.')
