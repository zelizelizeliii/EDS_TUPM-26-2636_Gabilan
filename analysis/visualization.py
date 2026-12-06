"""Static graphs and playable animations. Uses the object-oriented matplotlib API (no pyplot state),
so the same functions are safe to call from Flask request threads."""
import io
import shutil

import numpy as np
from matplotlib import animation
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from scipy import signal
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from .config import FEATURES, FEATURE_LABELS
from .features import window_features

COLORS = {"normal": "#2E7D5B", "abnormal": "#C0392B"}


def new_fig(w, h, dpi=110):
    fig = Figure(figsize=(w, h), dpi=dpi)
    FigureCanvasAgg(fig)
    return fig


def save_fig(fig, path):
    fig.savefig(path, bbox_inches="tight")
    return path


def fig_to_png_bytes(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    return buf.getvalue()


def _machines(df):
    return sorted(df["machine_type"].unique())


# --- static graphs ---------------------------------------------------------------
def plot_distribution(df, feature, machine_type="all"):
    """Histogram of one feature, normal vs abnormal (one panel per machine type, or just the chosen one)."""
    machines = _machines(df) if machine_type == "all" else [machine_type]
    cols = min(len(machines), 2)
    rows = int(np.ceil(len(machines) / cols))
    fig = new_fig(5.2 * cols, 3.4 * rows)
    for i, m in enumerate(machines):
        ax = fig.add_subplot(rows, cols, i + 1)
        g = df[df.machine_type == m]
        bins = np.histogram_bin_edges(g[feature].dropna(), bins=24)
        for cond in ("normal", "abnormal"):
            ax.hist(g.loc[g.condition == cond, feature], bins=bins, alpha=0.6, density=True,
                    color=COLORS[cond], label=cond)
        ax.set_title(m.capitalize(), fontsize=10)
        ax.set_xlabel(FEATURE_LABELS.get(feature, feature), fontsize=8)
        ax.set_ylabel("density", fontsize=8)
        ax.tick_params(labelsize=7)
        if i == 0:
            ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def plot_feature_distributions(df, sep, n_features=3):
    top = sep.groupby("feature")["auroc_sep"].mean().sort_values(ascending=False).head(n_features).index.tolist()
    machines = _machines(df)
    fig = new_fig(3.3 * len(machines), 2.6 * n_features)
    for r, f in enumerate(top):
        for c, m in enumerate(machines):
            ax = fig.add_subplot(n_features, len(machines), r * len(machines) + c + 1)
            g = df[df.machine_type == m]
            bins = np.histogram_bin_edges(g[f], bins=20)
            for cond in ("normal", "abnormal"):
                ax.hist(g.loc[g.condition == cond, f], bins=bins, alpha=0.6, density=True, color=COLORS[cond],
                        label=cond)
            ax.tick_params(labelsize=6)
            if r == 0:
                ax.set_title(m.capitalize(), fontsize=10)
            if c == 0:
                ax.set_ylabel(FEATURE_LABELS.get(f, f), fontsize=7)
            if r == 0 and c == 0:
                ax.legend(fontsize=7)
    fig.suptitle("Feature distributions: normal vs abnormal (top separating features)", fontsize=11)
    fig.tight_layout()
    return fig


def plot_condition_comparison(df, sep, n_features=4):
    top = sep.groupby("feature")["auroc_sep"].mean().sort_values(ascending=False).head(n_features).index.tolist()
    machines = _machines(df)
    fig = new_fig(3.4 * n_features, 3.6)
    for k, f in enumerate(top):
        ax = fig.add_subplot(1, n_features, k + 1)
        for j, cond in enumerate(("normal", "abnormal")):
            data = [df.loc[(df.machine_type == m) & (df.condition == cond), f] for m in machines]
            pos = np.arange(len(machines)) * 3 + j
            bp = ax.boxplot(data, positions=pos, widths=0.8, patch_artist=True, showfliers=False)
            for patch in bp["boxes"]:
                patch.set(facecolor=COLORS[cond], alpha=0.65)
            for med in bp["medians"]:
                med.set(color="black")
            ax.plot([], [], color=COLORS[cond], label=cond, linewidth=6, alpha=0.65)
        ax.set_xticks(np.arange(len(machines)) * 3 + 0.5)
        ax.set_xticklabels(machines, fontsize=8)
        ax.set_title(FEATURE_LABELS.get(f, f), fontsize=8)
        ax.tick_params(labelsize=7)
        if k == 0:
            ax.legend(fontsize=7)
    fig.suptitle("Condition comparison across machine types", fontsize=11)
    fig.tight_layout()
    return fig


def plot_separability_heatmap(sep):
    pivot = sep.pivot(index="feature", columns="machine_type", values="auroc_sep").reindex(FEATURES)
    fig = new_fig(1.4 * len(pivot.columns) + 4, 6.4)
    ax = fig.add_subplot(111)
    im = ax.imshow(pivot.values, cmap="YlOrRd", vmin=0.5, vmax=1.0, aspect="auto")
    ax.set_xticks(range(pivot.shape[1]), [c.capitalize() for c in pivot.columns])
    ax.set_yticks(range(pivot.shape[0]), [FEATURE_LABELS.get(f, f) for f in pivot.index], fontsize=8)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, f"{pivot.values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="single-feature AUROC (direction ignored)")
    ax.set_title("Which features separate abnormal from normal sounds?", fontsize=11)
    fig.tight_layout()
    return fig


def plot_correlation(df):
    corr = df[FEATURES].corr()
    fig = new_fig(8.2, 7)
    ax = fig.add_subplot(111)
    im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(FEATURES)), FEATURES, rotation=90, fontsize=7)
    ax.set_yticks(range(len(FEATURES)), FEATURES, fontsize=7)
    fig.colorbar(im, ax=ax, label="Pearson r")
    ax.set_title("Acoustic feature correlation (all clips)", fontsize=11)
    fig.tight_layout()
    return fig


def plot_pca(df):
    machines = _machines(df)
    fig = new_fig(10, 8)
    for i, m in enumerate(machines):
        ax = fig.add_subplot(2, 2, i + 1)
        g = df[df.machine_type == m]
        xs = StandardScaler().fit_transform(g[FEATURES])
        pca = PCA(2, random_state=0).fit(xs)
        xy = pca.transform(xs)
        for cond in ("normal", "abnormal"):
            mk = (g.condition == cond).to_numpy()
            ax.scatter(xy[mk, 0], xy[mk, 1], s=14, alpha=0.65, color=COLORS[cond], label=cond)
        ev = pca.explained_variance_ratio_
        ax.set_title(f"{m.capitalize()} (PC1 {ev[0]:.0%}, PC2 {ev[1]:.0%})", fontsize=10)
        ax.set_xlabel("PC1", fontsize=8)
        ax.set_ylabel("PC2", fontsize=8)
        ax.tick_params(labelsize=7)
        if i == 0:
            ax.legend(fontsize=8)
    fig.suptitle("PCA of standardised acoustic features", fontsize=11)
    fig.tight_layout()
    return fig


def plot_roc(curves):
    machines = sorted({m for m, _ in curves})
    fig = new_fig(10, 4.2)
    for k, model in enumerate(("isolation_forest", "mahalanobis")):
        ax = fig.add_subplot(1, 2, k + 1)
        for m in machines:
            if (m, model) in curves:
                fpr, tpr, auc = curves[(m, model)]
                ax.plot(fpr, tpr, label=f"{m} (AUC {auc:.2f})")
        ax.plot([0, 1], [0, 1], "k--", linewidth=0.8)
        ax.set_title(model.replace("_", " "), fontsize=10)
        ax.set_xlabel("false positive rate", fontsize=8)
        ax.set_ylabel("true positive rate", fontsize=8)
        ax.legend(fontsize=7)
        ax.tick_params(labelsize=7)
    fig.suptitle("Anomaly detector ROC (trained on normal clips only)", fontsize=11)
    fig.tight_layout()
    return fig


def plot_mean_spectra(samples):
    machines = sorted({m for m, _ in samples})
    fig = new_fig(10, 7.4)
    for i, m in enumerate(machines):
        ax = fig.add_subplot(2, 2, i + 1)
        for cond in ("normal", "abnormal"):
            if (m, cond) in samples:
                y, fs = samples[(m, cond)]
                f, p = signal.welch(y, fs, nperseg=2048)
                ax.semilogy(f, p + 1e-14, color=COLORS[cond], label=cond, linewidth=1)
        ax.set_title(m.capitalize(), fontsize=10)
        ax.set_xlabel("frequency (Hz)", fontsize=8)
        ax.set_ylabel("PSD", fontsize=8)
        ax.tick_params(labelsize=7)
        if i == 0:
            ax.legend(fontsize=8)
    fig.suptitle("Power spectral density of example clips", fontsize=11)
    fig.tight_layout()
    return fig


def plot_spectrograms(samples):
    machines = sorted({m for m, _ in samples})
    fig = new_fig(9, 2.6 * len(machines))
    for r, m in enumerate(machines):
        for c, cond in enumerate(("normal", "abnormal")):
            ax = fig.add_subplot(len(machines), 2, r * 2 + c + 1)
            if (m, cond) in samples:
                y, fs = samples[(m, cond)]
                f, t, s = signal.spectrogram(y, fs, nperseg=512, noverlap=384)
                ax.pcolormesh(t, f, 10 * np.log10(s + 1e-12), shading="auto", cmap="magma")
            ax.set_title(f"{m} - {cond}", fontsize=9)
            ax.tick_params(labelsize=7)
            if c == 0:
                ax.set_ylabel("Hz", fontsize=8)
            if r == len(machines) - 1:
                ax.set_xlabel("time (s)", fontsize=8)
    fig.tight_layout()
    return fig


# --- animations -------------------------------------------------------------------
def _save_animation(anim, base_path, fps):
    """Write <base>.gif always, and <base>.mp4 (HTML5-playable with controls) when ffmpeg is installed."""
    written = []
    gif = base_path.with_suffix(".gif")
    anim.save(gif, writer=animation.PillowWriter(fps=fps))
    written.append(gif)
    if shutil.which("ffmpeg"):
        mp4 = base_path.with_suffix(".mp4")
        anim.save(mp4, writer=animation.FFMpegWriter(fps=fps, codec="libx264",
                                                     extra_args=["-pix_fmt", "yuv420p"]))
        written.append(mp4)
    return written


def animate_sliding_window(samples, machine, base_path, win_s=0.25, hop_s=0.1, fps=10):
    """Waveform with a sliding window (top) and the window power spectrum (bottom), normal vs abnormal."""
    (yn, fs), (ya, _) = samples[(machine, "normal")], samples[(machine, "abnormal")]
    n = min(len(yn), len(ya))
    t = np.arange(n) / fs
    win, hop = int(win_s * fs), int(hop_s * fs)
    starts = list(range(0, n - win + 1, hop))
    fig = new_fig(8, 6, dpi=70)
    ax1, ax2 = fig.add_subplot(211), fig.add_subplot(212)
    peak = max(np.abs(yn[:n]).max(), np.abs(ya[:n]).max())
    ax1.plot(t, yn[:n] / peak + 1.2, color=COLORS["normal"], linewidth=0.5, label="normal")
    ax1.plot(t, ya[:n] / peak - 1.2, color=COLORS["abnormal"], linewidth=0.5, label="abnormal")
    span = Rectangle((0, -2.7), win_s, 5.4, color="gold", alpha=0.35)
    ax1.add_patch(span)
    ax1.set_ylim(-2.7, 2.7)
    ax1.set_xlim(0, n / fs)
    ax1.set_yticks([])
    ax1.set_xlabel("time (s)")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.set_title(f"{machine.capitalize()}: sliding {win_s * 1000:.0f} ms window")
    ln, = ax2.semilogy([], [], color=COLORS["normal"], label="normal")
    la, = ax2.semilogy([], [], color=COLORS["abnormal"], label="abnormal")
    ax2.set_xlim(0, fs / 2)
    ax2.set_ylim(1e-10, 1e-1)
    ax2.set_xlabel("frequency (Hz)")
    ax2.set_ylabel("window PSD")
    ax2.legend(fontsize=8)
    fig.tight_layout()

    def update(i):
        s = starts[i]
        span.set_x(s / fs)
        for line, y in ((ln, yn), (la, ya)):
            f, p = signal.welch(y[s:s + win], fs, nperseg=1024)
            line.set_data(f, p + 1e-14)
        return span, ln, la

    anim = animation.FuncAnimation(fig, update, frames=len(starts), blit=False)
    return _save_animation(anim, base_path, fps)


def animate_window_trajectories(samples, base_path, fps=10):
    """Per-window spectral centroid over time for each machine type, revealed progressively."""
    machines = sorted({m for m, c in samples if (m, "normal") in samples and (m, "abnormal") in samples})
    data = {m: {c: window_features(*samples[(m, c)]) for c in ("normal", "abnormal")} for m in machines}
    nframes = min(len(d["normal"]) for d in data.values())
    fig = new_fig(9, 6.4, dpi=70)
    axes, lines = {}, {}
    for i, m in enumerate(machines):
        ax = fig.add_subplot(2, 2, i + 1)
        allc = np.concatenate([data[m][c]["spectral_centroid"] for c in data[m]])
        ax.set_xlim(0, data[m]["normal"]["time_s"].max())
        ax.set_ylim(allc.min() * 0.9, allc.max() * 1.1)
        ax.set_title(m.capitalize(), fontsize=10)
        ax.set_xlabel("time (s)", fontsize=8)
        ax.set_ylabel("centroid (Hz)", fontsize=8)
        ax.tick_params(labelsize=7)
        for c in ("normal", "abnormal"):
            lines[(m, c)], = ax.plot([], [], color=COLORS[c], label=c, linewidth=1.4)
        if i == 0:
            ax.legend(fontsize=8)
    fig.suptitle("Spectral centroid per 250 ms window", fontsize=11)
    fig.tight_layout()

    def update(k):
        for (m, c), line in lines.items():
            d = data[m][c]
            line.set_data(d["time_s"][: k + 1], d["spectral_centroid"][: k + 1])
        return list(lines.values())

    anim = animation.FuncAnimation(fig, update, frames=nframes, blit=False)
    return _save_animation(anim, base_path, fps)


def animate_scatter_buildup(df, base_path, fps=10, frames=40, seed=0):
    """Clips appear in the RMS / spectral-centroid plane, coloured by condition (features only)."""
    machines = _machines(df)
    rng = np.random.default_rng(seed)
    order = {m: rng.permutation(df.index[df.machine_type == m].to_numpy()) for m in machines}
    fig = new_fig(9, 6.4, dpi=70)
    arts = {}
    for i, m in enumerate(machines):
        ax = fig.add_subplot(2, 2, i + 1)
        g = df[df.machine_type == m]
        ax.set_xlim(g["rms"].min() * 0.9, g["rms"].max() * 1.1)
        ax.set_ylim(g["spectral_centroid"].min() * 0.9, g["spectral_centroid"].max() * 1.1)
        ax.set_title(m.capitalize(), fontsize=10)
        ax.set_xlabel("RMS", fontsize=8)
        ax.set_ylabel("spectral centroid (Hz)", fontsize=8)
        ax.tick_params(labelsize=7)
        for c in ("normal", "abnormal"):
            arts[(m, c)] = ax.scatter([], [], s=14, color=COLORS[c], alpha=0.7, label=c)
        if i == 0:
            ax.legend(fontsize=8)
    title = fig.suptitle("", fontsize=11)
    fig.tight_layout()

    def update(k):
        frac = (k + 1) / frames
        for m in machines:
            idx = order[m][: max(1, int(len(order[m]) * frac))]
            g = df.loc[idx]
            for c in ("normal", "abnormal"):
                s = g[g.condition == c]
                arts[(m, c)].set_offsets(np.c_[s["rms"], s["spectral_centroid"]])
        title.set_text(f"Clips analysed: {int(frac * 100)}%")
        return list(arts.values())

    anim = animation.FuncAnimation(fig, update, frames=frames, blit=False)
    return _save_animation(anim, base_path, fps)
