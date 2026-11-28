"""Cenários da entrega final: vizinhos, modelos alternativos de esteira e blockage, turbulência e recurso.

Grava resultados/resultados_final.csv (MWh/ano por turbina e cenário). Leva cerca de 45 min.
Convenção das colunas: <cenário>_com (complexo com A5) e <cenário>_sem (complexo sem A5).
Todos os cenários incluem Ventos de São Vitor, exceto os marcados com "semviz".
"""
import time
import numpy as np
import pandas as pd
from comum import RES, ERA5
from bruta import aep_turbina
from modelo_pywake import L, com_vizinhos, aep

P50 = {"A4-I": 201316.0, "A4-II": 177991.9, "A4-III": 202392.6, "A4-IV": 213608.4, "A4-V": 217793.3, "A4-VI": 195650.1,
       "A5-I": 216943.7, "A5-II": 248460.1, "A5-III": 205487.5, "A5-IV": 240725.8, "A5-V": 169381.3, "A5-VI": 179612.6}

LV = com_vizinhos(L)                                   # complexo + Ventos de São Vitor
A5 = L[L.fase == "Assuruá 5"].reset_index(drop=True)
out = LV[["id", "fase", "spe", "modelo", "hub", "x", "y"]].copy()
G = np.arange(0, 30.01, 1.0)                          # grade de velocidades dos cenários com blockage


def grava(col, e, Ls):
    m = out.id.isin(Ls.id)
    out.loc[m, col] = pd.Series(e, index=Ls.id.values).reindex(out.id[m]).values
    out.to_csv(RES / "resultados_final.csv", index=False)


def par(nome, **kw):
    t = time.time()
    sem = LV[LV.fase != "Assuruá 5"].reset_index(drop=True)
    grava(f"{nome}_com", aep(LV, **kw), LV)
    grava(f"{nome}_sem", aep(sem, **kw), sem)
    print(f"{nome}: {time.time() - t:.0f} s", flush=True)


t = time.time(); grava("livre", aep(LV, "livre", passo_wd=5), LV); print("livre", flush=True)
par("w_niayifar", tipo="esteira")
grava("w_so_A5", aep(A5, "esteira"), A5)
Ls = L.reset_index(drop=True); Ls_sem = Ls[Ls.fase != "Assuruá 5"].reset_index(drop=True)
grava("w_semviz_com", aep(Ls, "esteira"), Ls); grava("w_semviz_sem", aep(Ls_sem, "esteira"), Ls_sem); print("sem vizinhos", flush=True)
for e in ("bastankhah", "turbopark", "noj"):
    par(f"w_{e}", tipo="esteira", opcoes={"esteira": e})
par("w_niayifar_quad", tipo="esteira", opcoes={"sobreposicao": "quadratica"})
for ti in (0.07, 0.13):
    par(f"w_TI{int(ti * 100):02d}", tipo="esteira", ti=ti)

# blockage: grade de 10° e 1 m/s; a razão com o cenário só de esteira na mesma grade é aplicada à grade fina
par("wg", tipo="esteira", passo_wd=10, ws=G)
for b in ("autosimilar", "rankine", "hibrido"):
    par(f"wbg_{b}", tipo="esteira+blockage", passo_wd=10, ws=G, opcoes={"blockage": b})
t = time.time()
grava("wg5_com", aep(LV, "esteira", passo_wd=5, ws=G), LV)
grava("wbg5_autosimilar_com", aep(LV, "esteira+blockage", passo_wd=5, ws=G), LV)
print(f"blockage 5 graus: {time.time() - t:.0f} s", flush=True)

# Variantes do recurso: (a) GWA no pixel de cada turbina; (b) nível ajustado ao P50 de cada parque de A4 e A5
LV["u_pixel"] = LV.get("g100")
grava("livre_pixel", aep(LV, "livre", passo_wd=5, col_u="u_pixel"), LV)
par("w_pixel", tipo="esteira", col_u="u_pixel")
liq = out.w_niayifar_com * (out.wbg_autosimilar_com / out.wg_com)     # geração líquida base por turbina
fator = {}
for spe, p50 in P50.items():
    m = (LV.spe == spe).values
    sub = LV[m]
    e0 = sum(aep_turbina(r.modelo, r.rho, r.u100_gwa / ERA5.U100, r.hub) for _, r in sub.iterrows())
    e1 = sum(aep_turbina(r.modelo, r.rho, 1.03 * r.u100_gwa / ERA5.U100, r.hub) for _, r in sub.iterrows())
    elast = np.log(e1 / e0) / np.log(1.03)                            # elasticidade energia-velocidade do parque
    fator[spe] = (p50 / liq[m.nonzero()[0]].sum()) ** (1 / elast)
LV["u_cal"] = LV.u100_gwa * LV.spe.map(fator).fillna(1.0)
pd.Series(fator, name="fator_velocidade").to_csv(RES / "fatores_calibracao_p50.csv")
grava("livre_cal", aep(LV, "livre", passo_wd=5, col_u="u_cal"), LV)
par("w_cal", tipo="esteira", col_u="u_cal")
print("FIM", flush=True)
