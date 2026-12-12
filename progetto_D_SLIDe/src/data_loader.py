from pathlib import Path
import csv
import numpy as np
import pandas as pd

# Percorsi di default relativi alla cartella del progetto
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASET_FILES = {
    "nf11": "nf11.csv",
    "nf12": "nf12.csv",
    "nf13": "nf13.csv",
}

# Mappatura tra nomi colonna nei CSV di training e variabili documentate del benchmark SLIDe
# (sezione, simbolo, descrizione, unita, punto di lavoro nominale approssimativo)
# Nota: nei CSV ufficiali di training (nf11/nf12/nf13) la colonna di T_2^S si chiama 'TS2',
# mentre nel template DXC_SLIDe (DiagnosisSystemClass.py / example_data.csv) si chiama 'TS21'.
VARIABLE_META = {
    "t":    ("Generali",  "t",      "Tempo di campionamento",                "s",   None),
    "B":    ("Generali",  "B",      "Flusso combustibile (carico caldaia)",  "%",   85.0),
    "FS2":  ("Generali",  "F_2^S",  "Portata vapore ingresso sezione 3",     "kg/s", 117.0),
    "TS2":  ("Sezione 3", "T_2^S",  "Temperatura vapore ingresso sez. 3",    "C",   420.0),
    "GV3":  ("Sezione 3", "G_V3",   "Posizione valvola attemperatore 3",     "%",   55.4),
    "FS3":  ("Anello 3.1","F_3^S",  "Portata vapore sezione 3",              "kg/s", 118.8),
    "TS31": ("Anello 3.1","T_3.1^S","Temperatura vapore dopo attemp. 3",     "C",   410.0),
    "SP31": ("Anello 3.1","SP_3.1", "Setpoint temperatura anello 3.1",       "C",   410.0),
    "CV31": ("Anello 3.1","CV_3.1", "Segnale di controllo anello 3.1",       "%",   55.4),
    "TS32": ("Anello 3.2","T_3.2^S","Temperatura vapore uscita sez. 3",      "C",   492.0),
    "SP32": ("Anello 3.2","SP_3.2", "Setpoint temperatura anello 3.2",       "C",   492.0),
    "CV32": ("Anello 3.2","CV_3.2", "Segnale di controllo anello 3.2",       "%",   41.0),
    "GV4":  ("Sezione 4", "G_V4",   "Posizione valvola attemperatore 4",     "%",   60.1),
    "FS4":  ("Anello 4.1","F_4^S",  "Portata vapore sezione 4",              "kg/s", 120.2),
    "TS41": ("Anello 4.1","T_4.1^S","Temperatura vapore dopo attemp. 4",     "C",   479.0),
    "SP41": ("Anello 4.1","SP_4.1", "Setpoint temperatura anello 4.1",       "C",   479.0),
    "CV41": ("Anello 4.1","CV_4.1", "Segnale di controllo anello 4.1",       "%",   60.1),
    "TS42": ("Anello 4.2","T_4.2^S","Temperatura vapore uscita sez. 4",      "C",   540.0),
    "SP42": ("Anello 4.2","SP_4.2", "Setpoint temperatura anello 4.2",       "C",   540.0),
    "CV42": ("Anello 4.2","CV_4.2", "Segnale di controllo anello 4.2",       "%",   52.7),
}

# Alias noto tra dataset di training e codice template DXC_SLIDe
TEMPLATE_COLUMN_ALIASES = {"TS2": "TS21"}

EXPECTED_COLUMNS = list(VARIABLE_META.keys())
SIGNAL_COLUMNS = [c for c in EXPECTED_COLUMNS if c != "t"]


def detect_separator(file_path: Path) -> str:
    """Rileva il separatore leggendo la prima riga del CSV."""
    with open(file_path, "r", encoding="utf-8-sig") as f:
        header = f.readline()
    try:
        dialect = csv.Sniffer().sniff(header, delimiters=";, \t")
        return dialect.delimiter
    except csv.Error:
        return ";" if ";" in header else ","


def load_dataset(name_or_path, data_dir: Path = RAW_DATA_DIR, align_template_names: bool = False) -> pd.DataFrame:
    """
    Carica un dataset CSV (per chiave 'nf11'/'nf12'/'nf13' o percorso file).
    Pulisce eventuali spazi superflui nei nomi delle colonne.
    Se align_template_names=True rinomina 'TS2' in 'TS21' per compatibilita' con DXC_SLIDe.
    """
    if isinstance(name_or_path, str) and name_or_path in DATASET_FILES:
        file_path = Path(data_dir) / DATASET_FILES[name_or_path]
    else:
        file_path = Path(name_or_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File non trovato: {file_path}")

    sep = detect_separator(file_path)
    df = pd.read_csv(file_path, sep=sep)
    df.columns = [col.strip() for col in df.columns]
    if align_template_names:
        df = df.rename(columns=TEMPLATE_COLUMN_ALIASES)
    return df


def load_all_datasets(data_dir: Path = RAW_DATA_DIR, align_template_names: bool = False) -> dict[str, pd.DataFrame]:
    """Carica tutti e tre i dataset di training in un dizionario."""
    return {
        name: load_dataset(name, data_dir=data_dir, align_template_names=align_template_names)
        for name in DATASET_FILES
    }


def analyze_time_axis(df: pd.DataFrame, time_col: str = "t") -> dict:
    """Verifica passo di campionamento, regolarita e durata dell'asse temporale."""
    t = df[time_col].to_numpy()
    diffs = np.diff(t)
    unique_diffs, counts = np.unique(diffs, return_counts=True)

    dt_median = float(np.median(diffs))
    is_regular = len(unique_diffs) == 1 and dt_median > 0
    duration_sec = float(t[-1] - t[0])
    duration_hours = duration_sec / 3600.0

    return {
        "t_start": float(t[0]),
        "t_end": float(t[-1]),
        "dt_median": dt_median,
        "dt_min": float(diffs.min()),
        "dt_max": float(diffs.max()),
        "is_regular": is_regular,
        "unique_dt_count": int(len(unique_diffs)),
        "duration_hours": duration_hours,
    }


def compute_descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Calcola min, max, media, deviazione standard, mediana e confronto con nominale."""
    rows = []
    for col in df.columns:
        s = df[col]
        meta = VARIABLE_META.get(col)
        nominal = meta[4] if meta else None
        unit = meta[3] if meta else ""
        mean_val = float(s.mean())
        rows.append({
            "colonna": col,
            "unita": unit,
            "min": float(s.min()),
            "max": float(s.max()),
            "mean": mean_val,
            "std": float(s.std()),
            "median": float(s.median()),
            "nominale": nominal,
            "diff_mean_nom": (mean_val - nominal) if nominal is not None else np.nan,
        })
    return pd.DataFrame(rows).set_index("colonna")


def print_structural_report(name: str, df: pd.DataFrame) -> None:
    """Stampa il report strutturale completo per un singolo dataset."""
    sep_line = "=" * 78
    print(sep_line)
    print(f"REPORT STRUTTURALE: {name}")
    print(sep_line)

    # 1. Dimensioni
    print(f"Dimensioni: {df.shape[0]} righe x {df.shape[1]} colonne")

    # 2. Verifica colonne e mappatura
    cols = list(df.columns)
    missing = [c for c in EXPECTED_COLUMNS if c not in cols]
    extra = [c for c in cols if c not in EXPECTED_COLUMNS]
    exact_order = cols == EXPECTED_COLUMNS

    print(f"Colonne attese (20) tutte presenti: {len(missing) == 0 and len(extra) == 0}")
    print(f"Ordine identico allo standard:      {exact_order}")
    if "TS2" in cols:
        print("Nota nomi colonne:                  'TS2' nei CSV di training corrisponde a 'TS21' in DXC_SLIDe")
    if missing:
        print(f"  Colonne mancanti: {missing}")
    if extra:
        print(f"  Colonne extra:    {extra}")

    print("\nMappatura colonne CSV -> variabili documentate:")
    print(f"  {'CSV':<6} {'Sezione':<11} {'Simbolo':<8} {'Tipo':<8} Descrizione")
    print(f"  {'-'*6} {'-'*11} {'-'*8} {'-'*8} {'-'*38}")
    for col in cols:
        sec, sym, desc, unit, _ = VARIABLE_META.get(col, ("-", "-", "Non documentata", "", None))
        dtype_str = str(df[col].dtype)
        unit_str = f" [{unit}]" if unit else ""
        print(f"  {col:<6} {sec:<11} {sym:<8} {dtype_str:<8} {desc}{unit_str}")

    # 3. Qualita dati
    n_nan = int(df.isna().sum().sum())
    numeric_df = df.select_dtypes(include=[np.number])
    n_inf = int(np.isinf(numeric_df.to_numpy()).sum())
    n_dup = int(df.duplicated().sum())
    n_dup_t = int(df["t"].duplicated().sum()) if "t" in df.columns else 0

    print("\nControllo integrita:")
    print(f"  Valori NaN / nulli:     {n_nan}")
    print(f"  Valori infiniti (+/-):  {n_inf}")
    print(f"  Righe duplicate:        {n_dup}")
    print(f"  Timestamp t duplicati:  {n_dup_t}")

    # 4. Asse temporale
    if "t" in df.columns:
        t_info = analyze_time_axis(df, "t")
        print("\nAnalisi asse temporale (t):")
        print(f"  Intervallo:             [{t_info['t_start']:.1f}, {t_info['t_end']:.1f}] s")
        print(f"  Durata effettiva:       {t_info['duration_hours']:.2f} ore")
        print(f"  Passo dt (mediana):     {t_info['dt_median']:.4f} s (min={t_info['dt_min']:.4f}, max={t_info['dt_max']:.4f})")
        print(f"  Campionamento regolare: {t_info['is_regular']} (valori distinti di dt: {t_info['unique_dt_count']})")

    # 5. Statistiche descrittive
    stats = compute_descriptive_stats(df)
    print("\nStatistiche descrittive e confronto con i punti di lavoro nominali:")
    with pd.option_context("display.max_columns", None, "display.width", 120, "display.float_format", "{:.3f}".format):
        print(stats)
    print()


def main() -> None:
    datasets = load_all_datasets()
    for name, df in datasets.items():
        print_structural_report(name, df)


if __name__ == "__main__":
    main()
