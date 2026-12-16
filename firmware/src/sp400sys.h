// Emulazione della scheda del plotter Sega SP-400 (HD6805V1 + motori passo-passo)
// Porting in C di m68sys.cpp di Fabio Dalla Libera (sp400emu).
#ifndef SP400SYS_H
#define SP400SYS_H

#include <stdbool.h>
#include <stdint.h>
#include "m68emu.h"
#include "m68tmr.h"
#include "stepper.h"

// richiamata a ogni cambio di stato (posizione, penna, colore)
typedef void (*sp400_state_cb)(int32_t x, int32_t y, bool pen_down, uint8_t color);

typedef struct {
  M68_CTX ctx; // deve restare il primo campo
  uint8_t mem[0x1000];
  M68TMR_CTX tmr;
  STEPPER xs, ys;
  bool pen_down;
  uint8_t color_phase;
  uint64_t time;
  uint8_t buttons; // 3 bit, attivi bassi: 0 colore, 1 carta, 2 penna
  bool busy;
  uint8_t porta, portc;
  sp400_state_cb on_state;
  // ultimo stato notificato
  int32_t px, py;
  bool ppen;
  uint8_t pcol;
  bool pbusy;
} sp400_t;

void sp400_init(sp400_t *s, const uint8_t *rom, sp400_state_cb cb);
void sp400_reset_cpu(sp400_t *s);
void sp400_reset_system(sp400_t *s);
void sp400_run_to(sp400_t *s, uint64_t t);      // core veloce
void sp400_run_to_ref(sp400_t *s, uint64_t t);  // m68emu, riferimento
void sp400_push_data(sp400_t *s, uint8_t d);
static inline bool sp400_busy(const sp400_t *s) { return s->busy; }
static inline void sp400_set_buttons(sp400_t *s, uint8_t b) { s->buttons = b & 7; }

#endif
