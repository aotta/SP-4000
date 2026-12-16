#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "sp400sys.h"
extern const uint8_t sp400_rom[4096];
static sp400_t a, b; static uint64_t ha=1469598103934665603ull, hb=1469598103934665603ull; static long na, nb;
#define MIX(h,v) h=(h^(uint64_t)(uint32_t)(v))*1099511628211ull
static void cba(int32_t x,int32_t y,bool p,uint8_t c){ MIX(ha,x);MIX(ha,y);MIX(ha,p);MIX(ha,c); na++; }
static void cbb(int32_t x,int32_t y,bool p,uint8_t c){ MIX(hb,x);MIX(hb,y);MIX(hb,p);MIX(hb,c); nb++; }
static int same(void){
  return a.ctx.reg_acc==b.ctx.reg_acc && a.ctx.reg_x==b.ctx.reg_x && a.ctx.reg_sp==b.ctx.reg_sp &&
   a.ctx.pc_next==b.ctx.pc_next && a.ctx.reg_ccr==b.ctx.reg_ccr && a.ctx.irq==b.ctx.irq &&
   a.ctx.pending_interrupts==b.ctx.pending_interrupts && !memcmp(a.mem,b.mem,sizeof a.mem) &&
   !memcmp(&a.tmr,&b.tmr,sizeof a.tmr) && a.xs.pos==b.xs.pos && a.ys.pos==b.ys.pos &&
   a.pen_down==b.pen_down && a.color_phase==b.color_phase && a.busy==b.busy && a.time==b.time && ha==hb; }
int main(int argc,char**argv){
  sp400_init(&a,sp400_rom,cba); sp400_init(&b,sp400_rom,cbb);
  // flusso di prova: grafica, testo, cambi colore, tutti i caratteri stampabili
  static char prog[20000]; int n=0;
  n+=sprintf(prog+n,"\x12" "C0\rM0,-50\rI\rD200,0,200,-200,0,-200,0,0\rL2\rJ50,50,-30,20\rL0\r"
     "C1\rM100,-100\rD300,-100\rC2\rM100,-100\rD100,-300\rC3\rM100,-100\rD250,-250\rR-20,30\rH\rQ1\rPHELLO\rQ0\rS3\rPBIG\rS1\rX1,20,5\rX0,30,4\rA\r");
  n+=sprintf(prog+n,"\x11");
  for(int k=0;k<3;k++){ for(int ch=32;ch<127;ch++) prog[n++]=ch; prog[n++]='\r'; }
  n+=sprintf(prog+n,"\x1d" "ABC\x08" "D\x0b" "E\r\x12" "C2\rM10,-10\rD400,-400\r\x11" "END\r");
  long slices = argc>1? atol(argv[1]):40000; int per_instr = argc>2;
  int p=0; uint64_t t=0;
  for(long sl=0; sl<slices; sl++){
    if(!sp400_busy(&a) && p<n && sl>300){ sp400_push_data(&a,prog[p]); sp400_push_data(&b,prog[p]); p++; }
    uint8_t btn=7; if(sl>30000 && sl<30060) btn&=~2; if(sl>35000 && sl<35020) btn&=~1;
    sp400_set_buttons(&a,btn); sp400_set_buttons(&b,btn);
    t+=32000;
    if(per_instr){ while(a.time<t){ uint64_t tt=a.time+1; sp400_run_to_ref(&a,tt); sp400_run_to(&b,tt);
        if(!same()){ printf("DIVERGENZA istr slice %ld pc %03X/%03X op %02X t %llu/%llu\n",sl,a.ctx.reg_pc,b.ctx.reg_pc,a.mem[a.ctx.reg_pc],(unsigned long long)a.time,(unsigned long long)b.time); return 1; } } }
    else { sp400_run_to_ref(&a,t); sp400_run_to(&b,t); if(!same()){ printf("DIVERGENZA slice %ld\n",sl); return 1; } }
  }
  printf("OK: %ld slice, byte %d/%d, stati %ld/%ld, pos %d,%d colore %d\n",slices,p,n,na,nb,a.xs.pos,a.ys.pos,a.color_phase);
  return 0;
}
