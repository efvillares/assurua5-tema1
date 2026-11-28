"""Executa os cenários do estudo e grava a energia por turbina em resultados/resultados.csv.

Uso: python simulacoes.py            (todos os cenários; o de blockage leva ~15 min)
     python simulacoes.py --rapido   (sem os cenários com blockage)
"""
import sys
import time
import numpy as np
import pandas as pd
from comum import RES
from modelo_pywake import L, aep

rapido = "--rapido" in sys.argv
out = L[["id", "fase", "spe", "modelo", "hub", "x", "y", "u_hub", "rho", "E_bruta"]].copy()
semA5 = L[L.fase != "Assuruá 5"].reset_index(drop=True)
soA5 = L[L.fase == "Assuruá 5"].reset_index(drop=True)


def grava(col, e, Ls):
    m = out.id.isin(Ls.id)
    out.loc[m, col] = pd.Series(e, index=Ls.id).reindex(out.id[m]).values


def passo(nome, f):
    t = time.time(); f(); print(f"{nome}: {time.time() - t:.0f} s", flush=True)
    out.to_csv(RES / "resultados.csv", index=False)  # grava o progresso a cada cenário


passo("vento livre", lambda: grava("livre", aep(L, "livre", passo_wd=5), L))
passo("esteira com A5", lambda: grava("w_com", aep(L, "esteira"), L))
passo("esteira sem A5", lambda: grava("w_sem", aep(semA5, "esteira"), semA5))
passo("esteira só A5", lambda: grava("w_so_A5", aep(soA5, "esteira"), soA5))
for ti in (0.07, 0.13):
    passo(f"esteira TI={ti}", lambda: (grava(f"w_com_TI{ti}", aep(L, "esteira", ti=ti), L),
                                       grava(f"w_sem_TI{ti}", aep(semA5, "esteira", ti=ti), semA5)))
if not rapido:
    g = np.arange(0, 30.01, 1.0)  # grade mais grosseira para o blockage (custo computacional)
    passo("esteira (grade grossa)", lambda: (grava("w_com_g", aep(L, "esteira", passo_wd=10, ws=g), L),
                                             grava("w_sem_g", aep(semA5, "esteira", passo_wd=10, ws=g), semA5)))
    passo("esteira+blockage com A5", lambda: grava("wb_com_g", aep(L, "esteira+blockage", passo_wd=10, ws=g, wd_chunks=12), L))
    passo("esteira+blockage sem A5", lambda: grava("wb_sem_g", aep(semA5, "esteira+blockage", passo_wd=10, ws=g, wd_chunks=12), semA5))
out.to_csv(RES / "resultados.csv", index=False)
print("resultados gravados em", RES / "resultados.csv")
