"""Gera as figuras do relatório a partir de dados/ e resultados/ (exceto o mapa de escoamento)."""
import numpy as np
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer
from scipy.stats import weibull_min
from comum import FIG, RES, MODELOS, ERA5, GWA, curvas, weibull_setorial

plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "savefig.dpi": 200})
FIG.mkdir(exist_ok=True)
C = {"RD97": "#4C72B0", "RD116": "#55A868", "RD150": "#C44E52", "RD158": "#8172B2"}
P50 = {"A5-I": 216943.7, "A5-II": 248460.1, "A5-III": 205487.5, "A5-IV": 240725.8, "A5-V": 169381.3, "A5-VI": 179612.6}
L = pd.read_csv(RES / "layout_completo.csv")
R = pd.read_csv(RES / "resultados.csv")

# 01-02 curvas na densidade de comparação
for q, lab, fn in [(0, "Potência (kW)", "01_curvas_potencia"), (1, "$C_T$ (-)", "02_curvas_ct")]:
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for m in MODELOS:
        T = curvas(m)[q]
        ax.plot(T.WS, T["1.225"], label=f"{m} ({MODELOS[m][2]/1000:.1f} MW, D={MODELOS[m][1]} m)", color=C[m])
    ax.set_xlabel("Velocidade (m/s)"); ax.set_ylabel(lab); ax.legend(fontsize=8); ax.set_xlim(0, 30); ax.set_ylim(bottom=0)
    fig.tight_layout(); fig.savefig(FIG / f"{fn}.png"); plt.close()

# 03 densidade RD158
fig, ax = plt.subplots(figsize=(8, 3.6)); T = curvas("RD158")[0]
for j, c in enumerate(T.columns[1:]):
    ax.plot(T.WS, T[c], color=plt.cm.viridis(j / 6), label=f"{float(c):.3f} kg/m³")
ax.set_xlim(3, 14); ax.set_ylim(bottom=0); ax.set_xlabel("Velocidade (m/s)"); ax.set_ylabel("Potência (kW)"); ax.legend(fontsize=8, ncol=2)
fig.tight_layout(); fig.savefig(FIG / "03_densidade_rd158.png"); plt.close()

# 05 layout
fig, ax = plt.subplots(figsize=(7.2, 8.2))
st = {"Assuruá 1–3": dict(marker="o", s=14), "Assuruá 4": dict(marker="s", s=22), "Assuruá 5": dict(marker="^", s=40)}
for (f, m), g in L.groupby(["fase", "modelo"]):
    ax.scatter(g.x / 1e3, g.y / 1e3, c=C[m], label=f"{f} – {m}", edgecolor="k", linewidth=.3, **st[f])
A5 = L[L.fase == "Assuruá 5"].copy(); A5["lab"] = A5.spe
A5.loc[(A5.spe == "A5-VI") & (A5.hub == 125), "lab"] = "A5-VI (sul)"
A5.loc[(A5.spe == "A5-VI") & (A5.hub == 101), "lab"] = "A5-VI (norte)"
for s, g in A5.groupby("lab"):
    ax.annotate(s, (g.x.mean() / 1e3, g.y.mean() / 1e3), xytext=(6, 0), textcoords="offset points", fontsize=8, color="#4b3c8a", weight="bold")
t = Transformer.from_crs(4326, 31983, always_xy=True)
for k, (la, lo, u, _) in enumerate(GWA.GWA):
    x, y = t.transform(lo, la)
    ax.plot(x / 1e3, y / 1e3, "x", color="darkorange", ms=8, mew=2, label="Pontos GWA" if k == 0 else None)
    ax.annotate(f"P{k+1}: {u:.2f}", (x / 1e3, y / 1e3), xytext=(5, -10), textcoords="offset points", fontsize=7, color="darkorange")
ax.set_aspect("equal"); ax.set_xlabel("Leste (km) – SIRGAS 2000 / UTM 23S"); ax.set_ylabel("Norte (km)")
ax.annotate("", xy=(0.95, 0.93), xytext=(0.95, 0.85), xycoords="axes fraction", arrowprops=dict(arrowstyle="->")); ax.text(0.95, 0.94, "N", transform=ax.transAxes, ha="center")
ax.legend(fontsize=7.5, loc="lower right"); fig.tight_layout(); fig.savefig(FIG / "05_layout.png"); plt.close()

# 06 rosa ERA5
SW = weibull_setorial(); S = [[float(v) for v in s.split(",")] for s in ERA5.SECT.split(";")]
th = np.deg2rad(np.arange(0, 360, 30)); fig = plt.figure(figsize=(8.4, 3.8))
for j, (vals, tit) in enumerate([(SW[:, 0] * 100, "Frequência por setor (%)"), (np.array([s[1] for s in S]), "Velocidade média por setor (m/s)")]):
    ax = fig.add_subplot(1, 2, j + 1, projection="polar"); ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.bar(th, vals, width=np.deg2rad(28), color="#4C72B0" if j == 0 else "#DD8452", edgecolor="k", linewidth=.4); ax.set_title(tit, fontsize=10, pad=12)
fig.tight_layout(); fig.savefig(FIG / "06_rosa_era5.png"); plt.close()

# 07 distribuição e ciclos
tab = np.array([[int(x) for x in r.split(",")] for r in ERA5.TAB.split(";")]); h = tab.sum(0) / tab.sum()
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
axs[0].bar(np.arange(26) + .5, h * 100, width=.9, color="#4C72B0", label="ERA5 (100 m)")
u = np.linspace(0, 14, 200); axs[0].plot(u, 100 * sum(f * weibull_min.pdf(u, k, scale=A) for f, A, k in SW), "k-", lw=1, label="Weibull setorial")
axs[0].set_xlim(0, 14); axs[0].set_ylim(bottom=0); axs[0].set_xlabel("Velocidade (m/s)"); axs[0].set_ylabel("Frequência (%)"); axs[0].legend(fontsize=7)
axs[1].plot(range(1, 13), ERA5.MON, "o-"); axs[1].set_xticks(range(1, 13)); axs[1].set_xticklabels(list("JFMAMJJASOND"))
axs[1].set_ylabel("U média 100 m (m/s)"); axs[1].set_ylim(0, 7.5); axs[1].set_title("Ciclo anual", fontsize=9)
loc = [(hh - 3) % 24 for hh in range(24)]; d = np.array(ERA5.DIURNAL_UTC); o = np.argsort(loc)
axs[2].plot(np.array(loc)[o], d[o], "o-", ms=3); axs[2].set_xlabel("Hora local (UTC−3)"); axs[2].set_title("Ciclo diário", fontsize=9)
axs[2].set_xticks(range(0, 24, 6)); axs[2].set_ylim(0, 7.5); axs[2].set_ylabel("U média 100 m (m/s)")
fig.tight_layout(); fig.savefig(FIG / "07_distribuicao_ciclos.png"); plt.close()

# 08 comparação com P50
a5 = R[R.fase == "Assuruá 5"]; fb = a5.wb_com_g.sum() / a5.w_com_g.sum(); gb = a5.groupby("spe"); sp = list(P50); x = np.arange(6); w = .27
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(x - w, [gb.E_bruta.sum()[s] / 1e3 for s in sp], w, label="Bruta (calculada)", color="#4C72B0")
ax.bar(x, [gb.w_com.sum()[s] / 1e3 * fb for s in sp], w, label="Esteira e blockage (calculada)", color="#55A868")
ax.bar(x + w, [P50[s] / 1e3 for s in sp], w, label="P50 certificado (EPE)", color="#C44E52")
ax.set_xticks(x); ax.set_xticklabels([s.replace("A5-", "A5 ") for s in sp]); ax.set_ylabel("GWh/ano"); ax.set_ylim(0, 310)
ax.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.15)); fig.tight_layout(); fig.savefig(FIG / "08_comparacao_p50.png"); plt.close()

# 10 perdas por turbina
R["perda_est"] = 100 * (1 - R.w_com / R.livre); R["imp"] = 100 * (R.w_sem - R.w_com) / R.w_sem
a5 = R[R.fase == "Assuruá 5"]; ex = R[R.fase != "Assuruá 5"]
fig, axs = plt.subplots(1, 2, figsize=(11, 7.2))
axs[0].scatter(ex.x / 1e3, ex.y / 1e3, s=6, c="lightgray", label="Fases 1 a 4")
sc = axs[0].scatter(a5.x / 1e3, a5.y / 1e3, c=a5.perda_est, cmap="Reds", vmin=0, vmax=8, marker="^", s=45, edgecolor="k", linewidth=.3)
plt.colorbar(sc, ax=axs[0], shrink=.7, label="Perda por esteira (%)"); axs[0].set_title("(a) Perda por esteira em cada turbina de Assuruá 5", fontsize=10)
axs[1].scatter(a5.x / 1e3, a5.y / 1e3, marker="^", s=30, c="#4b3c8a", label="Assuruá 5")
sc2 = axs[1].scatter(ex.x / 1e3, ex.y / 1e3, c=ex.imp, cmap="Oranges", vmin=0, vmax=5, s=16, edgecolor="k", linewidth=.2)
plt.colorbar(sc2, ax=axs[1], shrink=.7, label="Perda causada por Assuruá 5 (%)"); axs[1].set_title("(b) Perda das fases 1 a 4 causada por Assuruá 5", fontsize=10)
for a in axs: a.set_aspect("equal"); a.set_xlabel("Leste (km)"); a.legend(fontsize=8, loc="lower left")
axs[0].set_ylabel("Norte (km)"); fig.tight_layout(); fig.savefig(FIG / "10_perdas_por_turbina.png"); plt.close()

# 11 perda por setor
Sx = pd.read_csv(RES / "perda_por_setor_A5.csv", index_col=0); x = np.arange(12); w = .4
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(x - w / 2, Sx.share_E, w, label="Participação na energia bruta (%)", color="#4C72B0")
ax.bar(x + w / 2, Sx.perda_pct, w, label="Perda por esteira no setor (%)", color="#C44E52")
ax.set_xticks(x); ax.set_xticklabels([f"{int(d)}°" for d in Sx.index]); ax.set_ylim(bottom=0)
ax.set_xlabel("Setor de direção (de onde vem o vento)"); ax.set_ylabel("%"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "11_perda_por_setor.png"); plt.close()
print("figuras gravadas em", FIG)
