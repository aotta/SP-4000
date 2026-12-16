// File temporaneo del foglio corrente sulla microSD: le righe che stanno per
// uscire dalla memoria vengono scritte in SP400TMP.RAW (240 byte per riga).
// Si azzera a ogni foglio nuovo; SALVA esporta file temporaneo + memoria.
#ifndef SPOOL_H
#define SPOOL_H
#include <stdbool.h>
#include <stdint.h>
void spool_init(void (*msg)(const char *), void (*lost)(void));
void spool_start(int32_t from, bool (*mount)(void)); // (ri)comincia dalla riga 'from'
void spool_stop(void);
void spool_tick(void);  // da chiamare a ogni giro del ciclo principale
bool spool_active(void);
#endif
