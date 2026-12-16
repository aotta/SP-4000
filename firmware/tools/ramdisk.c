#include <string.h>
#include "ff.h"
#include "diskio.h"
#define NSEC (64*1024*2) /* 64 MB */
static unsigned char disk[NSEC][512];
DSTATUS disk_initialize(BYTE p){return 0;} DSTATUS disk_status(BYTE p){return 0;}
DRESULT disk_read(BYTE p,BYTE*b,LBA_t s,UINT c){memcpy(b,disk[s],c*512);return RES_OK;}
DRESULT disk_write(BYTE p,const BYTE*b,LBA_t s,UINT c){memcpy(disk[s],b,c*512);return RES_OK;}
DRESULT disk_ioctl(BYTE p,BYTE cmd,void*b){ if(cmd==GET_SECTOR_COUNT){*(LBA_t*)b=NSEC;return RES_OK;} if(cmd==GET_SECTOR_SIZE){*(WORD*)b=512;return RES_OK;} if(cmd==GET_BLOCK_SIZE){*(DWORD*)b=1;return RES_OK;} return RES_OK;}
