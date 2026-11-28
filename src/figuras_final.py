"""Figuras do relatório final (usa resultados/resultados_final.csv quando disponível)."""
import importlib.util
import numpy as np
import pandas as pd
import rasterio
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer
from comum import FIG, RES, DADOS, GWA

plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "savefig.dpi": 200})
C = {"RD97": "#4C72B0", "RD116": "#55A868", "RD150": "#C44E52", "RD158": "#8172B2", "VSV170": "#7f7f7f"}
P50 = {"A5-I": 216943.7, "A5-II": 248460.1, "A5-III": 205487.5, "A5-IV": 240725.8, "A5-V": 169381.3, "A5-VI": 179612.6}
L = pd.read_csv(RES / "layout_completo.csv")
V = pd.read_csv(RES / "layout_vizinhos.csv")
spec = importlib.util.spec_from_file_location("m", DADOS / "entradas" / "era5_mensal.py")
MES = importlib.util.module_from_spec(spec); spec.loader.exec_module(MES)

# 05 layout com vizinhos
fig, ax = plt.subplots(figsize=(8.2, 8.4))
st = {"Assuruá 1–3": dict(marker="o", s=14), "Assuruá 4": dict(marker="s", s=22), "Assuruá 5": dict(marker="^", s=40)}
for (f, m), g in L.groupby(["fase", "modelo"]):
    ax.scatter(g.x / 1e3, g.y / 1e3, c=C[m], label=f"{f} – {m}", edgecolor="k", linewidth=.3, **st[f])
ax.scatter(V.x / 1e3, V.y / 1e3, c=C["VSV170"], marker="D", s=18, edgecolor="k", linewidth=.3, label="Ventos de São Vitor (6,2 MW)")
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
ax.legend(fontsize=7.5, loc="lower right"); fig.tight_layout(); fig.savefig(FIG / "05_layout.png"); plt.close()

# 12 longo prazo
anos = sorted({**MES.ANUAL_1995_2014, **MES.ANUAL}); u = [{**MES.ANUAL_1995_2014, **MES.ANUAL}[a][0] for a in anos]
fig, ax = plt.subplots(figsize=(8.5, 3.2))
ax.bar(anos, u, color=["#9bb7d4" if a < 2015 else "#4C72B0" for a in anos])
ax.axhline(np.mean(u), color="k", lw=1, label=f"média 1995–2024: {np.mean(u):.2f} m/s")
ax.axhline(np.mean(u[-10:]), color="#C44E52", lw=1, ls="--", label=f"média 2015–2024: {np.mean(u[-10:]):.2f} m/s")
ax.set_ylim(0, 6.5); ax.set_ylabel("U média 100 m (m/s)"); ax.legend(fontsize=8, loc="lower left")
fig.tight_layout(); fig.savefig(FIG / "12_longo_prazo.png"); plt.close()

# 13 mapa GWA
with rasterio.open(DADOS / "entradas" / "gwa_raster" / "area_1_wind-speed_100m.tif") as s:
    a = s.read(1); b = s.bounds
fig, ax = plt.subplots(figsize=(6.6, 8.2))
im = ax.imshow(a, extent=[b.left, b.right, b.bottom, b.top], cmap="viridis", origin="upper")
for f, mk in [("Assuruá 1–3", "o"), ("Assuruá 4", "s"), ("Assuruá 5", "^")]:
    g = L[L.fase == f]; ax.scatter(g.lon, g.lat, marker=mk, s=12 if mk == "o" else 20, facecolor="none", edgecolor="w" if f != "Assuruá 5" else "#ff4d4d", linewidth=.8, label=f)
ax.set_xlim(b.left, b.right); ax.set_ylim(b.bottom, b.top); ax.set_aspect(1 / np.cos(np.deg2rad(11.1)))
ax.set_xlabel("Longitude (°)"); ax.set_ylabel("Latitude (°)"); ax.legend(fontsize=8, loc="lower left"); ax.grid(False)
plt.colorbar(im, ax=ax, shrink=.7, label="Velocidade média a 100 m (m/s)")
fig.tight_layout(); fig.savefig(FIG / "13_mapa_gwa.png"); plt.close()

# 14 geração mensal
M = pd.read_csv(RES / "geracao_mensal_A5.csv")
fig, ax = plt.subplots(figsize=(8.5, 3.2))
ax.bar(M.mes, M.E_rho_mensal_GWh, color="#4C72B0")
for m, e in zip(M.mes, M.E_rho_mensal_GWh):
    ax.text(m, e + 2, f"{e:.0f}", ha="center", fontsize=8)
ax.set_xticks(range(1, 13)); ax.set_xticklabels(["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"])
ax.set_ylabel("Geração bruta (GWh/mês)"); ax.set_ylim(0, 180)
fig.tight_layout(); fig.savefig(FIG / "14_geracao_mensal.png"); plt.close()

if (RES / "resultados_final.csv").exists():
    R = pd.read_csv(RES / "resultados_final.csv")
    a5 = R.fase == "Assuruá 5"; ex = R.fase.isin(["Assuruá 1–3", "Assuruá 4"])
    fb = R.loc[a5, "wbg_autosimilar_com"].sum() / R.loc[a5, "wg_com"].sum()
    # 08 P50
    gb = R[a5].groupby("spe"); Lb = L[L.fase == "Assuruá 5"].groupby("spe").E_bruta.sum()
    sp = list(P50); x = np.arange(6); w = .27
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.bar(x - w, [Lb[s] / 1e3 for s in sp], w, label="Bruta (calculada)", color="#4C72B0")
    ax.bar(x, [gb.w_niayifar_com.sum()[s] / 1e3 * fb for s in sp], w, label="Esteira e blockage (calculada)", color="#55A868")
    ax.bar(x + w, [P50[s] / 1e3 for s in sp], w, label="P50 certificado (EPE)", color="#C44E52")
    ax.set_xticks(x); ax.set_xticklabels([s.replace("A5-", "A5 ") for s in sp]); ax.set_ylabel("GWh/ano"); ax.set_ylim(0, 310)
    ax.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.15)); fig.tight_layout(); fig.savefig(FIG / "08_comparacao_p50.png"); plt.close()
    # 10 perdas por turbina
    R["perda"] = 100 * (1 - R.w_niayifar_com / R.livre); R["imp"] = 100 * (R.w_niayifar_sem - R.w_niayifar_com) / R.w_niayifar_sem
    A = R[a5]; E = R[ex]; VV = R[R.fase == "Ventos de São Vitor"]
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 7.2))
    axs[0].scatter(E.x / 1e3, E.y / 1e3, s=6, c="lightgray", label="Fases 1 a 4")
    axs[0].scatter(VV.x / 1e3, VV.y / 1e3, s=10, marker="D", c="darkgray", label="Ventos de São Vitor")
    sc = axs[0].scatter(A.x / 1e3, A.y / 1e3, c=A.perda, cmap="Reds", vmin=0, vmax=10, marker="^", s=45, edgecolor="k", linewidth=.3)
    plt.colorbar(sc, ax=axs[0], shrink=.7, label="Perda por esteira (%)"); axs[0].set_title("(a) Perda por esteira em cada turbina de Assuruá 5", fontsize=10)
    axs[1].scatter(A.x / 1e3, A.y / 1e3, marker="^", s=30, c="#4b3c8a", label="Assuruá 5")
    sc2 = axs[1].scatter(E.x / 1e3, E.y / 1e3, c=E.imp, cmap="Oranges", vmin=0, vmax=5, s=16, edgecolor="k", linewidth=.2)
    plt.colorbar(sc2, ax=axs[1], shrink=.7, label="Perda causada por Assuruá 5 (%)"); axs[1].set_title("(b) Perda das fases 1 a 4 causada por Assuruá 5", fontsize=10)
    for ax in axs: ax.set_aspect("equal"); ax.set_xlabel("Leste (km)"); ax.legend(fontsize=8, loc="lower left")
    axs[0].set_ylabel("Norte (km)"); fig.tight_layout(); fig.savefig(FIG / "10_perdas_por_turbina.png"); plt.close()
    # 15 modelos
    mods = [("niayifar", "Niayifar\n(base)"), ("bastankhah", "Bastankhah\nk=0,04"), ("noj", "Jensen\nk=0,075"), ("turbopark", "TurbOPark"), ("niayifar_quad", "Niayifar\nquadrática")]
    lv = R.livre[a5].sum()
    perda = [100 * (1 - R[f"w_{m}_com"][a5].sum() / lv) for m, _ in mods]
    imp = [(R[f"w_{m}_sem"][ex].sum() - R[f"w_{m}_com"][ex].sum()) / 1e3 for m, _ in mods]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4)); x = np.arange(len(mods))
    axs[0].bar(x, perda, color=["#4C72B0"] + ["#9bb7d4"] * 4); axs[0].set_ylabel("Perda de A5 (%)")
    axs[1].bar(x, imp, color=["#DD8452"] + ["#f0c3a0"] * 4); axs[1].set_ylabel("Perda nas fases 1 a 4 (GWh/ano)")
    for ax in axs: ax.set_xticks(x); ax.set_xticklabels([l for _, l in mods], fontsize=8); ax.set_ylim(bottom=0)
    fig.tight_layout(); fig.savefig(FIG / "15_modelos.png"); plt.close()
print("figuras finais gravadas")
