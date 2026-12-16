# SP-4000 – emulatore del plotter Sega SP-400 per SC-3000

Un emulatore hardware del plotter a 4 colori **Sega SP-400** per il **Sega SC-3000**.
Si collega alla porta stampante dell'SC-3000 con il cavo originale (DB9) e disegna il
foglio in tempo reale su un display HDMI, invece che su carta. I disegni e i listati
si salvano su microSD in PDF, BMP e testo.

Il cuore dell'emulazione è [**sp400emu**](https://github.com/fabiodl/sp400emu) di
**Fabio Dalla Libera**: esegue la vera ROM dell'HD6805 del plotter. Qui è portato su
una **Waveshare RP2350-PiZero** con un HAT dedicato e un case stampato in 3D.

*English: hardware emulator of the Sega SP-400 4-colour plotter for the Sega SC-3000,
based on Fabio Dalla Libera's sp400emu, running on a Waveshare RP2350-PiZero with a
custom HAT, HDMI output, microSD export (PDF/BMP/BAS) and a 3D-printed case.*

![Accensione: il plotter emulato inizializza le quattro penne](docs/img/01_accensione_penne.jpg)

## In azione

| | |
|---|---|
| ![SC-3000 con il plotter emulato](docs/img/04_postazione.jpg) | ![SF-8000](docs/img/02_sf8000.jpg) |
| La postazione: SC-3000, monitor e plotter emulato | L'SF-8000 avvia il Disk BASIC dalla scheda SD |
| ![PI GRAPH](docs/img/03_pi_graph.jpg) | ![LLIST salvato su microSD](docs/img/06_llist_salvato.jpg) |
| `DEMO1.BAS` (PI GRAPH) dal manuale dell'SP-400 | `LLIST`: il listato viene salvato in PDF e `.BAS` |

![SC-3000 con SF-8000 e il plotter](docs/img/05_sc3000_sf8000.jpg)

Nelle prove l'SC-3000 usa l'**SF-8000 Ultimate Control Station**, che carica dischi e
cartucce da scheda SD.

<!-- Video: aggiungere qui il link YouTube -->

## Caratteristiche
- Emulazione completa dell'HD6805 con la ROM originale: stessi comandi, stessi caratteri,
  stesse velocità. Il modo **TURBO** va circa 2,5 volte più veloce di sp400emu su PC.
- Uscita HDMI 640×480 (PicoDVI), foglio a colori con scorrimento automatico che segue la penna.
- Pulsanti per cambiare colore, foglio nuovo, avanzamento carta, scorrimento indietro e salvataggio.
- Salvataggio su microSD in **PDF** e **BMP** in scala reale (1 passo = 0,2 mm).
- Il testo stampato (ad es. `LLIST`) viene salvato anche come **`.BAS`** o **`.TXT`**.
- Fogli lunghi: circa 32 cm in RAM, circa 7 m con una PSRAM opzionale da 8 MB. Con la
  microSD, il foglio intero viene salvato in continuo, di qualsiasi lunghezza.

Dettagli su pulsanti, file e compilazione: [`firmware/LEGGIMI.md`](firmware/LEGGIMI.md).

## Contenuto della repository

| Cartella | Contenuto |
|---|---|
| [`firmware/`](firmware) | Firmware per RP2350-PiZero (Pico SDK). `sp400_pizero.uf2` è già compilato. |
| [`hat/`](hat) | HAT in KiCad: schema, PCB, script di generazione, Gerber, BOM e CPL per JLCPCB. |
| [`case/`](case) | Case stampabile in 3D (generato in Python): STL pronti, anteprime e istruzioni. |
| [`basic/`](basic) | Demo e esempi dei comandi dal manuale dell'SP-400, in BASIC (testo). |
| [`floppy/`](floppy) | `make_sf7.py`: tokenizza i `.bas` e crea immagini floppy SF-7000 (`.sf7`). |

## Hardware
- **Waveshare RP2350-PiZero** (RP2350B, HDMI, microSD, PSRAM opzionale).
- **HAT SP-400**: DB9 per il cavo originale, 3 pulsanti (COLORE, NUOVO, SALVA), LED BUSY
  e J3 per alimentare la scheda a 5 V.
- Display 8" 1024×768 con scheda HDMI RTD2660H.
- Presa USB-C da pannello per l'alimentazione (V e G su J3, in parallelo al display).

| Segnale | GPIO |
|---|---|
| DATA dall'SC-3000 (UART1 RX, 4800 baud, invertito) | 5 |
| BUSY verso l'SC-3000 | 17 |
| LED | 23 |
| COLORE / NUOVO / SALVA | 15 / 6 / 13 |

## Case 3D
Il case è pensato per piatti piccoli (circa 100×105 mm): la cornice e il retro sono in
quattro pezzi ciascuno, uniti con inserti filettati M2. Lo schermo è inclinato all'indietro
di 30°, e la PiZero con l'HAT sta in una "gobba" sul retro. Istruzioni di montaggio in
[`case/LEGGIMI.md`](case/LEGGIMI.md).

![Case montato (rendering)](docs/img/case_render.png)

## Riconoscimenti e licenze
- [**sp400emu**](https://github.com/fabiodl/sp400emu) di Fabio Dalla Libera (GPL-3.0): emulazione del plotter.
- **m68emu** (Apache-2.0) in `firmware/emu/`.
- **PicoDVI** di Luke Wren (BSD-3-Clause) in `firmware/libdvi/`, con maschere dei pin a 64 bit per la RP2350B.
- **FatFs** di ChaN in `firmware/fatfs/`.
- Driver PSRAM di SparkFun (MIT) in `firmware/psram/`.

Il codice di questo progetto è distribuito con licenza **GPL-3.0** (vedi [`LICENSE`](LICENSE)),
come sp400emu. Le librerie di terze parti mantengono le proprie licenze.

`firmware/src/rom.c` contiene il dump della ROM dell'HD6805V1 dell'SP-400 (di HoverEel /
C. MacDonald). È © Sega e incluso solo per uso personale e di studio. Le immagini del
Disk BASIC non sono incluse.
