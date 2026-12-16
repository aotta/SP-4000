// Esportazione del foglio in PDF (immagine indicizzata 4 bit, RunLengthDecode)
// e in BMP a 16 colori. Scala reale: 1 passo = 0,2 mm.
#include "export.h"
#include <stdio.h>
#include <string.h>
#include "paper.h"

// tavolozza per indice RGB111 (bit0 blu, bit1 verde, bit2 rosso), colori "da stampa"
static const uint8_t pal[8][3] = {
    {0, 0, 0},     {0, 0, 230},  {0, 140, 0},   {0, 160, 160},
    {210, 0, 0},   {180, 0, 180}, {200, 170, 0}, {255, 255, 255}};

static void put(out_t *o, const void *d, uint32_t n) {
  if (o->err || !n) return;
  if (!o->write(o->h, d, n)) o->err = true;
  o->pos += n;
}
static void puts_(out_t *o, const char *s) { put(o, s, strlen(s)); }

const uint8_t *(*export_row_src)(int32_t y) = paper_store_row;
int32_t (*export_first_row)(void) = paper_min_valid;

bool export_range(int32_t *y0, int32_t *y1) {
  if (paper.ink_min > paper.ink_max) return false;
  int32_t a = paper.ink_min - 20, b = paper.ink_max + 20;
  int32_t lo = export_first_row();
  if (a < lo) a = lo;
  if (b > paper.max_y) b = paper.max_y;
  if (a > b) return false;
  *y0 = a;
  *y1 = b;
  return true;
}

// riga in 4 bit per pixel (indice nel nibble alto = pixel di sinistra)
static void row4(int32_t y, uint8_t *dst, int nbytes) {
  const uint8_t *row = export_row_src(y);
  if (!row) row = paper_white_row;
  memset(dst, 0, nbytes);
  for (int x = 0; x < PAPER_W; x++) {
    uint8_t c = paper_pixel(row, x);
    dst[x >> 1] |= (x & 1) ? c : (uint8_t)(c << 4);
  }
}

// codifica RunLength del PDF
static void rle(out_t *o, const uint8_t *d, int n) {
  uint8_t buf[130];
  int i = 0;
  while (i < n) {
    int run = 1;
    while (i + run < n && run < 128 && d[i + run] == d[i]) run++;
    if (run >= 2) {
      buf[0] = (uint8_t)(257 - run);
      buf[1] = d[i];
      put(o, buf, 2);
      i += run;
    } else {
      int j = i, lit = 0;
      while (j < n && lit < 128) {
        if (j + 1 < n && d[j + 1] == d[j]) break;
        j++;
        lit++;
      }
      if (lit == 0) { lit = 1; j = i + 1; }
      buf[0] = (uint8_t)(lit - 1);
      memcpy(buf + 1, d + i, lit);
      put(o, buf, lit + 1);
      i = j;
    }
  }
}

bool export_pdf(out_t *o, int32_t y0, int32_t y1) {
  int h = y1 - y0 + 1;
  const int rowbytes = (PAPER_W + 1) / 2;
  uint8_t line[(PAPER_W + 1) / 2];
  uint32_t xref[8];
  char s[256];
  // 1 passo = 0,2 mm = 0,566929 pt
  int wpt_x100 = (int)(PAPER_W * 56.6929 + 0.5);
  int hpt_x100 = (int)(h * 56.6929 + 0.5);
  char wpt[16], hpt[16];
  snprintf(wpt, sizeof wpt, "%d.%02d", wpt_x100 / 100, wpt_x100 % 100);
  snprintf(hpt, sizeof hpt, "%d.%02d", hpt_x100 / 100, hpt_x100 % 100);

  puts_(o, "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
  xref[1] = o->pos;
  puts_(o, "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");
  xref[2] = o->pos;
  puts_(o, "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n");
  xref[3] = o->pos;
  snprintf(s, sizeof s,
           "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %s %s] "
           "/Resources << /XObject << /Im0 5 0 R >> >> /Contents 4 0 R >>\nendobj\n",
           wpt, hpt);
  puts_(o, s);
  char cs[64];
  snprintf(cs, sizeof cs, "q %s 0 0 %s 0 0 cm /Im0 Do Q\n", wpt, hpt);
  xref[4] = o->pos;
  snprintf(s, sizeof s, "4 0 obj\n<< /Length %d >>\nstream\n%sendstream\nendobj\n",
           (int)strlen(cs), cs);
  puts_(o, s);
  xref[5] = o->pos;
  snprintf(s, sizeof s,
           "5 0 obj\n<< /Type /XObject /Subtype /Image /Width %d /Height %d "
           "/ColorSpace [/Indexed /DeviceRGB 7 <",
           PAPER_W, h);
  puts_(o, s);
  for (int i = 0; i < 8; i++) {
    snprintf(s, sizeof s, "%02X%02X%02X", pal[i][0], pal[i][1], pal[i][2]);
    puts_(o, s);
  }
  puts_(o, ">] /BitsPerComponent 4 /Filter /RunLengthDecode /Length 6 0 R >>\nstream\n");
  uint32_t start = o->pos;
  for (int32_t y = y0; y <= y1; y++) {
    row4(y, line, rowbytes);
    rle(o, line, rowbytes);
  }
  uint8_t eod = 128;
  put(o, &eod, 1);
  uint32_t len = o->pos - start;
  puts_(o, "\nendstream\nendobj\n");
  xref[6] = o->pos;
  snprintf(s, sizeof s, "6 0 obj\n%lu\nendobj\n", (unsigned long)len);
  puts_(o, s);
  uint32_t xpos = o->pos;
  puts_(o, "xref\n0 7\n0000000000 65535 f \n");
  for (int i = 1; i <= 6; i++) {
    snprintf(s, sizeof s, "%010lu 00000 n \n", (unsigned long)xref[i]);
    puts_(o, s);
  }
  snprintf(s, sizeof s, "trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%lu\n%%%%EOF\n",
           (unsigned long)xpos);
  puts_(o, s);
  return !o->err;
}

static void le32(uint8_t *p, uint32_t v) {
  p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24;
}

bool export_bmp(out_t *o, int32_t y0, int32_t y1) {
  int h = y1 - y0 + 1;
  const int rowbytes = (PAPER_W + 1) / 2;
  const int stride = (rowbytes + 3) & ~3;
  uint8_t hdr[14 + 40 + 64];
  memset(hdr, 0, sizeof hdr);
  uint32_t off = sizeof hdr;
  hdr[0] = 'B'; hdr[1] = 'M';
  le32(hdr + 2, off + (uint32_t)stride * h);
  le32(hdr + 10, off);
  le32(hdr + 14, 40);
  le32(hdr + 18, PAPER_W);
  le32(hdr + 22, h);
  hdr[26] = 1;                 // piani
  hdr[28] = 4;                 // bit per pixel
  le32(hdr + 34, (uint32_t)stride * h);
  le32(hdr + 38, 5000);        // 5000 px/m = 0,2 mm
  le32(hdr + 42, 5000);
  le32(hdr + 46, 16);
  for (int i = 0; i < 8; i++) {
    hdr[54 + i * 4 + 0] = pal[i][2];
    hdr[54 + i * 4 + 1] = pal[i][1];
    hdr[54 + i * 4 + 2] = pal[i][0];
  }
  put(o, hdr, sizeof hdr);
  uint8_t line[((PAPER_W + 1) / 2 + 3) & ~3];
  for (int32_t y = y1; y >= y0; y--) { // BMP: dal basso verso l'alto
    memset(line, 0, sizeof line);
    row4(y, line, rowbytes);
    put(o, line, stride);
  }
  return !o->err;
}
