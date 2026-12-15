# AudioStudio Mobile

Player PWA per iPhone, con libreria locale e DJ set.

## Trasferimento da Music Library (Windows)
1. Nel desktop scegli i brani da trasferire, oppure lascia la selezione vuota per esportare tutta la libreria disponibile.
2. Premi **Esporta per Mobile** e salva il file `.aslibrary`.
3. Trasferisci il file sull'iPhone tramite File o un mezzo di tua scelta.
4. In Mobile, apri **Impostazioni → Music Library** e seleziona il pacchetto. Conferma l'importazione.
5. I brani importati sono riproducibili offline; il pacchetto originale può essere rimosso da File dopo il collaudo.

Il trasferimento è manuale e unidirezionale. Le reimportazioni conservano gli identificativi dei brani provenienti dal desktop e aggiornano le relative playlist senza cancellare i contenuti locali. Le playlist intelligenti sono fotografie della selezione al momento dell'esportazione; le raccolte nidificate non sono ancora importate. I file e i metadati non vengono inviati a server. Il browser può imporre limiti di spazio e supporto codec.

Test del lettore del pacchetto: `node --test library-package.test.js`.

## Episodi Fragmentation
In Creative Studio 3.1 seleziona l'audio finale, una copertina Episode Cover dell'anteprima (oppure il PNG ufficiale già esportato) e una tracklist con timestamp HH:MM:SS. Esporta il file `.frepisode`, trasferiscilo via File e importa da **DJ Set → Creative Studio**. Il PNG non viene ricolorato o rigenerato da Mobile. La reimportazione dello stesso numero episodio aggiorna l'episodio esistente, non lo duplica. I timestamp sono facoltativi ma non vengono stimati automaticamente. Test: `node --test fragmentation-package.test.js`.
