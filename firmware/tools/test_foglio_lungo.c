#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ff.h"
#include "sp400sys.h"
#include "paper.h"
#include "export.h"
#include "spool.h"
#include "textcap.h"
extern const uint8_t sp400_rom[4096];
static FATFS fs; static bool mnt(void){return true;}
static void msg(const char*m){printf("MSG: %s\n",m);} static void lost(void){printf("SD persa\n");}
static void cb(int32_t x,int32_t y,bool p,uint8_t c){ paper_state(x,y,p,c); }
static bool fw(void*h,const void*d,uint32_t n){UINT bw; return f_write((FIL*)h,d,n,&bw)==FR_OK&&bw==n;}
int main(int argc,char**argv){
  int mode=atoi(argv[1]); // 0 = SRAM+spool, 1 = riferimento (RING grande), 2 = PSRAM simulata
  BYTE work[4096]; MKFS_PARM opt={FM_FAT32,0,0,0,0};
  if(f_mkfs("",&opt,work,sizeof work)!=FR_OK){puts("mkfs");return 1;}
  f_mount(&fs,"",1);
  if(mode==2){ uint8_t*ps=malloc(8u<<20); paper_init(ps,8u<<20);} else paper_init(NULL,0);
  spool_init(msg,lost); if(mode==0) spool_start(paper.sheet_top,mnt); textcap_start(mnt);
  sp400_t pl; sp400_init(&pl,sp400_rom,cb);
  static char prog[60000]; int n=0;
  n+=sprintf(prog+n,"\x12" "C1\rM0,-20\rD300,-100\rC0\r\x11");
  for(int l=0;l<250;l++){ n+=sprintf(prog+n,"%d PRINT \"RIGA NUMERO %d DEL LISTATO DI PROVA\"\r",l*10,l); }
  n+=sprintf(prog+n,"\x12" "C2\rM50,0\rD200,300\rC0\r\x11" "FINE\r");
  int p=0; uint64_t t=0; long sl;
  for(sl=0; sl<4000000; sl++){
    if(!sp400_busy(&pl) && p<n && sl>400) { textcap_byte(prog[p]); sp400_push_data(&pl,prog[p++]); }
    t+=32000; sp400_run_to(&pl,t);
    spool_tick(); textcap_tick();
    if(p>=n && !sp400_busy(&pl)) { static long done=0; if(!done) done=sl; if(sl>done+3000) break; }
  }
  int32_t y0,y1; export_range(&y0,&y1);
  printf("modo %d: slice %ld, righe %d..%d (%d cm), max_y %d min_valid %d spool_upto %d\n",mode,sl,y0,y1,(y1-y0)/50,paper.max_y,paper_min_valid(),paper.spool_upto);
  FIL f; f_open(&f,"OUT.BMP",FA_CREATE_ALWAYS|FA_WRITE); out_t o={&f,fw,0,0}; export_bmp(&o,y0,y1); f_close(&f);
  f_open(&f,"OUT.BMP",FA_READ); FILE*h=fopen(argv[2],"wb"); char buf[4096]; UINT br; while(f_read(&f,buf,sizeof buf,&br)==FR_OK&&br) fwrite(buf,1,br,h); fclose(h); f_close(&f);
  char base[16]="SP400001"; printf("testo: %d %s\n", textcap_save(base), base);
  f_open(&f,base,FA_READ); h=fopen("out.txt","wb"); while(f_read(&f,buf,sizeof buf,&br)==FR_OK&&br) fwrite(buf,1,br,h); fclose(h); f_close(&f);
  return 0;
}
