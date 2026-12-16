# HAT SP-400 per Waveshare RP2350-PiZero

Progetto KiCad dell'HAT: DB9 per il cavo originale del plotter, pulsanti COLORE / NUOVO / SALVA,
LED BUSY e J3 (alimentazione 5 V: piazzola tonda = +5 V, quadrata = GND).

- `SP400_HAT.kicad_sch`, `SP400_HAT.kicad_pcb`, `SP400_HAT.kicad_pro`: progetto KiCad.
- `gen_hat.py`, `genpcb_hat.py`, `symlib.py`, `fpinfo.py`, `netlist.json`: script che generano schema e PCB.
- `production/`: Gerber, BOM e CPL pronti per JLCPCB.

Montaggio: l'HAT sporge verso l'esterno, dal lato opposto a HDMI e USB della PiZero.
Il pin 1 del connettore a 40 pin è la piazzola quadrata sul pin 3V3.
