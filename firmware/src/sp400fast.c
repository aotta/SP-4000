// Interprete veloce dell'HD6805V1 per il RP2350.
// Stessa semantica di m68emu (anche nelle sue particolarita'), ma senza
// puntatori a funzione per ogni accesso alla memoria e con un solo switch
// per opcode generato dalla tabella originale (fast6805_ops.inc).
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "sp400sys.h"
#include "m68_internal.h"

#ifdef PICO_BUILD
#include "pico.h"
#define FAST_FN(f) __not_in_flash_func(f)
#else
#define FAST_FN(f) f
#endif

// I/O dell'SP-400 (porte A-D, timer): solo indirizzi 0x00-0x0F
uint8_t sp400_io_read(sp400_t *s, uint16_t a);
void sp400_io_write(sp400_t *s, uint16_t a, uint8_t v);

// lettura: timer e porta D in linea (il firmware li legge di continuo)
static inline uint8_t fast_rd(sp400_t *s, uint16_t a) {
  a &= 0x0FFF;
  if (a >= 0x10) return s->mem[a];
  if (a == 0x08) return s->tmr.tdr;
  if (a == 0x09) return s->tmr.tcr;
  if (a == 0x00 || a == 0x02) return sp400_io_read(s, a);
  return s->mem[a];
}
static inline void fast_wr(sp400_t *s, uint16_t a, uint8_t v) {
  a &= 0x0FFF;
  if (a >= 0x10 || (a != 0x01 && a != 0x02 && a != 0x08 && a != 0x09)) {
    s->mem[a] = v;
  } else if (a == 0x08) {
    s->mem[a] = v;
    s->tmr.tdr = v;
  } else if (a == 0x09) {
    s->mem[a] = v;
    s->tmr.tcr = v;
    if (v & (1 << 3)) s->tmr.prescaler = 0;
  } else {
    sp400_io_write(s, a, v); // porte B (motori) e C (penna/BUSY)
  }
}

// lo stack (0xC0-0xFF) e' sempre RAM: accesso diretto
static inline void fast_push(M68_CTX *c, const uint8_t v) {
  ((sp400_t *)c)->mem[c->reg_sp & 0x0FFF] = v;
  c->reg_sp = ((c->reg_sp - 1) & c->sp_and) | c->sp_or;
}
static inline uint8_t fast_pop(M68_CTX *c) {
  c->reg_sp = ((c->reg_sp + 1) & c->sp_and) | c->sp_or;
  return ((sp400_t *)c)->mem[c->reg_sp & 0x0FFF];
}
#define push_byte fast_push
#define pop_byte fast_pop

#include "fast6805_opfuncs.inc"

#define RD(a) fast_rd(s, (a))
#define WR(a, v) fast_wr(s, (a), (v))
#define PCN (c->pc_next)
#define A (c->reg_acc)
#define X (c->reg_x)
#define ILLEGAL() do { cyc = 2; } while (0)

void FAST_FN(sp400_run_to)(sp400_t *s, uint64_t t) {
  M68_CTX *c = &s->ctx;
  M68TMR_CTX *tm = &s->tmr;
  uint64_t now = s->time;
  while (now < t) {
    uint32_t cyc;
    // Ciclo di attesa "LDA dir ; BPL *-2" (il firmware ci passa ~97% del tempo,
    // aspettando un flag messo dall'interrupt del timer): lo si esegue senza
    // decodifica, con lo stesso effetto istruzione per istruzione.
    {
      uint16_t pc = c->pc_next & 0x0FFF;
      const uint8_t *m = s->mem;
      if (m[pc] == 0xB6 && pc < 0x0FFC && m[pc + 2] == 0x2A && m[pc + 3] == 0xFC && m[pc + 1] >= 0x10 &&
          !(m[m[pc + 1]] & 0x80) && !(c->pending_interrupts && !(c->reg_ccr & M68_CCR_I))) {
        uint8_t v = m[m[pc + 1]];
        uint8_t ccr = (uint8_t)((c->reg_ccr & ~(M68_CCR_N | M68_CCR_Z)) | (v == 0 ? M68_CCR_Z : 0) | 0xE0);
        for (;;) {
          // LDA dir (3 cicli)
          c->reg_pc = pc;
          c->reg_acc = v;
          c->reg_ccr = ccr;
          c->pc_next = pc + 2;
          now += 3;
          if (3 + tm->prescaler > 127) tm->tdr--;
          tm->prescaler = (tm->prescaler + 3) & 127;
          if (tm->tdr == 0) { tm->tcr |= 1 << 7; if (!(tm->tcr & (1 << 6))) m68_set_interrupt_line(c, M68_INT_TIMER1); }
          if (now >= t || (c->pending_interrupts && !(c->reg_ccr & M68_CCR_I))) break;
          // BPL *-2 (3 cicli, salto preso perche' N = 0)
          c->reg_pc = pc + 2;
          c->pc_next = pc;
          now += 3;
          if (3 + tm->prescaler > 127) tm->tdr--;
          tm->prescaler = (tm->prescaler + 3) & 127;
          if (tm->tdr == 0) { tm->tcr |= 1 << 7; if (!(tm->tcr & (1 << 6))) m68_set_interrupt_line(c, M68_INT_TIMER1); }
          if (now >= t || (c->pending_interrupts && !(c->reg_ccr & M68_CCR_I))) break;
        }
        continue; // l'interrupt in attesa viene servito al giro successivo
      }
    }
    c->reg_pc = c->pc_next;
    if (c->pending_interrupts && !(c->reg_ccr & M68_CCR_I)) {
      if (c->pending_interrupts & (1 << M68_INT_IRQ)) {
        c->pending_interrupts &= ~(1 << M68_INT_IRQ);
        jump_to_vector(c, _M68_INT_VECTOR);
      } else if (c->pending_interrupts & (1 << M68_INT_TIMER1)) {
        c->pending_interrupts &= ~(1 << M68_INT_TIMER1);
        jump_to_vector(c, _M68_TMR1_VECTOR);
      }
      cyc = 11;
    } else {
      uint8_t op = RD(PCN++);
      uint8_t param = 0xFF;
      uint16_t ea = 0, npc = 0;
      bool r;
      (void)r;
#include "fast6805_ops.inc"
    }
    now += cyc;
    // timer (come tmr_exec di m68tmr.c, prescaler fisso 2^7)
    if (cyc + tm->prescaler > 127)
      tm->tdr--;
    tm->prescaler = (tm->prescaler + cyc) & 127;
    if (tm->tdr == 0) {
      tm->tcr |= 1 << 7;
      if ((tm->tcr & (1 << 6)) == 0)
        m68_set_interrupt_line(c, M68_INT_TIMER1);
    }
  }
  s->time = now;
}
