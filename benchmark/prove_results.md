# Risultati di `assist prove`

Python 3.13.2 su Windows, 399 s. Rigenera con `python benchmark/run_prove.py`.

| Prova | Risultato |
|---|---|
| Bug del corpus trovati | 18 su 20 |
| Falsi allarmi su funzioni riscritte senza cambiarle | 0 su 122 confrontate |
| Funzioni riscritte che non sa confrontare | 14 su 136 |
| Errori inseriti nella libreria standard | 20 trovati, 12 non visti, 8 senza esito, su 40 |

## Dettaglio

- Corpus, non trovato: caso_06_cache_scarta (same)
- Corpus, non trovato: caso_19_validazione_email (same)
- Errore inserito, same: `colorsys:157 rimozione return anticipato`
- Errore inserito, inconclusive: `difflib:1483 costante intera 1 -> 2 (off-by-one)`
- Errore inserito, same: `fnmatch:102 operatore di confronto == -> !=`
- Errore inserito, same: `graphlib:184 costante booleana False -> True`
- Errore inserito, inconclusive: `html:76 costante intera 158 -> 159 (off-by-one)`
- Errore inserito, inconclusive: `html:69 costante intera 6 -> 7 (off-by-one)`
- Errore inserito, inconclusive: `html:69 costante intera 4 -> 5 (off-by-one)`
- Errore inserito, inconclusive: `html:74 costante intera 134 -> 135 (off-by-one)`
- Errore inserito, same: `ntpath:592 operatore aritmetico + -> -`
- Errore inserito, same: `ntpath:201 rimozione return anticipato`
- Errore inserito, same: `ntpath:208 costante intera 3 -> 4 (off-by-one)`
- Errore inserito, same: `ntpath:206 costante intera 3 -> 4 (off-by-one)`
- Errore inserito, same: `posixpath:315 costante intera 0 -> 1 (off-by-one)`
- Errore inserito, same: `posixpath:244 negazione condizione if`
- Errore inserito, same: `posixpath:276 rimozione return anticipato`
- Errore inserito, same: `posixpath:443 operatore aritmetico + -> -`
- Errore inserito, inconclusive: `shlex:156 operatore booleano or -> and`
- Errore inserito, inconclusive: `shlex:120 negazione condizione if`
- Errore inserito, inconclusive: `shlex:207 negazione condizione if`
- Errore inserito, same: `textwrap:460 operatore booleano and -> or`
- Non confrontate, 11: nessun input generato e' accettato dalla funzione
- Non confrontate, 2: il risultato cambia a ogni esecuzione
- Non confrontate, 1: property (coperta solo tramite gli altri metodi)
