// File temporaneo del foglio corrente sulla microSD (SP400TMP.RAW)
#include "spool.h"
#include <stdint.h>
#include <string.h>
#include "ff.h"
#include "paper.h"
#include "export.h"

#ifdef PICO_BUILD
#include "pico/time.h"
static inline uint32_t spool_now_ms(void) { return to_ms_since_boot(get_absolute_time()); }
#else
#include <time.h>
static inline uint32_t spool_now_ms(void) { return (uint32_t)(clock() * 1000 / CLOCKS_PER_SEC); }
#endif

static const uint8_t *export_src(int32_t y);
static int32_t export_first(void);
// Le righe che stanno per uscire dalla memoria vengono scritte in SP400TMP.RAW
// (240 byte per riga, dalla prima riga del foglio). Il file si azzera a ogni
// foglio nuovo; SALVA costruisce il PDF/BMP da file temporaneo + memoria.
#define TMP_NAME "SP400TMP.RAW"
#define SPOOL_AHEAD 256 // righe scritte in anticipo rispetto all'uscita dalla memoria
static FIL tmpf;
static bool spool_on = false;
static int32_t spool_base;
static uint32_t spool_sync_t;
static uint8_t __attribute__((aligned(4))) exrow[ROW_BYTES];

static void (*msg_cb)(const char *);
static void (*lost_cb)(void);

void spool_init(void (*msg)(const char *), void (*lost)(void)) {
  msg_cb = msg;
  lost_cb = lost;
  export_row_src = export_src;
  export_first_row = export_first;
}
bool spool_active(void) { return spool_on; }
void spool_stop(void) {
  if (spool_on) { f_close(&tmpf); spool_on = false; }
}

// (ri)comincia il file temporaneo dalla riga 'from'
void spool_start(int32_t from, bool (*mount)(void)) {
  if (spool_on) { f_close(&tmpf); spool_on = false; }
  paper.spool_upto = from;
  paper.dirty_min = INT32_MAX;
  if (!mount()) return;
  if (f_open(&tmpf, TMP_NAME, FA_CREATE_ALWAYS | FA_WRITE | FA_READ) != FR_OK) {
    if (lost_cb) lost_cb();
    return;
  }
  spool_on = true;
  spool_base = from;
  spool_sync_t = spool_now_ms() + 2000;
}

static void spool_fail(void) {
  f_close(&tmpf);
  spool_on = false;
  if (lost_cb) lost_cb();
  if (msg_cb) msg_cb("ERRORE microSD: il foglio resta limitato alla memoria");
}

static bool spool_write_rows(int32_t y, int32_t n) {
  if (f_lseek(&tmpf, (FSIZE_t)(y - spool_base) * ROW_BYTES) != FR_OK) return false;
  for (int32_t i = 0; i < n; i++) {
    const uint8_t *r = paper_store_row(y + i);
    UINT bw;
    if (f_write(&tmpf, r ? r : paper_white_row, ROW_BYTES, &bw) != FR_OK || bw != ROW_BYTES)
      return false;
  }
  return true;
}

void spool_tick(void) {
  if (!spool_on) return;
  int32_t lo = paper_min_valid();
  // righe gia' scritte e poi ridisegnate (ancora in memoria): riscriverle
  if (paper.dirty_min < paper.spool_upto) {
    int32_t a = paper.dirty_min < lo ? lo : paper.dirty_min;
    paper.dirty_min = INT32_MAX;
    if (a < paper.spool_upto && !spool_write_rows(a, paper.spool_upto - a)) { spool_fail(); return; }
  }
  if (paper.spool_upto < lo) paper.spool_upto = lo; // righe perse (non dovrebbe succedere)
  int32_t target = lo + SPOOL_AHEAD;
  if (target > paper.max_y + 1) target = paper.max_y + 1;
  int32_t n = target - paper.spool_upto;
  if (n > 32) n = 32;
  if (n > 0) {
    if (!spool_write_rows(paper.spool_upto, n)) { spool_fail(); return; }
    paper.spool_upto += n;
  }
  if ((int32_t)(spool_now_ms() - spool_sync_t) > 0) {
    if (f_sync(&tmpf) != FR_OK) { spool_fail(); return; }
    spool_sync_t = spool_now_ms() + 2000;
  }
}

// righe per l'esportazione: dalla memoria, oppure dal file temporaneo
static const uint8_t *export_src(int32_t y) {
  const uint8_t *r = paper_store_row(y);
  if (r) return r;
  if (spool_on && y >= spool_base && y < paper.spool_upto) {
    UINT br;
    if (f_lseek(&tmpf, (FSIZE_t)(y - spool_base) * ROW_BYTES) == FR_OK &&
        f_read(&tmpf, exrow, ROW_BYTES, &br) == FR_OK && br == ROW_BYTES)
      return exrow;
  }
  return NULL;
}
static int32_t export_first(void) {
  int32_t lo = paper_min_valid();
  return spool_on && spool_base < lo ? spool_base : lo;
}

