#ifndef EXPORT_H
#define EXPORT_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
  void *h;
  bool (*write)(void *h, const void *data, uint32_t len);
  uint32_t pos;
  bool err;
} out_t;

// da dove leggere le righe (memoria o file temporaneo) e prima riga disponibile
extern const uint8_t *(*export_row_src)(int32_t y);
extern int32_t (*export_first_row)(void);

// intervallo di righe del foglio da esportare; false se il foglio e' vuoto
bool export_range(int32_t *y0, int32_t *y1);
bool export_pdf(out_t *o, int32_t y0, int32_t y1);
bool export_bmp(out_t *o, int32_t y0, int32_t y1);

#endif
