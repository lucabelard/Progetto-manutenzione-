# Note sul repository ufficiale DXC_SLIDe

Appunti ricavati dall'analisi del repository ufficiale `https://github.com/msyfert/DXC_SLIDe` (clonato in `reference_repo/`).

## Struttura del codice template

I file principali nel repository sono:
- `DiagnosisSystemClass.py`: classe base da ereditare per implementare il proprio sistema diagnostico. Definisce la lista dei 19 segnali di ingresso (`signal_names`), `n_faults = 16` e `n_loops = 4`.
- `ExampleDiagnosisSystem.py`: esempio minimale con uscite casuali che mostra la firma corretta di `diagnose_sample`.
- `ExampleDiagnosisSystemNN.py`: esempio con rete neurale (TensorFlow/Keras + scikit-learn + joblib) usata come generatore di residui. Mostra anche il salvataggio e caricamento di modelli/scaler in `data/resources/`.
- `run_diagnoser.py`: script di valutazione che legge il CSV di ingresso, chiama `diagnose_sample` riga per riga, misura il tempo di calcolo e salva il file di output in `results/output_<nome_file>.csv`. Per integrare la propria soluzione vanno modificate solo le due righe di import e istanziazione della classe.
- `Dockerfile` e `requirements.txt`: ambiente di esecuzione previsto per la valutazione (immagine base `python:3.11`, container eseguito con `--network none`). Le librerie base nel repo sono solo `pandas` e `numpy`.

## Interfaccia input/output dell'algoritmo

Il sistema viene istanziato una sola volta (`__init__`) prima dell'inizio del ciclo: il caricamento di modelli o parametri precalcolati in `__init__` non rientra nel tempo di calcolo per campione.

La valutazione avviene campione per campione tramite il metodo `diagnose_sample(self, sample)`:
- **Input**: `sample` e' un `pandas.DataFrame` di una sola riga (ottenuto da `test_data.iloc[time_idx, :].to_frame().transpose()`). Contiene la colonna tempo `t` e i 19 segnali; i segnali di processo si estraggono con `sample[self.signal_names]`.
- **Output**: una tupla di 4 elementi `(fault_detection, fault_isolation, cyber_detection, cyber_isolation)`:
  - `fault_detection`: intero `0` o `1` (rilevamento guasto di processo).
  - `fault_isolation`: array NumPy 1D di lunghezza `16` (`n_faults`) con le probabilita' di ciascun guasto. Quando `fault_detection == 1` gli elementi devono sommare a 1; quando `fault_detection == 0` l'array e' di soli zeri (`np.zeros(self.n_faults)`).
  - `cyber_detection`: intero `0` o `1` (rilevamento cyberattacco).
  - `cyber_isolation`: array NumPy 1D di lunghezza `4` (`n_loops`, corrispondenti agli anelli 3.1, 3.2, 4.1, 4.2) con valori compresi tra `0` e `1`. Quando `cyber_detection == 0` e' un array di zeri (`np.zeros(self.n_loops)`).

## Vincoli di formato e colonne

- **Separatore CSV**: punto e virgola (`;`), sia per i file di input che per quelli di output.
- **Colonne di input** (20 totali): `t` seguita dai 19 segnali nell'ordine:
  `B`, `FS2`, `TS21`, `GV3`, `FS3`, `TS31`, `SP31`, `CV31`, `TS32`, `SP32`, `CV32`, `GV4`, `FS4`, `TS41`, `SP41`, `CV41`, `TS42`, `SP42`, `CV42`.
  Attenzione: nei dataset di training scaricati dal sito (`nf11.csv`, `nf12.csv`, `nf13.csv`) la colonna della temperatura in ingresso alla sezione 3 si chiama `TS2` anziche' `TS21`. Prima di passare i dati al template `DiagnosisSystemClass.py` occorre quindi rinominare `TS2` -> `TS21` (opzione `align_template_names=True` in `src/data_loader.py`).
- **Colonne di output** (24 totali, scritte da `run_diagnoser.py`):
  `sample_time`, `computation_time`, `fault_detection`, `fault_isolation_0` ... `fault_isolation_15`, `cyber_detection`, `cyber_isolation_0` ... `cyber_isolation_3`.
- **Timeout**: `run_diagnoser.py` impone un limite di `0.1` secondi per singolo campione (controllato dopo i primi 5 campioni, `time_idx > 5`). Se viene superato, l'esecuzione si interrompe.
- **Nota sull'array 1D**: nel codice di esempio dentro `README.md` compare `np.zeros((1, self.n_faults))`, ma `run_diagnoser.py` serializza il vettore con `';'.join(map(str, fault_isolation))`, quindi va restituito un array 1D (`np.zeros(self.n_faults)`), come fatto in `ExampleDiagnosisSystem.py`.
