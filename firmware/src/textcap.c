#include "textcap.h"
#include <string.h>
#include "ff.h"

#define TMP_TXT "SP400TXT.TMP"

static FIL f;
static bool on = false;
static bool graphic = false;  // CHR$(18) = modo grafico, CHR$(17) = modo testo
static bool last_cr = false;
static uint8_t buf[512];
static uint32_t nbuf = 0;
static uint32_t chars = 0;     // caratteri stampabili nel foglio
static uint32_t lines = 0, digit_lines = 0, cur_len = 0;
static bool cur_digit = false;

bool textcap_active(void) { return on; }

static void flush(void) {
  if (!on || !nbuf) return;
  UINT bw;
  if (f_write(&f, buf, nbuf, &bw) != FR_OK || bw != nbuf) {
    f_close(&f);
    on = false;
  }
  nbuf = 0;
}

static void put(uint8_t c) {
  if (nbuf == sizeof buf) flush();
  buf[nbuf++] = c;
}

static void end_line(void) {
  if (cur_len) {
    lines++;
    if (cur_digit) digit_lines++;
  }
  cur_len = 0;
  cur_digit = false;
}

void textcap_start(bool (*mount)(void)) {
  if (on) { f_close(&f); on = false; }
  nbuf = 0;
  chars = lines = digit_lines = cur_len = 0;
  cur_digit = last_cr = graphic = false;
  if (!mount()) return;
  on = f_open(&f, TMP_TXT, FA_CREATE_ALWAYS | FA_WRITE | FA_READ) == FR_OK;
}

void textcap_byte(uint8_t c) {
  if (c == 18) { graphic = true; return; }
  if (c == 17) { graphic = false; return; }
  if (graphic || !on) return;
  if (c == '\r' || c == '\n') {
    if (c == '\n' && last_cr) { last_cr = false; return; }
    last_cr = (c == '\r');
    put('\r');
    put('\n');
    end_line();
    return;
  }
  last_cr = false;
  if (c < 0x20) return; // altri codici di controllo (CHR$(8), 11, 29...)
  if (c > 0x7E) c = '?'; // caratteri grafici Sega
  if (cur_len == 0 && c != ' ') cur_digit = (c >= '0' && c <= '9');
  if (c != ' ' || cur_len) cur_len++;
  chars++;
  put(c);
}

void textcap_tick(void) {
  if (nbuf >= 256) flush();
}

bool textcap_save(char *base) {
  if (!on) return false;
  flush();
  if (!on || chars == 0) return false;
  uint32_t l = lines + (cur_len ? 1 : 0), d = digit_lines + (cur_len && cur_digit ? 1 : 0);
  // listato BASIC se almeno l'80% delle righe comincia con un numero
  strcat(base, (l && d * 10 >= l * 8) ? ".BAS" : ".TXT");
  FIL out;
  if (f_open(&out, base, FA_CREATE_NEW | FA_WRITE) != FR_OK) return false;
  bool ok = f_sync(&f) == FR_OK && f_lseek(&f, 0) == FR_OK;
  uint8_t tmp[256];
  UINT br, bw;
  while (ok) {
    if (f_read(&f, tmp, sizeof tmp, &br) != FR_OK) { ok = false; break; }
    if (!br) break;
    if (f_write(&out, tmp, br, &bw) != FR_OK || bw != br) ok = false;
  }
  if (f_close(&out) != FR_OK) ok = false;
  f_lseek(&f, f_size(&f)); // si continua ad aggiungere in fondo
  return ok;
}
