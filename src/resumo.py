"""Resume os resultados: geração bruta, líquida, perdas e impacto nas fases 1 a 4."""
import pandas as pd
from comum import RES

R = pd.read_csv(RES / "resultados.csv")
a5 = R[R.fase == "Assuruá 5"]
Eb, Ew = a5.E_bruta.sum() / 1e3, a5.w_com.sum() / 1e3
fb = a5.wb_com_g.sum() / a5.w_com_g.sum()     # fator do blockage (mesma grade)
El = Ew * fb
fc = lambda E: 100 * E / (8.76 * 243.6)
print(f"Assuruá 5: bruta {Eb:.1f} GWh/ano (FC {fc(Eb):.1f}%), esteira {Ew:.1f} ({100*(1-Ew/Eb):.2f}%), "
      f"esteira+blockage {El:.1f} GWh/ano (FC {fc(El):.1f}%, perda {100*(1-El/Eb):.2f}%)")
print(f"Assuruá 5 isolado (só esteira interna): {a5.w_so_A5.sum()/1e3:.1f} GWh/ano" if "w_so_A5" in R else "")
print("\nPor parque de A5 (GWh/ano):")
g = a5.groupby("spe")[["E_bruta", "w_com"]].sum() / 1e3
g["perda_esteira_%"] = 100 * (1 - g.w_com / g.E_bruta)
print(g.round(2).to_string())
ex = R[R.fase != "Assuruá 5"]
print("\nImpacto de A5 nas fases 1 a 4 (esteira + blockage):")
tot = []
for f, gg in ex.groupby("fase"):
    s = gg.w_sem.sum() * gg.wb_sem_g.sum() / gg.w_sem_g.sum()
    c = gg.w_com.sum() * gg.wb_com_g.sum() / gg.w_com_g.sum()
    tot.append((f, s / 1e3, c / 1e3, (s - c), 100 * (s - c) / s))
T = pd.DataFrame(tot, columns=["fase", "sem_A5_GWh", "com_A5_GWh", "perda_MWh", "perda_%"])
print(T.round(2).to_string(index=False))
print(f"Total: {T.perda_MWh.sum()/1e3:.2f} GWh/ano ({100*T.perda_MWh.sum()/(1e3*T.sem_A5_GWh.sum()):.2f}%)")
