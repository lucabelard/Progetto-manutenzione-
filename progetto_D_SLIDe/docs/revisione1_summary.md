# Riepilogo Revisione 1 - Progetto D (SLIDe Benchmark)

Questo documento riassume i risultati della verifica strutturale dei dataset di training (`nf11.csv`, `nf12.csv`, `nf13.csv`), le principali osservazioni emerse dall'analisi esplorativa e i vincoli del repository ufficiale `DXC_SLIDe` in vista delle revisioni successive.

## 1. Mappatura colonne CSV e variabili fisiche

Tutti e tre i file CSV di training contengono 20 colonne separate da `;`. Nella tabella seguente è riportata la corrispondenza con le variabili fisiche del benchmark e con i punti di lavoro nominali.

| Colonna CSV | Nome in `DXC_SLIDe` | Sezione / Anello | Simbolo | Descrizione | Unità | Nominale |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `t` | `t` | Generali | $t$ | Tempo di campionamento | s | - |
| `B` | `B` | Generali | $B$ | Flusso combustibile (carico caldaia) | % | 85.0 |
| `FS2` | `FS2` | Generali | $F_2^S$ | Portata vapore in ingresso sezione 3 | kg/s | 117.0 |
| `TS2` | `TS21` | Sezione 3 | $T_2^S$ | Temperatura vapore in ingresso sezione 3 | °C | 420.0 |
| `GV3` | `GV3` | Sezione 3 | $G_{V3}$ | Posizione valvola attemperatore 3 | % | 55.4 |
| `FS3` | `FS3` | Anello 3.1 | $F_3^S$ | Portata vapore dopo attemperatore 3 | kg/s | 118.8 |
| `TS31` | `TS31` | Anello 3.1 | $T_{3.1}^S$ | Temperatura vapore dopo attemperatore 3 | °C | 410.0 |
| `SP31` | `SP31` | Anello 3.1 | $SP_{3.1}$ | Setpoint temperatura anello 3.1 | °C | 410.0 |
| `CV31` | `CV31` | Anello 3.1 | $CV_{3.1}$ | Segnale di controllo anello 3.1 | % | 55.4 |
| `TS32` | `TS32` | Anello 3.2 | $T_{3.2}^S$ | Temperatura vapore uscita sezione 3 | °C | 492.0 |
| `SP32` | `SP32` | Anello 3.2 | $SP_{3.2}$ | Setpoint temperatura anello 3.2 | °C | 492.0 |
| `CV32` | `CV32` | Anello 3.2 | $CV_{3.2}$ | Segnale di controllo anello 3.2 | % | 41.0 |
| `GV4` | `GV4` | Sezione 4 | $G_{V4}$ | Posizione valvola attemperatore 4 | % | 60.1 |
| `FS4` | `FS4` | Anello 4.1 | $F_4^S$ | Portata vapore dopo attemperatore 4 | kg/s | 120.2 |
| `TS41` | `TS41` | Anello 4.1 | $T_{4.1}^S$ | Temperatura vapore dopo attemperatore 4 | °C | 479.0 |
| `SP41` | `SP41` | Anello 4.1 | $SP_{4.1}$ | Setpoint temperatura anello 4.1 | °C | 479.0 |
| `CV41` | `CV41` | Anello 4.1 | $CV_{4.1}$ | Segnale di controllo anello 4.1 | % | 60.1 |
| `TS42` | `TS42` | Anello 4.2 | $T_{4.2}^S$ | Temperatura vapore uscita sezione 4 | °C | 540.0 |
| `SP42` | `SP42` | Anello 4.2 | $SP_{4.2}$ | Setpoint temperatura anello 4.2 | °C | 540.0 |
| `CV42` | `CV42` | Anello 4.2 | $CV_{4.2}$ | Segnale di controllo anello 4.2 | % | 52.7 |

Nota sui nomi colonna: nei file di training ufficiali (`nf11`, `nf12`, `nf13`) la quarta colonna è denominata `TS2`, mentre nel template `DXC_SLIDe` (`DiagnosisSystemClass.py` ed `example_data.csv`) è denominata `TS21`. Lo script `src/data_loader.py` gestisce questa differenza tramite l'opzione `align_template_names=True`.

## 2. Integrità dei dati e asse temporale

Dalla verifica effettuata con `src/data_loader.py`:

| Dataset | Righe | Colonne | Durata | Passo $\Delta t$ | Regolare | NaN / Inf | Duplicati |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `nf11.csv` | 345 601 | 20 | 96.00 h | 1.0 s | Sì | 0 / 0 | 0 |
| `nf12.csv` | 345 601 | 20 | 96.00 h | 1.0 s | Sì | 0 / 0 | 0 |
| `nf13.csv` | 86 401 | 20 | 24.00 h | 1.0 s | Sì | 0 / 0 | 0 |

- Tutti i segnali sono numerici (`float64`, con `t` in `int64`; in `nf13` anche `SP32` e `SP42` risultano `int64` perché costanti rispettivamente a 492 °C e 540 °C).
- Non sono presenti buchi temporali, campioni mancanti o righe duplicate: i dati non richiedono imputazione o ricampionamento.

## 3. Osservazioni principali dall'EDA

I grafici generati da `src/eda_rev1.py` sono salvati in `outputs/figures/`.

### Ingressi principali (`01_ingressi_principali.png`)
- Il carico caldaia `B` oscilla attorno al punto di lavoro nominale (~85%, range circa 80–92.5%) con un andamento ciclico marcato.
- La portata di vapore in ingresso `FS2` segue fedelmente le variazioni di `B` (correlazione $r = 0.943$ su `nf11`), oscillando tra circa 109 e 129 kg/s (media ~116.8 kg/s).

### Comportamento degli anelli di controllo e struttura in cascata (`02a` – `02d`)
- Le due sezioni operano in **controllo in cascata**: i segnali di controllo degli anelli esterni (`CV32` e `CV42`) determinano linearmente i setpoint degli anelli interni (`SP31` e `SP41`), come confermato dalla correlazione unitaria ($r = 1.0000$) tra `SP31`–`CV32` e `SP41`–`CV42`. Per questo motivo, anche in `nf13` dove `SP32` e `SP42` sono fissi, `SP31` e `SP41` continuano a variare per rigettare i disturbi di carico.
- Confronto sugli errori di inseguimento $e = SP - T$:
  - **Sezione 3 (`3.1`, `3.2`)**: errori più ampi (`RMSE` tra 2.26 e 3.29 °C su anello 3.1; tra 1.54 e 1.80 °C su anello 3.2), dovuti ai forti disturbi in ingresso (`TS2`) e al frequente raggiungimento della saturazione (0% e 100%) da parte di `CV31` e `CV32`.
  - **Sezione 4 (`4.1`, `4.2`)**: inseguimento molto più stretto (`RMSE` tra 0.40 e 0.62 °C su anello 4.1; tra 0.37 e 0.43 °C su anello 4.2, con media praticamente nulla). In `nf13` `TS42` resta molto stabile intorno ai 540 °C (`std = 0.41 °C`), mentre nei transitori di setpoint di `nf11`/`nf12` compaiono picchi di errore temporanei fino a ~4–5 °C.

### Relazioni fisiche di base (`03a`, `03b`, `03c`)
- **Coerenza controllo/valvola (`03a_controllo_vs_valvola.png`)**: in condizioni normali la posizione valvola segue da vicino il comando `CV`:
  - `CV31` vs `GV3`: $r > 0.9999$, $\text{MAE} \approx 0.33\%$ su tutti e tre i dataset.
  - `CV41` vs `GV4`: $r > 0.9994$, $\text{MAE} \approx 0.26\text{--}0.29\%$.
  - Scostamenti istantanei maggiori (`max|GV - CV|` fino a 15–22% in `nf11`/`nf12` contro ~0.5% in `nf13`) compaiono solo in corrispondenza di transitori rapidi. Questa relazione è una base diretta per il rilevamento di guasti agli attuatori e cyberattacchi sugli anelli interni.
- **Portate di vapore (`03b_portate_vapore.png`)**: la portata cresce lungo la linea per effetto dell'iniezione di acqua negli attemperatori, con incrementi medi coerenti su tutti i dataset:
  - `FS3 - FS2`: circa `+1.88 kg/s` (attemperatore 3);
  - `FS4 - FS3`: circa `+1.22 kg/s` (attemperatore 4).
- **Profilo termico (`03c_profilo_termico.png`)**: il profilo medio rispetta la sequenza fisica attesa: raffreddamento nell'attemperatore 3 (`TS2` ~420 °C → `TS31` ~410 °C), riscaldamento nel surriscaldatore 3 (`TS32` ~492 °C), raffreddamento nell'attemperatore 4 (`TS41` ~479 °C) e surriscaldamento finale (`TS42` ~540 °C), con progressiva attenuazione delle oscillazioni dalla sezione 3 alla sezione 4.

### Matrice di correlazione (`04_correlazioni_nf11_nf13.png`)
- In `nf11` emergono blocchi di correlazione molto forte: legami in cascata (`SP31`–`CV32`, `SP41`–`CV42`), coppie comando-valvola (`CV31`–`GV3`, `CV41`–`GV4`), catena delle portate e carico (`B`–`FS2`–`FS3`–`FS4`, $r = 0.93\text{--}0.99$) e blocco delle variabili della sezione 4.
- In `nf13`, essendo `SP32` e `SP42` costanti (varianza nulla), le rispettive righe/colonne risultano `NaN`, ma restano ben visibili le dipendenze fisiche di processo e di controllo in cascata.

## 4. Riepilogo struttura `DXC_SLIDe` per Revisioni 2 e 3

Per l'integrazione finale dei moduli di diagnosi guasti e rilevamento cyberattacchi (dettagli completi in `docs/repo_notes.md`):
- La classe diagnostica dovrà ereditare da `DiagnosisSystemClass` (`reference_repo/DiagnosisSystemClass.py`) e implementare `diagnose_sample(self, sample)`.
- Il caricamento di modelli e parametri precalcolati va eseguito in `__init__` (escluso dal timer) da `data/resources/`.
- `diagnose_sample` riceve un DataFrame di una sola riga con i 19 segnali (`TS21` incluso) e deve restituire `(fault_detection, fault_isolation, cyber_detection, cyber_isolation)` con array 1D di lunghezza 16 e 4, entro il limite di **0.1 s per campione** (valutazione in container Docker `python:3.11` senza rete).
- In `run_diagnoser.py` andranno modificate esclusivamente le due righe di import e istanziazione della classe.
