# `assist prove`: il refactor ha cambiato il comportamento?

Esegue la versione vecchia e quella nuova di un modulo sugli stessi input
e mostra dove differiscono. Non usa modelli AI.

## Come si usa

```bash
assist prove app/prezzi.py                      # contro git HEAD
assist prove app/prezzi.py --against main       # contro un altro commit
assist prove nuovo.py --old vecchio.py          # contro un file
assist prove app/prezzi.py --write-test tests/test_prezzi_regressione.py
```

| Uscita | Significato |
|---|---|
| 0 | nessuna differenza trovata |
| 1 | almeno una differenza, o una firma che rompe chi chiama |
| 2 | confronto incompleto: almeno una funzione non confrontabile |

## Come leggere "nessuna differenza"

Vale per gli input provati, non è una dimostrazione. Per dargli un peso,
`prove` inserisce errori apposta nella versione vecchia e conta quanti ne
scoprono gli stessi input. "5 su 6" è una buona indicazione; quando sono
meno della metà il report scrive **prova debole**, e conviene aggiungere
un test a mano.

## Cosa confronta

Valore restituito, tipo di eccezione, argomenti modificati, stato
dell'oggetto, testo stampato, mancata terminazione. Per i metodi, metà dei
casi chiama prima altri metodi della classe, così l'oggetto non è sempre
appena creato.

Non conta come differenza:

- il messaggio di un'eccezione, se il tipo è lo stesso;
- uno scarto nei decimali entro 1e-9 (errori di arrotondamento);
- `TypeError` al posto di `AttributeError`, o viceversa;
- senza annotazioni di tipo, gli input che già l'originale rifiuta con uno
  di quei due errori.

## Limiti noti

- Le funzioni che usano disco, rete o processi vengono bloccate ed elencate
  come non confrontate.
- Non sa costruire parametri di classi definite in altri moduli, né
  confrontare funzioni asincrone o property.
- Uno stato che nessun metodo pubblico sa creare non viene raggiunto.
- Confronta un file alla volta: gli altri file del progetto sono quelli
  attuali in entrambe le versioni.
- La protezione dagli effetti esterni evita incidenti, non ferma codice
  ostile. Per codice non fidato usa `--docker`.

## Risultati misurati

Da `python benchmark/run_prove.py` (dettaglio in
[`benchmark/prove_results.md`](../benchmark/prove_results.md)):

- **Bug del corpus: 18 su 20.** Il caso 19 non è osservabile: togliere gli
  spazi non cambia il risultato di quella funzione (verificato su 97.656
  stringhe). Il caso 06 richiede uno stato che la classe non permette di
  creare dai suoi metodi, ed è un limite reale.
- **Falsi allarmi: 0 su 122** funzioni della libreria standard riscritte
  senza cambiarne il comportamento. Le riscritture sono di due soli tipi
  (if/else invertiti, risultato passato da una variabile).
- **Errori inseriti a caso nella libreria standard: 20 trovati su 40**, 12
  non visti e 8 senza esito. Tra i non visti possono esserci alterazioni
  senza effetto: non sono stati esaminati uno per uno. Quasi tutto quel
  codice è senza annotazioni di tipo, il caso più difficile.

In pratica: una differenza segnalata va presa sul serio; la sua assenza
aiuta, ma non sostituisce i test.
