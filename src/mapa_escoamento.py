"""Mapas de escoamento ilustrativos (105°, 10 m/s, vento uniforme): esteira no complexo e blockage em A5 I-II."""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from py_wake import HorizontalGrid
from comum import FIG
from modelo_pywake import L, site, modelo, com_vizinhos
LV = com_vizinhos(L)

s = site(L, speedup=False)
fig, axs = plt.subplots(1, 2, figsize=(11, 7.2), gridspec_kw={"width_ratios": [1.25, 1]})
r = modelo(s, "esteira")(LV.x.values, LV.y.values, type=LV.tipo.values, wd=[105], ws=[10])
g = HorizontalGrid(x=np.arange(LV.x.min() - 3000, LV.x.max() + 1500, 100), y=np.arange(LV.y.min() - 1500, LV.y.max() + 1500, 100), h=110)
fm = r.flow_map(grid=g, wd=105, ws=10)
niv = np.linspace(0.6, 1.02, 22)
c = axs[0].contourf(fm.x / 1e3, fm.y / 1e3, fm.WS_eff.squeeze().values / 10, levels=niv, cmap="Blues_r", extend="both")
for f, mk in [("Assuruá 1–3", "o"), ("Assuruá 4", "s"), ("Assuruá 5", "^")]:
    gg = L[L.fase == f]
    axs[0].scatter(gg.x / 1e3, gg.y / 1e3, s=10 if mk == "o" else 18, marker=mk, c="k" if f != "Assuruá 5" else "#d62728", label=f, zorder=3)
vz = LV[LV.fase == "Ventos de São Vitor"]
axs[0].scatter(vz.x / 1e3, vz.y / 1e3, s=12, marker="D", c="dimgray", label="Ventos de São Vitor", zorder=3)
axs[0].set_aspect("equal"); axs[0].legend(fontsize=8, loc="lower left")
axs[0].set_title("(a) Somente esteira, vento de 105°, 10 m/s", fontsize=10)
axs[0].set_xlabel("Leste (km)"); axs[0].set_ylabel("Norte (km)")
plt.colorbar(c, ax=axs[0], shrink=.7, label="$U_{ef}/U_\\infty$ a 110 m")
sub = L[L.spe.isin(["A5-I", "A5-II"])]
rb = modelo(s, "esteira+blockage")(sub.x.values, sub.y.values, type=sub.tipo.values, wd=[105], ws=[10])
g2 = HorizontalGrid(x=np.arange(sub.x.min() - 2500, sub.x.max() + 1500, 40), y=np.arange(sub.y.min() - 1200, sub.y.max() + 1200, 40), h=101)
fb = rb.flow_map(grid=g2, wd=105, ws=10); Wb = fb.WS_eff.squeeze().values / 10
axs[1].contourf(fb.x / 1e3, fb.y / 1e3, Wb, levels=niv, cmap="Blues_r", extend="both")
axs[1].contour(fb.x / 1e3, fb.y / 1e3, Wb, levels=[0.98, 0.99, 0.995], colors="orange", linewidths=.8)
axs[1].scatter(sub.x / 1e3, sub.y / 1e3, marker="^", c="#d62728", s=25, zorder=3)
axs[1].set_aspect("equal"); axs[1].set_xlabel("Leste (km)")
axs[1].set_title("(b) Esteira e blockage, A5 I e II (105°, 10 m/s)", fontsize=10)
xm, ym = sub.x.max() / 1e3, sub.y.mean() / 1e3
axs[1].annotate("vento", xy=(xm + 0.2, ym - 0.23), xytext=(xm + 1.2, ym - 0.5), arrowprops=dict(arrowstyle="->"), fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "09_mapa_escoamento.png", dpi=200)
