# Case SP-400 Emulator (display 8" + RP2350-PiZero + HAT) - versione 2

Corpo sottile 186,6 x 152,6 x 19 mm con una "gobba" posteriore in basso a
destra (vista di fronte) per PiZero e HAT, profonda 39 mm in tutto.
Schermo inclinato di 30° su due piedini. Tutti i pezzi entrano nel piano della
Tina2 (il più grande è 99,2 x 76,3 mm (cornice) e 98,5 x 96 mm (retro)) e sono già orientati per la stampa, senza supporti.

- DB9 sul fianco destro della gobba
- microSD sul fondo, sotto la gobba (si alza leggermente il case per toglierla)
- pulsanti e LED sul retro della gobba
- presa di alimentazione USB-C da pannello sul fianco destro, subito sopra la gobba (pezzo retro_basso_dx)

## Versione 2.1 (29/11/2026) - IMPORTANTE
Le versioni precedenti degli STL erano specchiate (gobba a sinistra vista di fronte,
finestra della cornice spostata di 3,5 mm, HAT impossibile da montare con la microSD
verso il basso). Ristampa cornice, retro e gobba con questi file; i piedini sono uguali.
Gioco del pannello: 1,1 mm per lato in larghezza (parametro `GX`), 1,1 mm in altezza (`G`).
Tagli sfalsati: cornice divisa a 99,2 mm da destra, retro a 98,5 mm da sinistra (viste di fronte);
in alto e in basso una vite al centro attraversa il retro di un lato e la cornice dell'altro.

## Pezzi (cartella stl/)
| File | Note |
|---|---|
| cornice_basso_sx / basso_dx / alto_sx / alto_dx | cornice frontale (fronte sul piano) |
| retro_basso_sx / basso_dx / alto_sx / alto_dx | guscio posteriore sottile (retro sul piano) |
| gobba_schede | gobba con distanziali del HAT (retro sul piano) |
| piedino_sx / piedino_dx | sul fianco |

Consigliato PETG (o PLA), 3 perimetri, 20% di riempimento, layer 0,2 mm.

## Viteria (M2 con inserti filettati a caldo)
Inserti M2 da 3,5 x 3,9 mm. Fori: diametro 3,2 mm, profondità 4,4 mm (parametri `INSERT_D`, `INSERT_L`);
nella cornice il foro è profondo 4,0 mm per lasciare 1,2 mm di plastica sul fronte: spingi l'inserto a filo.
Gli inserti vanno sempre nel pezzo in cui si avvita la vite:
- 18 inserti nella cornice (dal retro) + 18 viti M2 x 16: dal retro del case, attraverso le colonne.
- 4 inserti nella flangia della gobba + 4 viti M2 x 6, avvitate dall'interno del retro.
- 2 inserti per la presa USB-C nel fianco di retro_basso_dx + 2 viti M2 x 6.
- 4 inserti nei distanziali della gobba per il HAT: M2 x 6 nei due fori lontani dal connettore;
  nei due vicini al connettore la vite attraversa PiZero, distanziale da 11 mm e HAT (M2 x 20).
- Piedini: 2 inserti nella cornice (sotto) + 2 nel retro/gobba; M2 x 6 davanti, M2 x 8 dietro.

## Montaggio
1. Incolla tra loro i 4 pezzi della cornice (cianoacrilica o epossidica) su un piano.
2. Appoggia il pannello nella cornice con il flat verso il basso (passa nella tacca centrale).
3. Fissa la scheda RTD2660H sul retro del pannello con biadesivo isolante in schiuma.
4. Avvita la gobba al pezzo retro_basso_dx (4 viti M2 x 6 dall'interno),
   poi PiZero + HAT sui distanziali: DB9 verso destra, microSD verso il basso.
5. Alimentazione: la presa USB-C da pannello si avvita dall'esterno sul fianco destro
   (2 inserti M2 nel pezzo retro_basso_dx + 2 viti M2 x 6). Misure:
   piastrina 20,5 x 6,8 mm, fori a 16 mm (misurati), foro passante 12,5 x 5,5 mm
   (parametri `USB_PLATE`, `USB_HOLES`, `USB_OPEN`). Salda V e G a J3 insieme al
   cavetto del display; D+ e D- restano liberi.
   J3 alimenta così anche la PiZero (dai pin 5V). Non collegare insieme
   questa presa e l'USB-C della PiZero al PC.
6. Collega il cavo HDMI piatto, chiudi con le viti M2 x 16, avvita i piedini.

## Da verificare prima di stampare tutto
- Spessore del corpo (`D_THIN` = 19 mm): sufficiente per la scheda RTD2660H con
  le spine HDMI piatta e micro-USB (circa 11 mm dietro il pannello).
- Posizione del flat: tacca di 50 mm centrata (`FPC_X`, `FPC_W`).
- Altezza dei pulsanti (`HAT_TOP_FROM_PLATE`): con i cappucci attuali restano 1-2 mm sotto la superficie.
- Presa USB-C: interasse fori 16 mm misurato.
Consiglio: stampa prima la gobba e retro_basso_dx e prova le schede e la presa.

## Rigenerare i pezzi
Servono Python 3 e numpy: modifica i parametri in `case_gen.py`, poi
`python3 case_gen.py out && python3 export_parts.py out stl`
(`python3 fitcheck.py` controlla che le schede non tocchino il case).

## Giunto centrale del retro (giunto_centrale.stl + dima_giunto.stl)
Tiene uniti i 4 pezzi del retro al centro.
1. Accosta i 4 pezzi del retro con l'esterno verso l'alto e appoggia la dima sull'incrocio dei tagli,
   con la croce incisa sopra le due fessure. Fissala con del nastro e fora i 4 fori da 2,4 mm.
2. Scalda 4 inserti M2 nella piastrina (fori ciechi, profondi 4,4 mm).
3. Appoggia la piastrina all'esterno, centrata sui fori, e avvita da dentro 4 viti M2 x 6.
   La faccia liscia della piastrina resta all'esterno.
