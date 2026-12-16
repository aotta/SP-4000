# Firmware SP-400 Emulator per Waveshare RP2350-PiZero

Emula il plotter Sega SP-400 (sp400emu di Fabio Dalla Libera) e mostra il foglio
sull'uscita HDMI della RP2350-PiZero, con il HAT SP400 (DB9 per il cavo originale).

## Installazione
1. Tieni premuto il pulsante **BOOT** della PiZero e collega l'USB-C "USB" al PC.
2. Compare un disco chiamato **RP2350**: copiaci sopra `sp400_pizero.uf2`.
3. La scheda si riavvia da sola. Sul display deve comparire il foglio bianco
   con i margini neri e la scritta "SP-400 EMULATOR pronto"; poco dopo il
   plotter emulato disegna i quattro quadratini di prova dei colori.

## Collegamenti (HAT)
| Segnale | GPIO | Note |
|---|---|---|
| DATA dall'SC-3000 | 5 (UART1 RX) | 4800 8N1, invertito via software |
| BUSY verso l'SC-3000 | 17 | alto = occupato |
| LED BUSY | 23 | |
| COLORE / NUOVO FOGLIO / SALVA | 15 / 6 / 13 | verso massa, pull-up interni |
| HDMI | 32-39 | PicoDVI su PIO, 640x480 60 Hz |
| microSD | 30, 31, 40, 43 | SPI1 |

## Pulsanti
| Pulsante | Tocco | Tenuto |
|---|---|---|
| COLORE | penna successiva (come sul plotter) | scorre indietro sul foglio (più veloce dopo 2,5 s) |
| NUOVO FOGLIO | se stai scorrendo: torna alla penna; altrimenti: foglio nuovo | avanzamento carta (PAPER FEED) finché resta premuto |
| COLORE + NUOVO FOGLIO | | 3 s: reset del plotter (6805) + foglio nuovo |
| SALVA | salva PDF | 2 s: salva PDF + BMP |
| SALVA + COLORE | turbo on/off: il plotter emulato va alla massima velocità della scheda, mostrata in alto (es. "TURBO x2.5" = 2,5 volte sp400emu su PC) | |

I file vanno nella radice della microSD come `SP400001.PDF`, `SP400001.BMP`, ...
in scala reale (1 passo = 0,2 mm, larghezza 114 mm). La microSD deve essere
FAT32 o exFAT.

## Testo e listati
Con la microSD inserita, tutto il testo che il plotter riceve in modo testo
(dopo `CHR$(17)`, o senza aver mai mandato `CHR$(18)`) viene raccolto per il
foglio corrente. SALVA crea anche `SP400nnn.BAS` (se quasi tutte le righe
cominciano con un numero, come con `LLIST`) oppure `SP400nnn.TXT`, con righe
complete e a capo in formato Windows. I comandi grafici non vengono inclusi; i
caratteri grafici Sega diventano `?`.

## Fogli lunghi
- **Memoria:** senza PSRAM restano in memoria (e si possono scorrere) circa gli
  ultimi 32 cm; con una PSRAM da 8 MB saldata sulla PiZero (U1, SOP-8, ad es.
  APS6404L-3SQR) circa 7 m. Il firmware la riconosce da solo all'avvio
  (messaggio "foglio in memoria: ... cm (PSRAM)").
- **microSD:** con la scheda inserita, le righe che stanno per uscire dalla
  memoria vengono scritte via via nel file temporaneo `SP400TMP.RAW`. Così SALVA
  produce il PDF/BMP del foglio intero, di qualsiasi lunghezza.
- Il file temporaneo si azzera a ogni NUOVO FOGLIO (e al reset del plotter).
- Se la microSD viene inserita a stampa iniziata, il foglio completo parte dal
  primo salvataggio in poi.

## Messaggi
La riga dei messaggi in alto sparisce dopo qualche secondo (anche le
indicazioni TURBO e SCORRIMENTO compaiono solo all'inizio).

## Diagnostica
Collegando l'USB-C "USB" al PC compare una porta seriale (115200, qualsiasi
terminale): ogni 5 secondi il firmware stampa la velocità dell'emulazione
rispetto a sp400emu su PC (100% = stessa velocità) e i byte ricevuti dall'SC-3000.

## Compilazione
- Pico SDK 2.1.1, toolchain arm-none-eabi-gcc 14.
- `libdvi/` è PicoDVI di Luke Wren (BSD-3) con una modifica: maschere dei pin a
  64 bit in `dvi_serialiser.pio`, perché sulla RP2350B i pin HDMI sono >= 32.
- `emu/` è m68emu (Apache 2.0) con il timer e i motori di sp400emu.
- `fatfs/` è FatFs R0.16 di ChaN.
- `src/rom.c` contiene la ROM dell'HD6805V1 dell'SP-400: solo per uso personale.

```
export PICO_SDK_PATH=/percorso/pico-sdk
mkdir build && cd build
cmake .. && make
```
