#ifndef VIDEO_H
#define VIDEO_H

#include <stdbool.h>
#include <stdint.h>

// stato della vista, scritto dal core 0 e letto dal core 1
typedef struct {
  volatile int32_t view_top;   // riga del foglio in cima allo schermo
  volatile bool show_marker;
  volatile char status[81];    // riga di stato in basso (vuota = nascosta)
} view_t;

extern view_t view;

void video_init(void);   // da chiamare sul core 0 prima di video_start
void video_start(void);  // avvia il core 1 (DVI 640x480)
void video_set_status(const char *s);

#endif
