"""Sensibilidades da geração bruta de Assuruá 5: perfil mensal e densidade sazonal, cisalhamento,
interpolação do nível de vento e variabilidade interanual. Grava resultados/sensibilidade_bruta.csv e
resultados/geracao_mensal_A5.csv."""
import importlib.util
import numpy as np
import pandas as pd
from scipy.special import gamma
from scipy.optimize import brentq
import comum
from comum import RES, DADOS, ERA5, ALPHA, curvas, interp_rho, u100_gwa
from bruta import aep_turbina

spec = importlib.util.spec_from_file_location("m", DADOS / "entradas" / "era5_mensal.py")
MES = importlib.util.module_from_spec(spec); spec.loader.exec_module(MES)
L = pd.read_csv(RES / "layout_completo.csv")
A5 = L[L.fase == "Assuruá 5"].copy()
base = A5.E_bruta.sum() / 1e3
linhas = []


def dens(z_abs, T2, P, RH):
    T0 = T2 + 273.15; z0 = ERA5.ZGRID + 2; T = T0 - 0.0065 * (z_abs - z0)
    p = P * 100 * (T / T0) ** (9.80665 / (287.05 * 0.0065))
    e = RH / 100 * 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
    return p / (287.05 * T) * (1 - 0.378 * e / p)


def weib(n, m1, m2):
    if n == 0 or m1 == 0:
        return 0, 1, 2
    f = lambda k: np.sqrt(gamma(1 + 2 / k) / gamma(1 + 1 / k) ** 2 - 1)
    cv = np.clip(np.sqrt(max(m2 - m1 ** 2, 1e-6)) / m1, f(20) * 1.0001, f(0.5) * 0.9999)  # setores com poucas horas
    k = brentq(lambda k: f(k) - cv, 0.5, 20)
    return n, m1 / gamma(1 + 1 / k), k


du = 0.05; ub = np.arange(0, 40 + du / 2, du); uc = (ub[:-1] + ub[1:]) / 2
dias = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
mensal = []
for m, txt in enumerate(MES.MES_SETORES.split("\n")):
    sw = [weib(*[float(v) for v in s.split(",")]) for s in txt.split(";")]
    ntot = sum(s[0] for s in sw)
    T2, P, RH = MES.MES_T_P_RH[m]
    e_ano = e_mes = 0.0
    for _, r in A5.iterrows():
        c = r.u100_gwa / ERA5.U100 * (r.hub / 100) ** ALPHA
        for rho, acc in ((r.rho, "ano"), (dens(r.z_cubo, T2, P, RH), "mes")):
            ws, p = interp_rho(curvas(r.modelo)[0], rho)
            pw = np.interp(uc, ws, p, right=0)
            E = sum(n / ntot * (pw * (np.exp(-(ub[:-1] / (A * c)) ** k) - np.exp(-(ub[1:] / (A * c)) ** k))).sum()
                    for n, A, k in sw if n > 0) * 24 * dias[m] / 1000
            if acc == "ano": e_ano += E
            else: e_mes += E
    mensal.append((m + 1, e_ano / 1e3, e_mes / 1e3, float(np.mean([dens(z, T2, P, RH) for z in A5.z_cubo]))))
M = pd.DataFrame(mensal, columns=["mes", "E_rho_anual_GWh", "E_rho_mensal_GWh", "rho_medio_A5"])
M.to_csv(RES / "geracao_mensal_A5.csv", index=False)
efeito = 100 * (M.E_rho_mensal_GWh.sum() / M.E_rho_anual_GWh.sum() - 1)
linhas.append(("Densidade mensal em vez de anual", efeito))
print(M.round(3).to_string(index=False)); print("efeito densidade sazonal %", round(efeito, 2))

# cisalhamento
for a in (0.13, 0.20):
    comum.ALPHA = a
    import bruta; bruta.ALPHA = a
    E = sum(bruta.aep_turbina(r.modelo, r.rho, r.u100_gwa / ERA5.U100, r.hub) for _, r in A5.iterrows()) / 1e3
    linhas.append((f"Cisalhamento alfa = {a:.2f}", 100 * (E / base - 1)))
import bruta; bruta.ALPHA = ALPHA; comum.ALPHA = ALPHA

# interpolação do nível de vento
for rot, fn in [("IDW potência 1", lambda la, lo: u100_gwa(la, lo, p=1)), ("IDW potência 3", lambda la, lo: u100_gwa(la, lo, p=3)),
                ("Ponto do GWA mais próximo", lambda la, lo: u100_gwa(la, lo, p=50)), ("Pixel do GWA (250 m)", None)]:
    u = A5.g100.values if fn is None else np.array([fn(la, lo) for la, lo in zip(A5.lat, A5.lon)])
    E = sum(aep_turbina(r.modelo, r.rho, uu / ERA5.U100, r.hub) for (_, r), uu in zip(A5.iterrows(), u)) / 1e3
    linhas.append((rot, 100 * (E / base - 1)))

# variabilidade interanual e representatividade do período
a = np.array([v[0] for v in MES.ANUAL.values()]); b = np.array([v[0] for v in MES.ANUAL_1995_2014.values()])
lt = np.r_[a, b]
linhas.append(("Período 2015-2024 frente a 1995-2024 (velocidade)", 100 * (a.mean() / lt.mean() - 1)))
linhas.append(("Desvio-padrão interanual da velocidade (1995-2024)", 100 * lt.std(ddof=1) / lt.mean()))
S = pd.DataFrame(linhas, columns=["sensibilidade", "variacao_%"])
S.to_csv(RES / "sensibilidade_bruta.csv", index=False)
print(S.round(2).to_string(index=False))
