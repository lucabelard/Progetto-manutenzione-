from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from data_loader import PROJECT_ROOT, SIGNAL_COLUMNS, load_all_datasets

FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"

# Stile grafico pulito per presentazione
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 180,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 9,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})


def plot_main_inputs(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Panoramica temporale di combustibile B e portata vapore ingresso FS2."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 6.5), sharey="row")
    names = ["nf11", "nf12", "nf13"]
    titles = {
        "nf11": "nf11 (96 h, SP variabili)",
        "nf12": "nf12 (96 h, SP variabili)",
        "nf13": "nf13 (24 h, SP costanti)",
    }

    for col_idx, name in enumerate(names):
        df = datasets[name]
        step = 10 if len(df) > 100_000 else 2
        t_h = df["t"].iloc[::step] / 3600.0

        ax_b = axes[0, col_idx]
        ax_b.plot(t_h, df["B"].iloc[::step], linewidth=0.8, color="#1f77b4")
        ax_b.axhline(85.0, color="gray", linestyle="--", linewidth=0.8, label="Nominale (85%)")
        ax_b.set_title(titles[name])
        if col_idx == 0:
            ax_b.set_ylabel("Combustibile B [%]")
            ax_b.legend(loc="upper right")

        ax_f = axes[1, col_idx]
        ax_f.plot(t_h, df["FS2"].iloc[::step], linewidth=0.8, color="#d62728")
        ax_f.axhline(117.0, color="gray", linestyle="--", linewidth=0.8, label="Nominale (~117 kg/s)")
        ax_f.set_xlabel("Tempo [h]")
        if col_idx == 0:
            ax_f.set_ylabel("Portata vapore FS2 [kg/s]")
            ax_f.legend(loc="upper right")

    fig.suptitle("Ingressi principali di processo: combustibile (B) e portata vapore in ingresso (FS2)", y=0.98)
    fig.tight_layout()
    fig.savefig(out_dir / "01_ingressi_principali.png", bbox_inches="tight")
    plt.close(fig)


def plot_control_loops(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Genera 4 figure distinte (anelli 3.1, 3.2, 4.1, 4.2): confronto nf11 vs nf13."""
    loops = [
        ("3.1", "TS31", "SP31", "CV31", "02a_anello_31.png"),
        ("3.2", "TS32", "SP32", "CV32", "02b_anello_32.png"),
        ("4.1", "TS41", "SP41", "CV41", "02c_anello_41.png"),
        ("4.2", "TS42", "SP42", "CV42", "02d_anello_42.png"),
    ]

    df_var = datasets["nf11"]
    df_const = datasets["nf13"]

    for loop_id, ts_col, sp_col, cv_col, filename in loops:
        fig, axes = plt.subplots(3, 2, figsize=(14, 8.5), sharex="col")

        pairs = [
            (0, "nf11 (96 h, SP variabili)", df_var, 10),
            (1, "nf13 (24 h, SP costanti)", df_const, 2),
        ]

        for col_idx, label, df, step in pairs:
            t_h = df["t"].iloc[::step] / 3600.0
            ts = df[ts_col].iloc[::step]
            sp = df[sp_col].iloc[::step]
            cv = df[cv_col].iloc[::step]
            err_full = df[sp_col] - df[ts_col]
            err = err_full.iloc[::step]
            rmse = float(np.sqrt(np.mean(err_full ** 2)))

            # Riga 1: Temperatura vs Setpoint
            ax0 = axes[0, col_idx]
            ax0.plot(t_h, ts, linewidth=0.8, label=ts_col, color="#1f77b4")
            ax0.plot(t_h, sp, linewidth=1.0, linestyle="--", label=sp_col, color="#ff7f0e")
            ax0.set_title(f"Anello {loop_id} - {label}")
            ax0.legend(loc="upper right")
            if col_idx == 0:
                ax0.set_ylabel("Temperatura [°C]")

            # Riga 2: Errore di inseguimento e = SP - T
            ax1 = axes[1, col_idx]
            ax1.plot(t_h, err, linewidth=0.7, color="#2ca02c", label=f"e = {sp_col} - {ts_col} (RMSE={rmse:.2f} °C)")
            ax1.axhline(0.0, color="black", linewidth=0.7, linestyle=":")
            ax1.legend(loc="upper right")
            if col_idx == 0:
                ax1.set_ylabel("Errore e [°C]")

            # Riga 3: Segnale di controllo CV
            ax2 = axes[2, col_idx]
            ax2.plot(t_h, cv, linewidth=0.8, color="#9467bd", label=cv_col)
            ax2.set_ylim(-3, 103)
            ax2.set_xlabel("Tempo [h]")
            ax2.legend(loc="upper right")
            if col_idx == 0:
                ax2.set_ylabel("Controllo CV [%]")

        fig.suptitle(f"Analisi anello di controllo {loop_id}: inseguimento setpoint, errore e azione di controllo", y=0.99)
        fig.tight_layout()
        fig.savefig(out_dir / filename, bbox_inches="tight")
        plt.close(fig)


def plot_cv_vs_valve(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Confronto tra segnale di controllo (CV) e posizione valvola (GV) su nf11 e nf13."""
    df_11 = datasets["nf11"]
    df_13 = datasets["nf13"]

    fig, axes = plt.subplots(2, 2, figsize=(13, 8))

    # Scatter CV31 vs GV3 e CV41 vs GV4 su nf11 (campionamento per leggibilita)
    s11 = df_11.iloc[::20]
    for idx, (cv_col, gv_col, sec) in enumerate([("CV31", "GV3", "Sezione 3"), ("CV41", "GV4", "Sezione 4")]):
        corr = df_11[cv_col].corr(df_11[gv_col])
        mae = float(np.mean(np.abs(df_11[gv_col] - df_11[cv_col])))

        ax = axes[0, idx]
        ax.scatter(s11[cv_col], s11[gv_col], s=3, alpha=0.25, color="#1f77b4", edgecolors="none")
        lims = [0, 100]
        ax.plot(lims, lims, "r--", linewidth=1.0, label="y = x")
        ax.set_xlim(lims)
        ax.set_ylim(lims)
        ax.set_xlabel(f"{cv_col} [%]")
        ax.set_ylabel(f"{gv_col} [%]")
        ax.set_title(f"{sec}: {cv_col} vs {gv_col} su nf11 (r={corr:.4f}, MAE={mae:.2f}%)")
        ax.legend(loc="upper left")

        # Zoom temporale di 2 ore su nf13 per osservare l'inseguimento dell'attuatore
        ax_z = axes[1, idx]
        zoom = df_13.iloc[:7200]
        t_min = zoom["t"] / 60.0
        ax_z.plot(t_min, zoom[cv_col], linewidth=1.0, label=cv_col, color="#9467bd")
        ax_z.plot(t_min, zoom[gv_col], linewidth=0.9, linestyle="--", label=gv_col, color="#d62728")
        ax_z.set_xlabel("Tempo [min] (prime 2 h di nf13)")
        ax_z.set_ylabel("Apertura / Controllo [%]")
        ax_z.set_title(f"{sec}: dettaglio temporale {cv_col} e {gv_col}")
        ax_z.legend(loc="upper right")

    fig.suptitle("Relazione tra segnale di controllo (CV) e posizione valvola (GV)", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "03a_controllo_vs_valvola.png", bbox_inches="tight")
    plt.close(fig)


def plot_steam_flows(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Confronto portate vapore FS2, FS3, FS4 lungo la linea e incrementi da attemperatori."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 7.5))

    for col_idx, (name, step) in enumerate([("nf11", 10), ("nf13", 2)]):
        df = datasets[name]
        t_h = df["t"].iloc[::step] / 3600.0

        ax_top = axes[0, col_idx]
        ax_top.plot(t_h, df["FS2"].iloc[::step], linewidth=0.8, label="FS2 (ingresso sez. 3)")
        ax_top.plot(t_h, df["FS3"].iloc[::step], linewidth=0.8, label="FS3 (dopo attemp. 3)")
        ax_top.plot(t_h, df["FS4"].iloc[::step], linewidth=0.8, label="FS4 (dopo attemp. 4)")
        ax_top.set_title(f"Portate vapore lungo la linea - {name}")
        ax_top.legend(loc="upper right")
        if col_idx == 0:
            ax_top.set_ylabel("Portata vapore [kg/s]")

        d32 = df["FS3"] - df["FS2"]
        d43 = df["FS4"] - df["FS3"]
        ax_bot = axes[1, col_idx]
        ax_bot.plot(
            t_h, d32.iloc[::step], linewidth=0.7, alpha=0.85,
            label=f"FS3 - FS2 (media={d32.mean():.2f} kg/s)",
        )
        ax_bot.plot(
            t_h, d43.iloc[::step], linewidth=0.7, alpha=0.85,
            label=f"FS4 - FS3 (media={d43.mean():.2f} kg/s)",
        )
        ax_bot.axhline(0.0, color="black", linewidth=0.7, linestyle=":")
        ax_bot.set_xlabel("Tempo [h]")
        ax_bot.legend(loc="upper right")
        if col_idx == 0:
            ax_bot.set_ylabel("Incremento portata [kg/s]")

    fig.suptitle("Portate di vapore (FS2 -> FS3 -> FS4) e contributo dell'iniezione negli attemperatori", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "03b_portate_vapore.png", bbox_inches="tight")
    plt.close(fig)


def plot_thermal_profile(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Profilo termico lungo la linea vapore: TS2 -> TS31 -> TS32 -> TS41 -> TS42."""
    temp_cols = ["TS2", "TS31", "TS32", "TS41", "TS42"]
    labels = ["$T_2^S$\n(TS2)", "$T_{3.1}^S$\n(TS31)", "$T_{3.2}^S$\n(TS32)", "$T_{4.1}^S$\n(TS41)", "$T_{4.2}^S$\n(TS42)"]
    x = np.arange(len(temp_cols))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

    # Pannello sinistro: profilo medio +- deviazione standard sui tre dataset
    ax0 = axes[0]
    offsets = {"nf11": -0.15, "nf12": 0.0, "nf13": 0.15}
    colors = {"nf11": "#1f77b4", "nf12": "#ff7f0e", "nf13": "#2ca02c"}
    for name in ["nf11", "nf12", "nf13"]:
        df = datasets[name]
        means = [df[c].mean() for c in temp_cols]
        stds = [df[c].std() for c in temp_cols]
        ax0.errorbar(
            x + offsets[name], means, yerr=stds, fmt="-o", capsize=4,
            linewidth=1.3, markersize=5, label=f"{name} (media ± std)", color=colors[name],
        )
    ax0.set_xticks(x)
    ax0.set_xticklabels(labels)
    ax0.set_ylabel("Temperatura [°C]")
    ax0.set_title("Profilo termico medio lungo la linea vapore")
    ax0.legend(loc="upper left")

    # Pannello destro: andamento temporale congiunto delle 5 temperature su nf13
    ax1 = axes[1]
    df13 = datasets["nf13"]
    t_h = df13["t"].iloc[::5] / 3600.0
    for c in temp_cols:
        ax1.plot(t_h, df13[c].iloc[::5], linewidth=0.9, label=c)
    ax1.set_xlabel("Tempo [h]")
    ax1.set_ylabel("Temperatura [°C]")
    ax1.set_title("Andamento delle temperature lungo la linea (nf13, 24 h)")
    ax1.legend(loc="center right", ncol=2)

    fig.suptitle("Profilo termico lungo la linea vapore (surriscaldatori e attemperatori)", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "03c_profilo_termico.png", bbox_inches="tight")
    plt.close(fig)


def plot_correlation_matrices(datasets: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """Heatmap delle correlazioni di Pearson tra le 19 variabili su nf11 e nf13."""
    fig, axes = plt.subplots(1, 2, figsize=(18, 7.5))

    for idx, (name, title) in enumerate([
        ("nf11", "Matrice di correlazione - nf11 (SP variabili)"),
        ("nf13", "Matrice di correlazione - nf13 (SP costanti: SP32, SP42 costanti -> NaN)"),
    ]):
        corr = datasets[name][SIGNAL_COLUMNS].corr()
        mask_nan = corr.isna()
        sns.heatmap(
            corr,
            ax=axes[idx],
            cmap="coolwarm",
            vmin=-1.0,
            vmax=1.0,
            center=0.0,
            square=True,
            linewidths=0.3,
            cbar_kws={"shrink": 0.8},
            mask=mask_nan,
        )
        axes[idx].set_facecolor("#e8e8e8")
        axes[idx].set_title(title, fontsize=10.5)
        axes[idx].tick_params(axis="x", rotation=45)
        axes[idx].tick_params(axis="y", rotation=0)

    fig.suptitle("Correlazioni tra le 19 variabili di processo in condizioni normali", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "04_correlazioni_nf11_nf13.png", bbox_inches="tight")
    plt.close(fig)


def print_eda_summary_metrics(datasets: dict[str, pd.DataFrame]) -> None:
    """Stampa a terminale le metriche quantitative chiave emerse dall'EDA."""
    print("\n--- Errori di inseguimento PID (e = SP - T) ---")
    loops = [("3.1", "TS31", "SP31"), ("3.2", "TS32", "SP32"), ("4.1", "TS41", "SP41"), ("4.2", "TS42", "SP42")]
    for name in ["nf11", "nf12", "nf13"]:
        df = datasets[name]
        print(f"\nDataset {name}:")
        for lid, ts, sp in loops:
            e = df[sp] - df[ts]
            rmse = float(np.sqrt(np.mean(e ** 2)))
            print(
                f"  Anello {lid}: media={e.mean():+.3f} C, std={e.std():.3f} C, "
                f"RMSE={rmse:.3f} C, max|e|={e.abs().max():.3f} C"
            )

    print("\n--- Coerenza CV vs posizione valvola GV ---")
    for name in ["nf11", "nf12", "nf13"]:
        df = datasets[name]
        for cv, gv in [("CV31", "GV3"), ("CV41", "GV4")]:
            r = df[cv].corr(df[gv])
            diff = df[gv] - df[cv]
            mae = float(diff.abs().mean())
            max_abs = float(diff.abs().max())
            print(f"  {name} {cv} vs {gv}: r={r:.5f}, MAE={mae:.3f}%, max|GV-CV|={max_abs:.3f}%")

    print("\n--- Incrementi di portata lungo la linea vapore ---")
    for name in ["nf11", "nf12", "nf13"]:
        df = datasets[name]
        d32 = df["FS3"] - df["FS2"]
        d43 = df["FS4"] - df["FS3"]
        print(
            f"  {name}: FS3-FS2 = {d32.mean():.3f} +- {d32.std():.3f} kg/s | "
            f"FS4-FS3 = {d43.mean():.3f} +- {d43.std():.3f} kg/s"
        )

    print("\n--- Coppie con correlazione |r| >= 0.85 (nf11) ---")
    corr11 = datasets["nf11"][SIGNAL_COLUMNS].corr()
    pairs = []
    cols = list(corr11.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = corr11.iloc[i, j]
            if pd.notna(val) and abs(val) >= 0.85:
                pairs.append((abs(val), cols[i], cols[j], float(val)))
    for _, c1, c2, val in sorted(pairs, reverse=True):
        print(f"  {c1:<5} - {c2:<5}: r = {val:+.4f}")


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    datasets = load_all_datasets()

    plot_main_inputs(datasets, FIGURES_DIR)
    plot_control_loops(datasets, FIGURES_DIR)
    plot_cv_vs_valve(datasets, FIGURES_DIR)
    plot_steam_flows(datasets, FIGURES_DIR)
    plot_thermal_profile(datasets, FIGURES_DIR)
    plot_correlation_matrices(datasets, FIGURES_DIR)

    print(f"Grafici salvati in: {FIGURES_DIR}")
    print_eda_summary_metrics(datasets)


if __name__ == "__main__":
    main()
