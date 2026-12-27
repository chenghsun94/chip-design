"""Generate original layout geometry for the educational SKY130 inverter."""
import argparse
from pathlib import Path
import klayout.db as db

layout = db.Layout()
layout.dbu = 0.001
cell = layout.create_cell("custom_inv")
layers = dict(bound=(235,4), nwell=(64,20), diff=(65,20), tap=(65,44),
              nimp=(93,44), pimp=(94,20), poly=(66,20), licon=(66,44),
              npc=(95,20), li=(67,20), mcon=(67,44), met1=(68,20),
              pin=(68,16), text=(68,5), met2=(69,20), met3=(70,20),
              met4=(71,20), via1=(68,44), via2=(69,44), via3=(70,44),
              power_pin=(71,16), power_text=(71,5))
def rect(layer, x1,y1,x2,y2):
    cell.shapes(layout.layer(*layers[layer])).insert(db.Box(*(round(x/layout.dbu) for x in (x1,y1,x2,y2))))
def via(x,y):
    for layer,half in [('licon',.085),('li',.20),('mcon',.085),('met1',.25)]:
        rect(layer,x-half,y-half,x+half,y+half)
def port(name,x1,y1,x2,y2):
    rect('met1',x1,y1,x2,y2)
    rect('pin',x1,y1,x2,y2)
    cell.shapes(layout.layer(*layers['text'])).insert(db.Text(name,round((x1+x2)/2/layout.dbu),round((y1+y2)/2/layout.dbu)))
# Single 1.0um-wide PMOS and NMOS, L=0.20um; deliberately generous geometry.
rect('bound',0,0,32,36)
rect('nwell',1,6.2,9,10.8)
rect('diff',3,7,7,8);rect('pimp',2.8,6.8,7.2,8.2)
rect('diff',3,3,7,4);rect('nimp',2.8,2.8,7.2,4.2)
rect('tap',1.6,9.1,2.4,9.9);rect('nimp',1.4,8.9,2.6,10.1)
rect('tap',1.6,1.4,2.4,2.2);rect('pimp',1.4,1.2,2.6,2.4)
# Continuous common polysilicon gate and field contact.
rect('poly',4.9,2.5,5.1,8.5)
rect('poly',4.7,5.1,5.3,5.7)
rect('npc',4.7,5.1,5.3,5.7)
for x,y in [(3.7,3.5),(6.3,3.5),(3.7,7.5),(6.3,7.5),(2.0,9.5),(2.0,1.8),(5.0,5.4)]: via(x,y)
# Connect drain outputs, gate input, source and substrate ties.
rect('met1',6.05,3.25,6.55,7.75)
rect('met1',1.0,5.15,5.25,5.65)
rect('met1',3.45,7.25,3.95,10)
rect('met1',1.75,9.25,3.95,9.75)
rect('met1',3.45,1.0,3.95,3.75)
rect('met1',1.75,1.55,3.95,2.05)
port('A',0.9,5.15,1.5,5.65)
port('Y',6.05,5.15,6.65,5.65)
port('VDD',3.35,9.75,4.05,10.25)
port('VSS',3.35,.75,4.05,1.25)
# Bring power to met4 stripes so the parent block can connect the sky130
# macro PDN on met5. Make the block larger than one parent stripe pitch.
rect('met1',1.5,9.55,4.05,10.45)
rect('met1',3.35,.55,8.5,1.75)
for name,x,y in [('VDD',1.8,10.0),('VSS',8.2,1.0)]:
    rect('met1',x-.45,y-.45,x+.45,y+.45)
    for layer,half in [('via1',.075),('met2',.45),('via2',.10),('met3',.45),('via3',.10)]:
        rect(layer,x-half,y-half,x+half,y+half)
    rect('met4',x-.8,.4,x+.8,35.6)
    rect('power_pin',x-.8,.4,x+.8,35.6)
    cell.shapes(layout.layer(*layers['power_text'])).insert(db.Text(name,round(x/layout.dbu),round(y/layout.dbu)))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', required=True, type=Path)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
layout.write(str(args.out/'custom_inv.gds'))
