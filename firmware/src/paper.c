#include "paper.h"
#include <string.h>

paper_t paper;
uint8_t __attribute__((aligned(4))) paper_white_row[ROW_BYTES];
static uint8_t __attribute__((aligned(4))) ring[RING_ROWS][ROW_BYTES];
static int32_t ring_tag[RING_ROWS]; // con la PSRAM: riga contenuta in ciascuno slot
static uint8_t *psram_rows;         // NULL = niente PSRAM

static const uint8_t pen_rgb_tab[4] = {C_BLACK, C_RED, C_GREEN, C_BLUE};

#define NO_TAG INT32_MIN

// riga vuota: carta bianca tra i margini, margini neri
static void make_blank(uint8_t *row) {
  memset(row, 0, ROW_BYTES);
  for (int x = PAPER_X0; x < PAPER_X0 + PAPER_W; x++)
    for (int p = 0; p < 3; p++)
      row[p * ROW_PLANE_BYTES + (x >> 3)] |= 1u << (x & 7);
}

static inline uint32_t slot_of(int32_t y) { return (uint32_t)y % RING_ROWS; }

// riga y nella memoria del foglio (y deve essere >= 0)
static inline uint8_t *store_ptr(int32_t y) {
  if (psram_rows)
    return psram_rows + (size_t)((uint32_t)y % (uint32_t)paper.store_rows) * ROW_BYTES;
  return ring[slot_of(y)];
}

// prepara le righe fino a y (le piu' vecchie escono dalla memoria)
static void ensure_rows(int32_t y) {
  if (y <= paper.max_y)
    return;
  int32_t from = paper.max_y + 1;
  if (y - from >= paper.store_rows)
    from = y - paper.store_rows + 1;
  for (int32_t r = from; r <= y; r++) {
    memcpy(store_ptr(r), paper_white_row, ROW_BYTES);
    if (psram_rows) {
      uint32_t s = slot_of(r);
      if (ring_tag[s] == r) memcpy(ring[s], paper_white_row, ROW_BYTES);
    }
  }
  paper.max_y = y;
}

void paper_init(uint8_t *psram_base, uint32_t psram_bytes) {
  make_blank(paper_white_row);
  memset(&paper, 0, sizeof(paper));
  psram_rows = NULL;
  paper.store_rows = RING_ROWS;
  if (psram_base && psram_bytes / ROW_BYTES > 2 * RING_ROWS) {
    psram_rows = psram_base;
    paper.store_rows = (int32_t)(psram_bytes / ROW_BYTES);
    paper.psram = true;
  }
  for (int i = 0; i < RING_ROWS; i++) {
    ring_tag[i] = NO_TAG;
    memcpy(ring[i], paper_white_row, ROW_BYTES);
  }
  paper.head_x = MOT_OFF_X;
  paper.head_y = MOT_OFF_Y;
  paper.pen_rgb = C_BLACK;
  paper.max_y = -1;
  paper.sheet_top = 0;
  paper.ink_min = 1;
  paper.ink_max = 0;
  paper.spool_upto = 0;
  paper.dirty_min = INT32_MAX;
  ensure_rows(SCREEN_H);
}

void paper_new_sheet(void) {
  // il nuovo foglio parte mezza schermata sopra la penna
  int32_t top = paper.head_y - MOT_OFF_Y;
  if (top < 0)
    top = 0;
  for (int32_t r = paper_min_valid(); r <= paper.max_y; r++)
    if (r >= top)
      memcpy(store_ptr(r), paper_white_row, ROW_BYTES);
  if (psram_rows) {
    for (int i = 0; i < RING_ROWS; i++)
      if (ring_tag[i] >= top) memcpy(ring[i], paper_white_row, ROW_BYTES);
  }
  paper.sheet_top = top;
  paper.ink_min = 1;
  paper.ink_max = 0;
  paper.spool_upto = top;
  paper.dirty_min = INT32_MAX;
}

static void plot(int32_t x, int32_t y, uint8_t rgb) {
  if (x < 0 || x >= PAPER_W || y < paper_min_valid())
    return;
  ensure_rows(y);
  int sx = x + PAPER_X0;
  uint8_t m = 1u << (sx & 7);
  int b = sx >> 3;
  uint8_t *rows[2] = {store_ptr(y), NULL};
  if (psram_rows && ring_tag[slot_of(y)] == y) rows[1] = ring[slot_of(y)];
  for (int k = 0; k < 2 && rows[k]; k++) {
    uint8_t *row = rows[k];
    for (int p = 0; p < 3; p++) {
      if (rgb & (1u << p))
        row[p * ROW_PLANE_BYTES + b] |= m;
      else
        row[p * ROW_PLANE_BYTES + b] &= ~m;
    }
  }
  if (paper.ink_min > paper.ink_max) {
    paper.ink_min = paper.ink_max = y;
  } else {
    if (y < paper.ink_min) paper.ink_min = y;
    if (y > paper.ink_max) paper.ink_max = y;
  }
  // riga gia' salvata sulla microSD: andra' riscritta
  if (y < paper.spool_upto && y < paper.dirty_min)
    paper.dirty_min = y;
}

void paper_state(int32_t x, int32_t y, bool pen_down, uint8_t color_idx) {
  paper.head_x = MOT_OFF_X + x;
  paper.head_y = MOT_OFF_Y + y;
  paper.pen_down = pen_down;
  paper.pen_rgb = pen_rgb_tab[color_idx & 3];
  // la carta avanzata va preparata subito (anche senza inchiostro)
  if (paper.head_y + SCREEN_H / 2 > paper.max_y)
    ensure_rows(paper.head_y + SCREEN_H / 2);
  if (pen_down)
    plot(paper.head_x, paper.head_y, paper.pen_rgb);
}

const uint8_t *paper_store_row(int32_t y) {
  if (y < paper_min_valid() || y > paper.max_y)
    return NULL;
  return store_ptr(y);
}

const uint8_t *paper_row(int32_t y) {
  if (!psram_rows)
    return paper_store_row(y);
  if (y < 0)
    return NULL;
  uint32_t s = slot_of(y);
  return ring_tag[s] == y ? ring[s] : NULL;
}

void paper_cache_view(int32_t view_top) {
  if (!psram_rows)
    return;
  for (int32_t y = view_top; y < view_top + SCREEN_H; y++) {
    if (y < 0)
      continue;
    uint32_t s = slot_of(y);
    if (ring_tag[s] == y)
      continue;
    const uint8_t *src = paper_store_row(y);
    ring_tag[s] = NO_TAG; // il video non legge lo slot mentre cambia
    memcpy(ring[s], src ? src : paper_white_row, ROW_BYTES);
    ring_tag[s] = y;
  }
}
