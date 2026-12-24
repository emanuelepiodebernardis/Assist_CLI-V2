# Assist CLI: porta prove, non voti

> **Nota (24 dicembre 2026).** Le parti segnate *[progetto]* descrivono la
> versione 0.2.0 (commit d30ed35), non la linea attuale. La 5.2.1 aveva già
> sandbox, mutation testing, più provider, TypeScript, licenza e CI; la 6.0
> ha aggiunto il confronto di comportamento consigliato qui (`assist prove`)
> e corretto l'installazione. Restano validi il confronto con gli altri
> strumenti e le fonti.

La direzione che ti consiglio è far diventare Assist CLI un **secondo parere su codice Python basato su prove**: ogni affermazione dice da quale controllo viene, ciò che non è stato controllato è dichiarato, e decidi sempre tu. Il passo più ambizioso è eseguire il codice prima e dopo un refactor e mostrare le differenze di comportamento. Vale la pena provarci, ma la domanda per ora è solo indiretta, quindi va verificata prima di costruire molto. L'idea di partenza, dare al modello fatti di analisi statica, è giusta ma **non è unica**: CodeRabbit, Semgrep e Skylos ne hanno già una versione. Inoltre oggi il progetto si installa rotto, passa al modello fatti falsi e mostra un voto che il modello si dà da solo. Le prime cose da fare, prima di riprendere la v0.3.0, sono quattro: riparare l'installazione, togliere i fatti falsi, far vedere il codice al self-check e smettere di chiamare "qualità" un'autovalutazione. Subito dopo serve un piccolo set di bug seminati, perché senza quello non puoi sapere se una modifica aiuta.

**Come leggere le affermazioni.** Un link indica un fatto preso da una fonte. *[progetto]* indica un fatto letto o misurato sul tuo codice il 23 dicembre 2026 (commit d30ed35). *[deduzione]* indica una nostra conclusione, che puoi contestare. I concorrenti sono stati confrontati leggendo documentazione e README, non provandoli.

## L'idea ha già concorrenti, e alcuni sono più avanti

| Progetto | Cosa fa meglio | Punto debole | Lo copriamo oggi? | Cosa prendere |
|---|---|---|---|---|
| **Open Code Review** (Alibaba, Apache-2.0) | Codice deterministico sceglie file e regole. Un revisore separato vede il diff, prova a smentire ogni commento e può solo toglierne ([paper](https://arxiv.org/abs/2608.09290)) | Il [README](https://raw.githubusercontent.com/alibaba/open-code-review/main/README.md) non parla di analizzatori statici né di test | **No.** `review` inietta fatti, ma in parte falsi; `diff` non ne passa nessuno *[progetto]* | Il revisore che può solo togliere; l'uso come skill dentro altri agenti |
| **Skylos** (Apache-2.0) | Codice morto, segreti e pacchetti inesistenti senza LLM né account. Ha SARIF, hook e gate CI; dichiara 21 PR di pulizia accettate in 19 repository ([README](https://github.com/duriantaco/skylos)) | Superficie di comandi molto ampia; l'LLM è un percorso secondario | **Solo in parte.** I tuoi 7 comandi sono più semplici, ma sul codice morto sei molto indietro | I canali di distribuzione. Non inseguirlo sul codice morto |
| **agentic-code-reviewer** (MIT) | Ricontrolla ogni segnalazione con regex, AST, simboli e taint e la etichetta da `confirmed` a `rejected`. Supporta sei provider ([README](https://github.com/royxforge/agentic-code-reviewer)) | 2 stelle, un solo autore, nessuna release; il codice "non viene mai eseguito" | **No, potremmo.** Nemmeno noi eseguiamo nulla *[progetto]* | Le etichette di prova per ogni segnalazione |
| **CodeRabbit** (proprietario) | Passa i risultati dei linter come [indizi da verificare](https://docs.coderabbit.ai/tools), non come verità | Serve un account. In uno studio su 31.073 coppie commento/risposta, il [56,3% è stato respinto](https://arxiv.org/abs/2607.03316) | **Account: sì**, basta la tua chiave Anthropic. **Rumore: non dimostrato** | La formula "verifica questo", con strumento e riga |
| **Claude Code** (proprietario) | [`/code-review`](https://code.claude.com/docs/en/code-review-local) in locale su branch, file o PR. Ha [output JSON con schema e costo](https://code.claude.com/docs/en/headless) | Precisione 7-16% nel [test di Alibaba](https://arxiv.org/abs/2608.09290), fatto da un concorrente su una versione vecchia | **Poco.** Anche lui, senza `--fix`, si limita a segnalare | Livelli di confidenza, JSON, costo stampato |
| **Codex** (Apache-2.0) | [`/review`](https://learn.chatgpt.com/docs/code-review.md?surface=cli) non tocca i file; in modalità non interattiva è [in sola lettura e accetta uno schema](https://learn.chatgpt.com/docs/non-interactive-mode) | Nello stesso test trova il 5% dei problemi, con precisione 28% | **Non dimostrato**: non abbiamo misure nostre | Output con schema; pochi problemi, solo gravi |
| **Aider** (Apache-2.0) | [Mappa del repository](https://aider.chat/docs/repomap.html) ordinata per importanza e con un limite di token; [lint e test](https://aider.chat/docs/usage/lint-test.html) letti dal codice di uscita | Quasi fermo: ultimo push a [maggio 2026](https://api.github.com/repos/Aider-AI/aider). Modifica i file | **Sì sulle modifiche**: Assist non tocca mai il codice. **No sul contesto** | L'idea della mappa, riscritta con `ast` |

Per chi già paga Claude Code o Codex, `review`, `diff`, `generate`, `refactor`, `test` ed `explain` sono in gran parte ridondanti *[deduzione]*. Non conviene quindi presentarsi come "revisore AI generico".

I punti deboli altrui che copri **davvero oggi** sono pochi: nessuna modifica non richiesta, nessun account oltre alla chiave, un numero massimo di chiamate fisso e la regola "conserva il bug e segnalalo". Il più importante, invece, lo condividi. In uno studio su 20.574 sessioni reali con agenti, il [22,58% degli episodi problematici](https://arxiv.org/html/2605.29442) riguarda resoconti inesatti del proprio lavoro (è una quota degli episodi problematici, non di tutte le sessioni). Il tuo `quality_score` è assegnato dallo stesso modello che ha scritto la bozza, e il verificatore imposta `coherent_with_task = True` in ogni caso (`assist/core/verifier.py`) *[progetto]*.

Ci sono anche progetti piccoli da tenere d'occhio. [AI-SLOP-Detector](https://github.com/flamehaven01/AI-SLOP-Detector) produce una ricevuta `snapshot`/`prove` e lascia decidere la persona, ma non esegue il codice. [Pinion](https://github.com/namojo/pinion) lo esegue e genera test che fissano il comportamento attuale, di base solo per funzioni pure. [Roam-code](https://github.com/Cranot/roam-code) dichiara di confrontare una riscrittura con risultati registrati. La nicchia è poco affollata, non vuota.

## I fatti statici aiutano solo se sono pochi e veri

Il dato più scomodo viene da **SWR-Bench**, uno studio accademico: aggiungere report grezzi di analisi statica a un prompt semplice lo ha reso il peggiore strumento provato. La [precisione è scesa da 9,22% a 2,79%](https://arxiv.org/abs/2509.01494) e i falsi positivi per PR sono saliti da 1,90 a 6,18.

Altri studi mostrano che il metodo può funzionare, se il fatto è presentato come cosa da verificare. In un test di sicurezza, chiedere al modello di controllare ogni segnalazione ha portato al [96,9% di rilevamento](https://arxiv.org/abs/2602.16741). È però un solo autore, con 100 campioni.

"Trusting the Tool" aggiunge una sfumatura: i falsi *allarmi* non hanno peggiorato l'accuratezza in modo significativo, mentre le false *rassicurazioni* hanno tolto [fino a 19 punti](https://arxiv.org/abs/2610.32876) al rilevamento. Riguarda funzioni C/C++ isolate, quindi vale come indizio. Non abbiamo trovato studi sulla review generale di Python con i modelli Claude attuali: **solo una misura tua può chiudere la questione**.

Nel tuo caso il rischio è concreto *[progetto]*:

- **Codice morto.** Il rilevatore segna come morte **301 funzioni su 348**, perché cerca le chiamate solo nello stesso file. Il prompt presenta quei dati come "fatti rilevati". Vulture, sullo stesso repository, segnala 4 funzioni o metodi.
- **Self-check cieco.** In `review` ed `explain` il self-check non riceve il codice sorgente, quindi non può smentire nulla. Manca anche nel prompt di correzione di entrambi (`assist/core/prompt_templates.py`).
- **Rassicurazione implicita.** `diff` passa contesti vuoti, ma il README parla di verifica tra file. Deve dire "non analizzato".

Anche il voto va ripensato. Su modelli del 2023-24 la confidenza dichiarata è risultata [peggiore del prevedere sempre la media](https://arxiv.org/html/2402.02047v4); per i modelli di fine 2026 non abbiamo trovato misure. Il ciclo limitato invece è difendibile: con feedback di esecuzione, [due giri catturano circa il 76-95% del guadagno](https://arxiv.org/html/2604.10508v1), pur su benchmark facili. Il tetto di 2 correzioni può restare. Quello che manca è un segnale esterno che le guidi.

### Dove sta il limite di questa tecnologia

Nessuno trova tutto. Su 174 difetti Python verificati, i migliori agenti ne trovano [circa un terzo](https://arxiv.org/abs/2611.02566). Un altro test arriva al [71,9% nei primi cinque commenti](https://arxiv.org/abs/2610.13668), contro il 47,7% di cinque mesi prima; tra gli autori c'è Microsoft, che possiede lo strumento vincente. I due numeri non sono confrontabili tra loro.

Nello stesso studio più agenti danno +4,7% a **5,55 volte il costo**, mentre un prompt migliore dà fino a +5,8% a 1,10 volte. I modelli migliorano da soli: conviene investire in ciò che un modello nuovo non ti regala, cioè fatti corretti, esecuzione e resoconti onesti *[deduzione]*.

## Provare un refactor eseguendolo: buona scommessa, domanda da verificare

**A favore.** In uno studio del 2026, tra il [18,58% e il 35,14% dei refactor](https://arxiv.org/html/2602.15761) generati da sei modelli cambiava il comportamento, e il **21,65% di quelli sbagliati superava tutti i test esistenti**. Sono programmi brevi e modelli fino a GPT-4o, quindi non è il tasso da aspettarsi oggi. Sul lato bisogno, il [76% degli intervistati da Sonar](https://www.sonarsource.com/developer-survey-report-2027.pdf) genera codice più in fretta di quanto riesca a verificarlo e l'85% dice che il proprio team usa l'AI per i refactor. Sonar però vende verifica del codice.

**Contro.** Nessuna fonte mostra persone che chiedono proprio questo strumento. Pinion, il più simile, ha 0 stelle e 53 download nell'ultimo mese; ha avuto un solo giorno di attività, quindi il dato può indicare poca domanda o nessuna distribuzione. I mattoni sono pubblici: Hypothesis genera già [test di equivalenza tra due funzioni](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html). E un utente di Claude Code può chiedergli di lanciare i test prima e dopo. Il tuo vantaggio starebbe nella procedura ripetibile e nel resoconto onesto, non in una tecnologia esclusiva *[deduzione]*.

La verifica può salire per gradi, fermandosi dove il codice non permette altro:

1. Confronto AST di nomi, firme e decoratori, senza eseguire nulla.
2. Test esistenti sulla versione vecchia e su quella nuova.
3. Test che fissano il comportamento dell'originale, se la copertura è bassa.
4. Stessi input casuali alle due versioni, per funzioni annotate e senza effetti esterni.

Il risultato sarebbe una ricevuta come questa (**esempio inventato**):

```text
Refactor di calcola_sconto()                  livello raggiunto: 4 su 4
  firma pubblica       invariata
  test esistenti       12 passati prima, 12 dopo
  confronto su input   500 input provati, 1 DIFFERENZA
                       quantita=0 -> prima: 0.0   dopo: ZeroDivisionError
  mypy                 non eseguito (non installato)
Decidi tu: applicare, correggere o scartare.
```

**Cosa non si può provare.** L'equivalenza in generale: anche CrossHair, che cerca controesempi con un risolutore, quando non ne trova [non dà una dimostrazione](https://crosshair.readthedocs.io/en/latest/diff_behavior.html). La frase corretta è "nessuna differenza trovata con N input", mai "comportamento preservato". Codice con rete, database, orologio, casualità o async si fermerà quasi sempre al livello 2 o 3 *[deduzione]*. Non abbiamo trovato dati su quante funzioni reali arrivino al livello 4.

**Eseguire codice cambia i rischi.** Timeout e copia temporanea evitano incidenti ma non sono una barriera di sicurezza. OpenAI, per isolare Codex su Windows, ha avuto bisogno di [utenti dedicati, regole firewall e permessi di amministratore](https://openai.com/index/building-codex-windows-sandbox/): non costruirlo tu. Bastano consenso esplicito, copia temporanea, ambiente senza chiavi API e, come opzione, Docker senza rete.

### Come testare la domanda spendendo poco

Prima di toccare Assist, scrivi uno script usa e getta per i livelli 2 e 4. Provalo su 5-10 repository Python reali con pochi test, di cui ti fidi e in un ambiente sacrificabile. Per ognuno scegli una funzione, fai fare il refactor a un agente qualsiasi e produci la ricevuta. Poi mostrala a chi mantiene quel codice, partendo da persone che conosci invece che da PR non richieste, e chiedi: "La useresti sul tuo prossimo refactor? Me ne mandi uno?".

Fissa le soglie prima di iniziare. Le mie proposte *[deduzione]*:

- **Vai avanti** se almeno 3 delle persone contattate (al massimo una decina) ti mandano un refactor loro e lo script trova almeno una differenza reale che i test non vedevano.
- **Ridimensiona** se meno di metà delle funzioni supera il livello 2: resta un'opzione di `refactor`, non l'identità del prodotto.
- **Fermati** se i commenti sono gentili ma nessuno porta codice proprio.

## Il piano: riparare, misurare, poi riprendere la v0.3.0

### Prima della v0.3.0: una v0.2.1 di correttezza

| Intervento | Perché | Fatto quando |
|---|---|---|
| **1. Installazione.** Dichiara `python-dotenv` e `rich`; limita `anthropic>=0.100,<1`; porta `registry.yaml` e skill dentro il pacchetto; allinea la versione; aggiungi il file `LICENSE`; crea una CI | In un ambiente pulito `assist --help` va in crash. Aggiunto `python-dotenv`, ogni chiamata LLM fallisce perché l'SDK 2.25.0 non accetta più `temperature`. La wheel non contiene né registry né skill *[progetto]* | La CI, su Windows e Linux, installa la wheel in un ambiente vuoto e fuori dal repository esegue `--help` e un comando. Il client vero gira contro un server HTTP finto, non contro il mock |
| **2. Fatti veri.** Togli subito il codice morto dal prompt; poi usa Vulture su tutto il progetto. La lista di esclusioni di TECH_DEBT 5.1 non basta | 301 su 348 | Nessun `__init__`, override o test segnalato su questo repository. Ogni fatto porta strumento, regola, riga e confidenza; chi non ha girato risulta "non eseguito" |
| **3. Self-check che vede il codice** in `review` ed `explain`, anche in correzione | Oggi giudica alla cieca | Un test offline fallisce se un prompt di controllo o correzione non contiene il sorgente |
| **4. Resoconto onesto.** Rinomina il voto "autovalutazione del modello, non calibrata"; elimina `coherent_with_task`; controlla la sintassi di `test`; leggi `stop_reason`; mostra token e costo | `def broken(:` oggi passa come test valido. JSON illeggibile e output troncato non vengono segnalati *[progetto]* | `def broken(:` dà `passed=False`. Troncamento e JSON non valido danno "controllo incompleto" e un codice di uscita diverso da zero |
| **5. Mini valutazione** (ultima sezione) e, in parallelo, il test della domanda | Ogni scelta successiva dipende da questi numeri | Esiste una misura di partenza salvata, ripetibile con un comando |

### Dentro la v0.3.0: stesso tema, criteri diversi

Hai già migrato le 8 skill ed estratto i template, quindi non butterei via l'Epic 1. C'è però un problema nei criteri di uscita: la roadmap richiede `quality_score` pari o superiore alla v0.2.0 (per esempio `review` ≥ 0.91) e spera in un +0.02. **Sono voti che il modello si assegna**, quindi non possono dire se il refactor ha peggiorato qualcosa. Sostituiscili con i risultati della mini valutazione.

| Epic | Cosa cambia | Perché | Fatto quando |
|---|---|---|---|
| **1. Agente unico e skill** | Tieni. Sposta i campi tuoi in un file `runtime.yaml` accanto a `SKILL.md` e usa nomi con il trattino | Lo standard ammette [solo sei campi](https://agentskills.io/specification) e vieta gli underscore: così le skill diventano leggibili anche da altri agenti | `skills-ref validate` passa su tutte; una skill di prova si aggiunge senza toccare Python |
| **2. Contesto stabile e variabile** | **Anticipa qui la disposizione** pensata per la cache, oggi rinviata alla v0.4: skill in `system`, poi codice e contesto, infine istruzioni e bozza | La cache funziona per [prefisso identico](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Se la rinvii, riscrivi i template due volte | Un test offline verifica che i passi di una stessa esecuzione abbiano prefisso identico byte per byte |
| **2 bis. Cache attiva** | Accendila solo dopo una misura | Cambiare schema tra i passi [invalida la cache](https://platform.claude.com/docs/en/build-with-claude/structured-outputs). Secondo un nostro calcolo, non una misura, con due sole chiamate costerebbe il 25% in più | `usage` mostra un costo totale più basso su esecuzioni reali |
| **2 ter. Segnalazioni strutturate** (nuovo) | File, riga, citazione, origine (strumento o modello), esito: confermata, smentita, incerta | Un controllo senza LLM scarta i riferimenti inventati. Prova che la riga esiste, non che il giudizio sia giusto | Una citazione assente dal sorgente non arriva mai come "confermata" |
| **3. TaskTarget** | Tieni; aggiungi a `diff` i simboli cambiati e chi li chiama | Oggi `diff` non riceve analisi | Se cambia una firma e il chiamante sta in un altro file, il chiamante compare nel contesto |
| **4. Debiti tecnici** | Il percorso delle skill (6.4) passa all'intervento 1. Encoding e pipe restano. Rivedi i `max_tokens` proposti (4000, 8000, 2000) | Sonnet 5.6 costa meno del 4.6 a listino, ma [ragiona sempre e quei token contano nel limite](https://platform.claude.com/docs/en/models/sonnet-5-6/migration-guide) | Passaggio a SDK 2.x, senza `temperature` e con `effort`, solo se la mini valutazione non peggiora |
| **5. Ollama** | Tieni, per ultima. Togli dal README previsto "10-25% in meno": la roadmap non cita una fonte | Sotto 24 GB di VRAM Ollama usa [4k token di contesto](https://docs.ollama.com/context-length): le sole skill di review (26.206 caratteri) non ci stanno | Se il prompt stimato supera il contesto configurato, il comando si rifiuta di partire |

`claude-sonnet-4-6` non è deprecato, ma può essere ritirato [dal 17 febbraio 2027](https://platform.claude.com/docs/en/about-claude/model-deprecations). Non c'è una data annunciata e il preavviso è di almeno 60 giorni, quindi non è un'emergenza.

### Dopo la v0.3.0

| Intervento | Rispetto alla roadmap | Fatto quando |
|---|---|---|
| **PyPI e `uvx`** | **Anticipa** dalla v1.0: ogni altro canale ne dipende. Prima decidi il nome (TECH_DEBT 11.1), perché cambiarlo dopo costa; non abbiamo controllato se è libero | `uvx <nome> --help` funziona su un computer senza il repository |
| **Skill che richiama la CLI** da Claude Code o Codex | Nuovo, prima di MCP. In [un solo test](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills) la CLI ha usato 1.421 token, la skill 3.315, un server MCP con 2 strumenti 23.228 | Un altro agente riceve i soli fatti deterministici, senza una seconda chiave API |
| **Mappa dei simboli con limite di token** | Sostituisce `CrossFileAnalyzer`, che oggi produce circa 52.000 caratteri *[progetto]* | Il limite non viene mai superato, si taglia per simbolo intero e l'elenco degli esclusi è visibile |
| **`test --verify`** | Nuovo, su consenso | Riporta test generati, eseguiti e passati. Un'asserzione che contraddice il codice arriva a te come possibile bug, mai corretta in silenzio |
| **`refactor --verify`** | **Solo se il test della domanda è positivo** | Su coppie di prova con differenze note le segnala, dichiara il livello raggiunto e non scrive mai "preservato" |
| **SARIF, pre-commit, GitHub Action** | Dopo le segnalazioni strutturate, solo per i controlli deterministici | La CI può fallire per un fatto di strumento, mai per un'opinione del modello |

### Cosa non costruire

Lascia perdere review con più agenti, modifiche autonome, bot per PR, linter tuoi, embedding e una sandbox Windows fatta in casa. Evita anche LiteLLM come dipendenza: nel 2026 ha avuto [versioni malevole che rubavano credenziali](https://docs.litellm.ai/blog/security-incident-oct-21-2026-attack-chain), e per due provider basta un piccolo adattatore. MCP, VS Code e marketplace possono aspettare una richiesta reale. L'output in italiano tienilo come opzione: non abbiamo trovato prove di domanda, quindi per farti conoscere serve l'inglese.

### Dove CLAUDE.md va cambiato

Quasi tutto il piano rispetta i tuoi principi. Quattro punti vanno invece cambiati apertamente:

- **Regola 7 (self-validation).** La correzione parte da una prova, come un errore, un test fallito o una segnalazione smentita, non da un voto. Il limite di 2 resta.
- **Invariante su `quality_score` tra 0 e 1.** Diventa un'autovalutazione facoltativa, separata dagli esiti dei controlli.
- **Esecuzione di codice.** Serve un modulo dedicato con un esecutore finto per i test offline. Gli agenti continuano a non toccare il filesystem, e senza `--verify` non si esegue nulla.
- **Test solo con mock.** Resta vero per la suite normale; la valutazione con API vera sta a parte e parte solo su richiesta.

C'è anche una regola già violata: la mappa degli agenti e il numero di correzioni sono scritti in `assist/core/orchestrator.py`. L'Epic 1 può chiuderla.

## Una valutazione piccola che ti dica se migliori

Non usare SWE-bench: misura agenti autonomi, e OpenAI ha [smesso di riportare la versione Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) per difetti nei test. Anthropic consiglia di partire da [20-50 casi semplici presi da errori reali](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), con controlli deterministici dove possibile. Questa è la nostra proposta *[deduzione]*:

| Gruppo | Casi | Cosa misuri |
|---|---|---|
| `review` | 15 file con un bug seminato, 10 puliti | Bug trovati, falsi positivi per file, citazioni valide |
| `refactor` | 10 funzioni con test | Test ancora verdi, firma invariata, differenze trovate |
| `test` | 10 funzioni, alcune con un bug | Test che partono e passano; bug segnalato o "congelato" nel test |
| Analizzatori | Casi piccoli, offline | Fatti falsi, a partire dal codice morto |

**Esperimento 1, fatti accesi o spenti.** Stessi file di `review`, tre varianti: nessun fatto, fatti filtrati con la formula "verifica", fatti grezzi di oggi. Tieni i fatti se la variante filtrata trova almeno 2 bug in più su 15 senza aumentare i falsi positivi sui file puliti. Altrimenti spegnili di default e mostrali separati dal testo del modello.

**Esperimento 2, stesso numero di chiamate.** Il ciclo attuale ne usa da 2 a 4 in `review` e da 2 a 6 in `generate`, `refactor` e `test` *[progetto]*. Sui compiti che producono codice confronta quattro varianti:

- **A:** una sola bozza.
- **B:** il ciclo attuale.
- **C:** bozza più correzione guidata da errori veri, con al massimo le chiamate di B.
- **D:** più bozze indipendenti, quante le chiamate usate da B in quel caso, con scelta deterministica della migliore.

Il confronto serve perché uno studio del 2026 trova che, a parità di spesa, [generare più candidati e scegliere con un analizzatore](https://arxiv.org/pdf/2610.38977) eguaglia o batte l'auto-raffinamento. È un preprint con un solo autore. Se B non supera A, elimina il self-check e risparmia le chiamate. Per `review` confronta invece il ciclo attuale con una verifica in una chiamata nuova che vede il codice.

Fai **3 prove per caso** e confronta sempre gli stessi casi. Con 15 bug, uno solo vale 6,7 punti: vedrai solo differenze grandi, quindi ignora quelle piccole. Registra token, costo e tempo. Salva anche il `quality_score` accanto all'esito reale: se non distingue i casi buoni da quelli cattivi, hai la prova locale per eliminarlo.

## Conclusione

Il tuo vantaggio possibile non è un'architettura più elegante. `agentic-code-reviewer` ha un disegno molto vicino a questo, e per certi versi più avanzato, e ha 2 stelle. Contano di più un'installazione che funziona, una prova che altri possano ripetere e un posto dove trovarti.

La domanda che decide il futuro del progetto non è tecnica: qualcuno ti manderà un suo refactor da controllare? Se sì, `--verify` diventa il centro del prodotto. Se no, resta comunque un assistente piccolo e prevedibile che dice con precisione che cosa ha controllato e che cosa no.
