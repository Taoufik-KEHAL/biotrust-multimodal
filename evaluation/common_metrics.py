import numpy as np


def far_frr(genuine, impostor, threshold):
    genuine = np.asarray(genuine, dtype=float)
    impostor = np.asarray(impostor, dtype=float)
    frr = float(np.mean(genuine < threshold))
    far = float(np.mean(impostor >= threshold))
    return far, frr


def sweep(genuine, impostor, n=200):
    allv = np.concatenate([genuine, impostor])
    ths = np.linspace(allv.min(), allv.max(), n)
    fars, frrs = zip(*[far_frr(genuine, impostor, t) for t in ths], strict=False)
    return ths, np.array(fars), np.array(frrs)


def compute_eer(genuine, impostor, n=1000):
    ths, fars, frrs = sweep(genuine, impostor, n)
    i = int(np.argmin(np.abs(fars - frrs)))
    return float((fars[i] + frrs[i]) / 2), float(ths[i])


def table_at_thresholds(genuine, impostor, thresholds):
    rows = []
    for t in thresholds:
        far, frr = far_frr(genuine, impostor, t)
        rows.append({"seuil": t, "FAR": far, "FRR": frr})
    return rows


def plot_roc(curves, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.figure(figsize=(5, 5))
    for label, (g, i) in curves.items():
        _, fars, frrs = sweep(g, i)
        plt.plot(fars, 1 - frrs, label=label)
    plt.plot([0, 1], [0, 1], "k--", alpha=0.3)
    plt.xlabel("FAR")
    plt.ylabel("1 - FRR (TAR)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
