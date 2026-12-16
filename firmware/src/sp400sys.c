#include "sp400sys.h"
#include <string.h>

enum { PORTA = 0, PORTB = 1, PORTC = 2, PORTD = 3 };
#define METALTABPOS (-523)

static inline bool get_reed(sp400_t *s) {
  return s->color_phase == 0 && s->xs.pos < METALTABPOS;
}

static void push_state(sp400_t *s) {
  uint8_t col = s->color_phase / 3;
  if (s->xs.pos != s->px || s->ys.pos != s->py || s->pen_down != s->ppen ||
      col != s->pcol || s->busy != s->pbusy) {
    s->px = s->xs.pos;
    s->py = s->ys.pos;
    s->ppen = s->pen_down;
    s->pcol = col;
    s->pbusy = s->busy;
    if (s->on_state)
      s->on_state(s->px, s->py, s->ppen, col);
  }
}

uint8_t sp400_io_read(sp400_t *s, uint16_t addr) {
  uint16_t a = addr & 0x0FFF;
  if (a == PORTA)
    return s->porta | (s->buttons << 2);
  uint8_t v = s->mem[a];
  if (a == PORTC)
    return (v & ~((1 << 2) | (1 << 7))) | s->portc | (get_reed(s) << 3);
  tmr_read(&s->tmr, a, &v);
  return v;
}

void sp400_io_write(sp400_t *s, uint16_t addr, uint8_t data) {
  uint16_t a = addr & 0x0FFF;
  s->mem[a] = data;
  if (a == PORTB) {
    int32_t xpos = s->xs.pos;
    stepper_update_rev(&s->xs, data & 0x0F);
    stepper_update(&s->ys, data >> 4);
    if (xpos >= METALTABPOS && s->xs.pos < METALTABPOS)
      s->color_phase = (s->color_phase + 1) % 12;
    push_state(s);
  } else if (a == PORTC) {
    if ((data & 1) == 0)
      s->pen_down = false;
    if ((data & 2) == 0)
      s->pen_down = true;
    s->busy = data & (1 << 4);
    push_state(s);
  }
  tmr_write(&s->tmr, a, data);
}

static uint8_t readfunc(M68_CTX *ctx, const uint16_t addr) {
  return sp400_io_read((sp400_t *)ctx, addr);
}
static void writefunc(M68_CTX *ctx, const uint16_t addr, const uint8_t data) {
  sp400_io_write((sp400_t *)ctx, addr, data);
}

void sp400_init(sp400_t *s, const uint8_t *rom, sp400_state_cb cb) {
  memset(s, 0, sizeof(*s));
  memcpy(s->mem, rom, sizeof(s->mem));
  s->buttons = 0x07;
  s->porta = 0x80;
  s->portc = 0x84;
  s->on_state = cb;
  s->px = s->py = 0x7FFFFFFF;
  s->ctx.read_mem = readfunc;
  s->ctx.write_mem = writefunc;
  s->ctx.opdecode = NULL;
  m68_init(&s->ctx, M68_CPU_HD6805V1);
  s->ctx.trace = false;
  m68_reset(&s->ctx);
  tmr_init(&s->tmr);
  stepper_init(&s->xs);
  stepper_init(&s->ys);
}

void sp400_reset_cpu(sp400_t *s) {
  m68_init(&s->ctx, M68_CPU_HD6805V1);
  s->ctx.read_mem = readfunc;
  s->ctx.write_mem = writefunc;
  tmr_init(&s->tmr);
}

void sp400_reset_system(sp400_t *s) {
  sp400_reset_cpu(s);
  stepper_init(&s->xs);
  stepper_init(&s->ys);
  s->color_phase = 0;
}

void sp400_push_data(sp400_t *s, uint8_t d) {
  s->mem[PORTD] = d;
  m68_set_interrupt_line(&s->ctx, M68_INT_IRQ);
}

// versione di riferimento con m68emu (usata solo nei test sul PC);
// sul RP2350 si usa sp400_run_to di sp400fast.c
void sp400_run_to_ref(sp400_t *s, uint64_t t) {
  while (s->time < t) {
    uint64_t cycles = m68_exec_cycle(&s->ctx);
    s->time += cycles;
    if (tmr_exec(&s->tmr, cycles, false))
      m68_set_interrupt_line(&s->ctx, M68_INT_TIMER1);
  }
}
