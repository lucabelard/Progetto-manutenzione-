# Progetto D - SAFEPROCESS 2027 (SLIDe Benchmark)

Progetto di gruppo sul benchmark SLIDe (Steam Line Intrusion Detection Benchmark).
L'obiettivo del progetto e' lo sviluppo dei due moduli richiesti dal benchmark:
- rilevamento e isolamento guasti di processo (16 guasti fisici);
- rilevamento e isolamento cyberattacchi sui 4 anelli di controllo (3.1, 3.2, 4.1, 4.2).

## Struttura della cartella

```
progetto_D_SLIDe/
├── data/
│   └── raw/             # Dataset CSV originali di funzionamento normale (nf11, nf12, nf13)
├── docs/                # Appunti sul repository ufficiale e sull'interfaccia richiesta
├── notebooks/           # Notebook di analisi esplorativa
├── outputs/
│   └── figures/         # Grafici salvati
├── reference_repo/      # Clone locale del repository ufficiale DXC_SLIDe
├── src/                 # Script Python per caricamento dati e analisi
└── requirements.txt     # Dipendenze Python
```

## Setup locale

1. Creare e attivare l'ambiente virtuale:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. Installare le dipendenze:
```powershell
pip install -r requirements.txt
```

3. Clonare il repository di riferimento del benchmark in `reference_repo/`:
```powershell
git clone https://github.com/msyfert/DXC_SLIDe reference_repo
```

4. Scaricare i dataset di training (`nf11.csv`, `nf12.csv`, `nf13.csv`) in `data/raw/`.

I dettagli sull'interfaccia e sui vincoli del codice template sono riportati in [docs/repo_notes.md](docs/repo_notes.md).
