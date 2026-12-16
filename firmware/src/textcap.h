// Testo ricevuto dall'SC-3000 (modo testo del plotter) salvato a parte:
// con LLIST si ottiene il listato in chiaro (.BAS), altrimenti un .TXT.
#ifndef TEXTCAP_H
#define TEXTCAP_H
#include <stdbool.h>
#include <stdint.h>
void textcap_start(bool (*mount)(void)); // azzera (foglio nuovo)
void textcap_byte(uint8_t c);            // ogni byte passato al plotter
void textcap_tick(void);                 // scrive il buffer sulla microSD
bool textcap_active(void);
// salva come <base>.BAS o <base>.TXT (base viene completato con l'estensione);
// false se non c'e' testo
bool textcap_save(char *base);
#endif
