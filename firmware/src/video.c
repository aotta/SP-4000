// Uscita DVI 640x480@60 Hz sul core 1, in RGB111 a piani di bit.
// La scheda RP2350-PiZero collega l'HDMI ai GPIO 32-39, quindi si usa
// PicoDVI (serializzatore PIO) con gpio_base 16, non l'HSTX.
#include "video.h"
#include <string.h>
#include "pico/multicore.h"
#include "hardware/pio.h"
#include "hardware/irq.h"
#include "dvi.h"
#include "dvi_serialiser.h"
#include "tmds_encode.h"
#include "paper.h"
#include "font_8x8.h"

view_t view;
static struct dvi_inst dvi0;

// HDMI della RP2350-PiZero: D2 = 32/33, D1 = 34/35, D0 = 36/37, CLK = 38/39 (P sul pin pari)
static const struct dvi_serialiser_cfg pizero_dvi_cfg = {
    .pio = pio0,
    .sm_tmds = {0, 1, 2},
    .pins_tmds = {36, 34, 32},
    .pins_clk = 38,
    .invert_diffpairs = false};

static uint32_t __attribute__((aligned(4))) scan[ROW_BYTES / 4];

static inline void put_px(uint8_t *row, int x, uint8_t rgb) {
  if (x < 0 || x >= SCREEN_W)
    return;
  uint8_t m = 1u << (x & 7);
  int b = x >> 3;
  for (int p = 0; p < 3; p++) {
    if (rgb & (1u << p))
      row[p * ROW_PLANE_BYTES + b] |= m;
    else
      row[p * ROW_PLANE_BYTES + b] &= ~m;
  }
}

#define STATUS_H 12
#define STATUS_Y 24      // 24 righe sotto il bordo superiore
#define STATUS_COL0 4    // 32 pixel dal bordo sinistro
#define STATUS_COLS 72
#define MARK_R 5

static void __not_in_flash_func(render_line)(int y) {
  uint8_t *row = (uint8_t *)scan;
  int32_t top = view.view_top;
  if (y >= STATUS_Y && y < STATUS_Y + STATUS_H && view.status[0]) {
    // riga di stato in alto, lontana dai bordi (molti display tagliano i bordi)
    memset(row, 0, ROW_BYTES);
    int fy = y - STATUS_Y - 2;
    if (fy >= 0 && fy < 8) {
      for (int i = 0; i < STATUS_COLS && view.status[i]; i++) {
        char c = view.status[i];
        if (c < 32 || c > 126)
          c = '?';
        uint8_t bits = font_8x8[(c - 32) + fy * 95];
        for (int p = 0; p < 3; p++)
          row[p * ROW_PLANE_BYTES + STATUS_COL0 + i] = bits;
      }
    }
    return;
  }
  const uint8_t *src = paper_row(top + y);
  memcpy(row, src ? src : paper_white_row, ROW_BYTES);
  if (view.show_marker) {
    int dy = (paper.head_y - top) - y;
    if (dy >= -MARK_R && dy <= MARK_R) {
      int hx = paper.head_x + PAPER_X0;
      for (int dx = -MARK_R; dx <= MARK_R; dx++)
        if (dx * dx + dy * dy <= MARK_R * MARK_R)
          put_px(row, hx + dx, paper.pen_rgb == C_WHITE ? C_BLACK : paper.pen_rgb);
    }
  }
}

static void __not_in_flash_func(core1_main)(void) {
  dvi_register_irqs_this_core(&dvi0, DMA_IRQ_0);
  dvi_start(&dvi0);
  while (true) {
    for (int y = 0; y < SCREEN_H; ++y) {
      uint32_t *tmdsbuf;
      render_line(y);
      queue_remove_blocking_u32(&dvi0.q_tmds_free, &tmdsbuf);
      for (int p = 0; p < 3; ++p)
        tmds_encode_1bpp(scan + p * (ROW_PLANE_BYTES / 4),
                         tmdsbuf + p * SCREEN_W / DVI_SYMBOLS_PER_WORD, SCREEN_W);
      queue_add_blocking_u32(&dvi0.q_tmds_valid, &tmdsbuf);
    }
  }
}

void video_init(void) {
  pio_set_gpio_base(pio0, 16); // i GPIO 32-39 sono raggiungibili solo con base 16
  dvi0.timing = &dvi_timing_640x480p_60hz;
  dvi0.ser_cfg = pizero_dvi_cfg;
  dvi_init(&dvi0, next_striped_spin_lock_num(), next_striped_spin_lock_num());
}

void video_start(void) { multicore_launch_core1(core1_main); }

void video_set_status(const char *s) {
  int i = 0;
  for (; s && s[i] && i < 80; i++)
    view.status[i] = s[i];
  view.status[i] = 0;
}
