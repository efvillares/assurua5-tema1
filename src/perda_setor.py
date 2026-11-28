"""Perda por esteira de Assuruá 5 por setor de direção (complexo completo)."""
import numpy as np
import pandas as pd
from comum import RES
from modelo_pywake import L, simula, com_vizinhos
L = com_vizinhos(L)  # caso base: complexo + Ventos de São Vitor

a5 = np.where((L.fase == "Assuruá 5").values)[0]
e = {t: simula(L, t).aep(normalize_probabilities=False).isel(wt=a5).sum(["wt", "ws"]).values * 1e3
     for t in ("livre", "esteira")}
wd = np.arange(0, 360, 2)
d = pd.DataFrame({"setor": (((wd + 15) % 360) // 30).astype(int) * 30, "El": e["livre"], "Ew": e["esteira"]}).groupby("setor").sum()
d["perda_pct"] = 100 * (1 - d.Ew / d.El)
d["share_E"] = 100 * d.El / d.El.sum()
d["share_perda"] = 100 * (d.El - d.Ew) / (d.El - d.Ew).sum()
d.to_csv(RES / "perda_por_setor_A5.csv")
print(d.round(2).to_string())
