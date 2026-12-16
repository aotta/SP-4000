// SP-400 Emulator - firmware per Waveshare RP2350-PiZero + HAT SP400
// Riceve i dati della porta stampante del Sega SC-3000, emula il plotter
// SP-400 (sp400emu di Fabio Dalla Libera) e mostra il foglio in HDMI.
#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/irq.h"
#include "hardware/uart.h"
#include "hardware/vreg.h"
#include "hardware/structs/bus_ctrl.h"
#include "sp400sys.h"
#include "paper.h"
#include "video.h"
#include "export.h"
#include "ff.h"
#include "sfe_psram.h"
#include "spool.h"
#include "textcap.h"
#include "hardware/regs/addressmap.h"

// ---- pin del HAT ----
#define PIN_DATA 5       // UART1 RX, dato SC-3000 (invertito)
#define PIN_BUSY 17      // uscita BUSY verso l'SC-3000 (alto = occupato)
#define PIN_LED 23       // LED BUSY
#define PIN_SW_COLORE 15
#define PIN_SW_NUOVO 6
#define PIN_SW_SALVA 13

extern const uint8_t sp400_rom[4096];

static sp400_t plotter;

// ---- ricezione seriale (4800 8N1) ----
#define RXBUF 1024
static volatile uint8_t rxbuf[RXBUF];
static volatile uint32_t rx_head, rx_tail;
static volatile bool plotter_busy = false;

static inline bool rx_empty(void) { return rx_head == rx_tail; }

static inline void update_busy_pin(void) {
  // pronto = nessun dato in coda e 6805 libero (come Board::isBusy del PC)
  bool busy = !rx_empty() || plotter_busy;
  gpio_put(PIN_BUSY, busy);
  gpio_put(PIN_LED, busy);
}

static void __not_in_flash_func(on_uart_rx)(void) {
  while (uart_is_readable(uart1)) {
    uint8_t c = uart_getc(uart1);
    uint32_t n = (rx_head + 1) % RXBUF;
    if (n != rx_tail) {
      rxbuf[rx_head] = c;
      rx_head = n;
    }
  }
  gpio_put(PIN_BUSY, 1); // subito occupato: c'e' un byte da passare al 6805
  gpio_put(PIN_LED, 1);
}

static void serial_init(void) {
  uart_init(uart1, 4800);
  uart_set_format(uart1, 8, 1, UART_PARITY_NONE);
  uart_set_fifo_enabled(uart1, true);
  gpio_set_function(PIN_DATA, GPIO_FUNC_UART);
  gpio_set_inover(PIN_DATA, GPIO_OVERRIDE_INVERT); // l'SC-3000 trasmette invertito
  gpio_set_pulls(PIN_DATA, false, false);          // c'e' gia' R2 47k verso massa
  irq_set_exclusive_handler(UART1_IRQ, on_uart_rx);
  irq_set_enabled(UART1_IRQ, true);
  uart_set_irq_enables(uart1, true, false);
}

// ---- vista e messaggi ----
static bool follow = true;
static int32_t view_top;
static char msg[81];
static absolute_time_t msg_until;
static bool turbo = false;
static bool feeding = false; // NUOVO FOGLIO tenuto: avanzamento carta
static int speed_pct = 100; // velocita' misurata, % rispetto a sp400emu su PC

static void show_msg(const char *s, int ms) {
  strncpy(msg, s, 80);
  msg[80] = 0;
  msg_until = make_timeout_time_ms(ms);
}

// ogni messaggio resta visibile al massimo STATUS_MS, poi la riga in alto sparisce
#define STATUS_MS 6000
static absolute_time_t scroll_msg_until, turbo_msg_until;

static void refresh_status(void) {
  char s[81] = "";
  absolute_time_t now = get_absolute_time();
  if (absolute_time_diff_us(now, msg_until) > 0) {
    strcpy(s, msg);
  } else if (!follow && absolute_time_diff_us(now, scroll_msg_until) > 0) {
    strcpy(s, "SCORRIMENTO - premi NUOVO FOGLIO per tornare alla penna");
  } else if (feeding) {
    strcpy(s, "AVANZAMENTO CARTA");
  }
  if (turbo && absolute_time_diff_us(now, turbo_msg_until) > 0) {
    char t[24];
    snprintf(t, sizeof t, "%sTURBO x%d.%d", s[0] ? "  " : "", speed_pct / 100, (speed_pct % 100) / 10);
    strncat(s, t, 80 - strlen(s));
  }
  video_set_status(s);
}

// fascia dello schermo in cui la penna puo' muoversi senza far scorrere la vista:
// cosi' i piccoli spostamenti su/giu' mentre scrive i caratteri non fanno "ballare" l'immagine
#define FOLLOW_BAND_TOP (SCREEN_H / 2 - 80)
#define FOLLOW_BAND_BOT (SCREEN_H / 2 + 40)

static void update_view(void) {
  int32_t pen_top = paper.head_y - SCREEN_H / 2;
  if (follow) {
    int32_t py = paper.head_y - view_top; // posizione della penna sullo schermo
    if (py > FOLLOW_BAND_BOT) view_top = paper.head_y - FOLLOW_BAND_BOT;
    else if (py < FOLLOW_BAND_TOP) view_top = paper.head_y - FOLLOW_BAND_TOP;
    if (view_top < 0) view_top = 0;
  } else {
    int32_t lo = paper_min_valid();
    if (paper.ink_min <= paper.ink_max && paper.ink_min - 20 > lo)
      lo = paper.ink_min - 20;
    if (view_top < lo) view_top = lo;
    if (view_top >= pen_top) { view_top = pen_top; follow = true; }
  }
  view.view_top = view_top;
}

// ---- microSD: file temporaneo del foglio corrente (spool.c) e salvataggio ----
static FATFS fs;
static bool sd_mounted = false;

static bool sd_mount(void) {
  if (!sd_mounted)
    sd_mounted = f_mount(&fs, "", 1) == FR_OK;
  return sd_mounted;
}
static void sd_lost(void) { sd_mounted = false; }
static void spool_msg(const char *m) { show_msg(m, 5000); }

static bool fat_write(void *h, const void *d, uint32_t n) {
  UINT bw;
  return f_write((FIL *)h, d, n, &bw) == FR_OK && bw == n;
}

static bool save_file(const char *name, bool pdf, int32_t y0, int32_t y1) {
  FIL f;
  if (f_open(&f, name, FA_CREATE_NEW | FA_WRITE) != FR_OK) return false;
  out_t o = {.h = &f, .write = fat_write};
  bool ok = pdf ? export_pdf(&o, y0, y1) : export_bmp(&o, y0, y1);
  if (f_close(&f) != FR_OK) ok = false;
  return ok;
}

static void save(bool with_bmp) {
  int32_t y0, y1;
  if (!export_range(&y0, &y1)) { show_msg("FOGLIO VUOTO: niente da salvare", 3000); return; }
  video_set_status("SALVATAGGIO IN CORSO...");
  if (!sd_mount()) { show_msg("ERRORE: microSD assente o non leggibile (FAT32/exFAT)", 5000); return; }
  spool_tick(); // file temporaneo aggiornato prima di leggerlo
  char pdf[16], bmp[16];
  int n;
  FILINFO fi;
  for (n = 1; n < 1000; n++) {
    snprintf(pdf, sizeof pdf, "SP400%03d.PDF", n);
    snprintf(bmp, sizeof bmp, "SP400%03d.BMP", n);
    if (f_stat(pdf, &fi) != FR_OK && f_stat(bmp, &fi) != FR_OK) break;
  }
  bool ok = n < 1000 && save_file(pdf, true, y0, y1);
  if (ok && with_bmp) ok = save_file(bmp, false, y0, y1);
  char txt[16] = "";
  if (ok) {
    snprintf(txt, sizeof txt, "SP400%03d", n);
    if (!textcap_save(txt)) txt[0] = 0; // nessun testo ricevuto: niente file
  }
  char s[81];
  if (ok) {
    snprintf(s, sizeof s, "SALVATO %s%s%s%s%s (%d cm)", pdf, with_bmp ? " + " : "", with_bmp ? bmp : "",
             txt[0] ? " + " : "", txt, (int)((y1 - y0 + 1) / 50));
  } else {
    snprintf(s, sizeof s, "ERRORE DI SCRITTURA SU microSD");
    sd_mounted = false;
    spool_stop();
  }
  // microSD inserita solo adesso: da qui in poi si salva anche il resto del foglio
  if (ok && !spool_active()) spool_start(paper_min_valid(), sd_mount);
  if (ok && !textcap_active()) textcap_start(sd_mount);
  show_msg(s, 5000);
}

// ---- pulsanti ----
typedef struct {
  uint pin;
  bool down;
  bool consumed;      // gia' usato in una combinazione
  absolute_time_t since;
} button_t;

static button_t b_col = {PIN_SW_COLORE}, b_new = {PIN_SW_NUOVO}, b_save = {PIN_SW_SALVA};
static int color_press_slices = 0; // durata della pressione "COLORE" verso il 6805
static bool want_new_sheet = false, want_reset = false, want_save = false, want_bmp = false;
static bool reset_armed = false;

static int held_ms(button_t *b) {
  return (int)(absolute_time_diff_us(b->since, get_absolute_time()) / 1000);
}

// restituisce true al rilascio
static bool poll_button(button_t *b) {
  bool d = !gpio_get(b->pin);
  if (d && !b->down) {
    b->down = true;
    b->consumed = false;
    b->since = get_absolute_time();
  } else if (!d && b->down) {
    if (held_ms(b) < 30) { b->down = false; return false; } // rimbalzo
    b->down = false;
    return true;
  }
  return false;
}

static void handle_buttons(void) {
  bool r_col = poll_button(&b_col);
  bool r_new = poll_button(&b_new);
  bool r_save = poll_button(&b_save);

  // SALVA + COLORE: turbo on/off
  if (b_save.down && b_col.down && !b_col.consumed) {
    turbo = !turbo;
    turbo_msg_until = make_timeout_time_ms(STATUS_MS);
    b_col.consumed = b_save.consumed = true;
    show_msg(turbo ? "TURBO ATTIVO" : "VELOCITA' NORMALE", 2000);
  }

  // COLORE: tocco = penna successiva, tenuto = scorre indietro sul foglio
  if (b_col.down && !b_col.consumed && held_ms(&b_col) > 400) {
    int h = held_ms(&b_col);
    if (follow) scroll_msg_until = make_timeout_time_ms(STATUS_MS);
    follow = false;
    view_top -= h > 2500 ? 3 : 1; // ~250 righe/s, poi ~750 righe/s
  }
  if (r_col && !b_col.consumed && held_ms(&b_col) <= 400)
    color_press_slices = 20; // ~160 ms emulati

  // COLORE + NUOVO tenuti 3 s: reset del plotter (6805) + foglio nuovo
  if (b_col.down && b_new.down) {
    b_col.consumed = b_new.consumed = true;
    feeding = false;
    int h = held_ms(&b_col) < held_ms(&b_new) ? held_ms(&b_col) : held_ms(&b_new);
    if (h > 3000 && !reset_armed) { reset_armed = true; want_reset = true; }
    else if (!reset_armed) show_msg("tieni premuto 3 s: RESET PLOTTER", 300);
  }
  if (!b_col.down && !b_new.down) reset_armed = false;

  // NUOVO FOGLIO: tocco = foglio nuovo (o torna alla penna se stai scorrendo),
  // tenuto = avanzamento carta (PAPER FEED) finche' resta premuto
  feeding = b_new.down && !b_new.consumed && held_ms(&b_new) > 500;
  if (feeding) follow = true;
  if (r_new && !b_new.consumed && held_ms(&b_new) <= 500) {
    if (!follow) follow = true;
    else want_new_sheet = true;
  }

  // SALVA: tocco = PDF, 2 s = PDF + BMP
  if (b_save.down && !b_save.consumed && held_ms(&b_save) > 2000)
    show_msg("rilascia: SALVA PDF + BMP", 300);
  if (r_save && !b_save.consumed) {
    want_save = true;
    want_bmp = held_ms(&b_save) > 2000;
  }
}

static void on_plotter_state(int32_t x, int32_t y, bool pen, uint8_t col) {
  paper_state(x, y, pen, col);
}

int main(void) {
  // 640x480p60 richiede 252 MHz (clock bit TMDS)
  vreg_set_voltage(VREG_VOLTAGE_1_20);
  sleep_ms(10);
  set_sys_clock_khz(252000, true);

  stdio_init_all();

  gpio_init(PIN_BUSY);
  gpio_set_dir(PIN_BUSY, GPIO_OUT);
  gpio_put(PIN_BUSY, 1);
  gpio_init(PIN_LED);
  gpio_set_dir(PIN_LED, GPIO_OUT);
  gpio_put(PIN_LED, 1);
  const uint sw[3] = {PIN_SW_COLORE, PIN_SW_NUOVO, PIN_SW_SALVA};
  for (int i = 0; i < 3; i++) {
    gpio_init(sw[i]);
    gpio_set_dir(sw[i], GPIO_IN);
    gpio_pull_up(sw[i]);
  }

  // PSRAM opzionale (U1 sulla PiZero, CS su GPIO47): se c'e' il foglio arriva a ~7 m
  size_t psram = sfe_setup_psram(47);
  uint8_t *psram_base = (uint8_t *)0x11000000; // finestra XIP del chip select 1
  if (psram) {
    // verifica in scrittura/lettura (piazzole vuote = niente PSRAM)
    volatile uint32_t *p = (volatile uint32_t *)(psram_base + (XIP_NOCACHE_NOALLOC_BASE - XIP_BASE)); // senza cache
    const uint32_t step = (uint32_t)(psram / 4 / 8);
    for (uint32_t i = 0; i < 8; i++) p[i * step] = 0xA5C30000u ^ (i * 0x1111u);
    for (uint32_t i = 0; i < 8; i++)
      if (p[i * step] != (0xA5C30000u ^ (i * 0x1111u))) { psram = 0; break; }
  }
  paper_init(psram ? psram_base : NULL, (uint32_t)psram);
  view.view_top = 0;
  view.show_marker = true;
  video_set_status("SP-400 EMULATOR - avvio plotter...");
  video_init();
  hw_set_bits(&bus_ctrl_hw->priority, BUSCTRL_BUS_PRIORITY_PROC1_BITS);
  video_start();

  sp400_init(&plotter, sp400_rom, on_plotter_state);
  serial_init();
  spool_init(spool_msg, sd_lost);
  spool_start(paper.sheet_top, sd_mount);
      textcap_start(sd_mount);
  {
    char s[81];
    snprintf(s, sizeof s, "SP-400 EMULATOR pronto - foglio in memoria: %d cm%s%s",
             (int)(paper.store_rows / 50), paper.psram ? " (PSRAM)" : "",
             spool_active() ? " + microSD" : " - senza microSD");
    show_msg(s, 8000);
  }

  // tempo emulato: 32000 tick ogni 4 ms reali, come sp400emu per PC
  const uint64_t SLICE_TICKS = 32000;
  const uint32_t SLICE_US = 4000;
  uint64_t ticks = 0;
  absolute_time_t next = get_absolute_time();
  // diagnostica su USB seriale: rapporto tempo emulato / tempo reale
  absolute_time_t diag_t = get_absolute_time();
  uint64_t diag_ticks = 0;
  uint32_t diag_bytes = 0, total_bytes = 0;

  while (true) {
    // un byte alla volta, solo se il 6805 e' libero
    if (!sp400_busy(&plotter) && !rx_empty()) {
      uint8_t c = rxbuf[rx_tail];
      rx_tail = (rx_tail + 1) % RXBUF;
      sp400_push_data(&plotter, c);
      total_bytes++;
      textcap_byte(c);
    }
    uint8_t btn = 0x07;
    if (color_press_slices > 0) { btn &= ~1; color_press_slices--; }
    if (feeding) btn &= ~2; // pulsante carta del pannello SP-400
    sp400_set_buttons(&plotter, btn);

    ticks += SLICE_TICKS;
    sp400_run_to(&plotter, ticks);
    plotter_busy = sp400_busy(&plotter);
    update_busy_pin();

    handle_buttons();
    if (want_reset) {
      want_reset = false;
      sp400_reset_system(&plotter);
      paper_new_sheet();
      spool_start(paper.sheet_top, sd_mount);
      textcap_start(sd_mount);
      follow = true;
      show_msg("PLOTTER RESETTATO - FOGLIO NUOVO", 3000);
    }
    if (want_new_sheet) {
      want_new_sheet = false;
      paper_new_sheet();
      spool_start(paper.sheet_top, sd_mount);
      textcap_start(sd_mount);
      follow = true;
      show_msg("FOGLIO NUOVO", 2000);
    }
    if (want_save) {
      want_save = false;
      save(want_bmp);
      next = get_absolute_time();
    }
    update_view();
    paper_cache_view(view_top);
    spool_tick();
    textcap_tick();
    refresh_status();

    int64_t el = absolute_time_diff_us(diag_t, get_absolute_time());
    if (el > 1000000) {
      speed_pct = (int)((ticks - diag_ticks) * 100 / 8 / (uint64_t)el);
      // 8000 tick = 1 ms al ritmo del PC (100% = come sp400emu su PC)
      printf("velocita' %3d%% del PC, byte ricevuti %lu (+%lu)%s\n", speed_pct,
             (unsigned long)total_bytes, (unsigned long)(total_bytes - diag_bytes),
             turbo ? " [turbo]" : "");
      diag_t = get_absolute_time();
      diag_ticks = ticks;
      diag_bytes = total_bytes;
    }

    // ritmo: tempo reale (salvo turbo); niente recupero oltre 50 ms di ritardo
    next = delayed_by_us(next, SLICE_US);
    int64_t wait = absolute_time_diff_us(get_absolute_time(), next);
    if (turbo || wait < -50000)
      next = get_absolute_time();
    else if (wait > 0)
      sleep_until(next);
  }
}
