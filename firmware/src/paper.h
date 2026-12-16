// Foglio del plotter in formato RGB111 a piani di bit.
// Memoria del foglio ("store"):
//  - senza PSRAM: buffer circolare in SRAM (~32 cm), letto direttamente dal video;
//  - con PSRAM (8 MB, ~7 m): le righe stanno in PSRAM e la SRAM fa da cache
//    delle righe visibili, cosi' il core del video legge solo SRAM.
// Le righe che escono dalla memoria possono essere salvate su microSD (spool).
#ifndef PAPER_H
#define PAPER_H

#include <stdbool.h>
#include <stdint.h>

#define SCREEN_W 640
#define SCREEN_H 480
#define PAPER_W 570                         // passi motore X (0,2 mm l'uno)
#define PAPER_X0 ((SCREEN_W - PAPER_W) / 2) // margine sinistro sullo schermo
#define ROW_PLANE_BYTES (SCREEN_W / 8)      // 80 byte per piano
#define ROW_BYTES (3 * ROW_PLANE_BYTES)     // piani: 0 blu, 1 verde, 2 rosso
#ifndef RING_ROWS
#define RING_ROWS 1600 // righe in SRAM (~32 cm, oppure cache del video con la PSRAM)
#endif

// colori RGB111 (bit0 blu, bit1 verde, bit2 rosso)
#define C_BLACK 0
#define C_BLUE 1
#define C_GREEN 2
#define C_RED 4
#define C_WHITE 7

// offset (come nell'emulatore per PC)
#define MOT_OFF_X 550
#define MOT_OFF_Y 240

typedef struct {
  int32_t head_x, head_y;   // posizione penna in coordinate foglio
  bool pen_down;
  uint8_t pen_rgb;
  int32_t max_y;            // ultima riga inizializzata
  int32_t sheet_top;        // prima riga del foglio corrente
  int32_t ink_min, ink_max; // righe con inchiostro (foglio corrente), ink_min>ink_max = vuoto
  int32_t store_rows;       // righe conservabili in memoria
  bool psram;               // memoria del foglio in PSRAM
  // spool su microSD (gestito da main.c)
  int32_t spool_upto;       // righe < spool_upto gia' scritte sul file temporaneo
  int32_t dirty_min;        // riga piu' bassa modificata dopo essere stata scritta
} paper_t;

extern paper_t paper;
extern uint8_t paper_white_row[ROW_BYTES];

void paper_init(uint8_t *psram_base, uint32_t psram_bytes);
void paper_new_sheet(void);
// stato dal plotter emulato (coordinate motori)
void paper_state(int32_t x, int32_t y, bool pen_down, uint8_t color_idx);
// riga piu' vecchia ancora in memoria
static inline int32_t paper_min_valid(void) {
  int32_t m = paper.max_y - paper.store_rows + 1;
  return m > paper.sheet_top ? m : paper.sheet_top;
}
// riga per il video (sempre in SRAM), NULL = bianca
const uint8_t *paper_row(int32_t y);
// riga in memoria (SRAM o PSRAM), NULL se non piu' in memoria
const uint8_t *paper_store_row(int32_t y);
// con la PSRAM: carica in cache le righe visibili (core 0, a ogni giro)
void paper_cache_view(int32_t view_top);
// colore RGB111 del pixel di carta x (0..PAPER_W-1) nella riga data
static inline uint8_t paper_pixel(const uint8_t *row, int x) {
  int sx = x + PAPER_X0;
  uint8_t m = 1u << (sx & 7);
  int b = sx >> 3;
  return ((row[b] & m) ? 1 : 0) | ((row[ROW_PLANE_BYTES + b] & m) ? 2 : 0) |
         ((row[2 * ROW_PLANE_BYTES + b] & m) ? 4 : 0);
}

#endif
