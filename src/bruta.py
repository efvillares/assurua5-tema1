"""Geração bruta (vento livre) por turbina, integrando a curva de potência na densidade local sobre o recurso."""
import numpy as np
import pandas as pd
from comum import RES, ALPHA, ERA5, curvas, interp_rho, weibull_setorial

SW = weibull_setorial()
du = 0.05
ub = np.arange(0, 40 + du / 2, du)
uc = (ub[:-1] + ub[1:]) / 2


def aep_turbina(modelo, rho, escala, hub):
    ws, p = interp_rho(curvas(modelo)[0], rho)
    pw = np.interp(uc, ws, p, right=0)
    E = 0
    for f, A, k in SW:
        A2 = A * escala * (hub / 100) ** ALPHA
        pr = np.exp(-(ub[:-1] / A2) ** k) - np.exp(-(ub[1:] / A2) ** k)
        E += f * (pw * pr).sum()
    return E * 8760 / 1000  # MWh/ano


def calcula(L, usar_gwa=True, fator=1.0):
    return np.array([aep_turbina(r.modelo, r.rho, (r.u100_gwa / ERA5.U100 if usar_gwa else 1.0) * fator, r.hub)
                     for _, r in L.iterrows()])


if __name__ == "__main__":
    L = pd.read_csv(RES / "layout_completo.csv")
    cap = {"RD97": 2.0, "RD116": 2.5, "RD150": 4.5, "RD158": 5.8}
    sens = []
    for rot, gwa, fac in [("ERA5 sem ajuste", False, 1), ("GWA -5%", True, .95), ("GWA", True, 1), ("GWA +5%", True, 1.05)]:
        E = calcula(L, gwa, fac)
        if rot == "GWA":
            L["E_bruta"] = E
        a5 = L.fase == "Assuruá 5"
        sens.append((rot, E[a5].sum() / 1e3, 100 * E[a5].sum() / (8760 * 243.6)))
    L.to_csv(RES / "layout_completo.csv", index=False)
    S = pd.DataFrame(sens, columns=["recurso", "E_A5_GWh", "FC_%"])
    S.to_csv(RES / "bruta_sensibilidade.csv", index=False)
    print(S.round(2).to_string(index=False))
