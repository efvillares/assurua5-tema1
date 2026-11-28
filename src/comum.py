"""Funções e constantes comuns do estudo do Tema 1 (Assuruá 5)."""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import gamma
from scipy.optimize import brentq

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "dados"
RES = RAIZ / "resultados"
FIG = RAIZ / "figuras"


def _carrega(nome):
    spec = importlib.util.spec_from_file_location(nome, DADOS / "entradas" / f"{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ERA5 = _carrega("era5_estatisticas")   # estatísticas ERA5 2015-2024 a 100 m
GWA = _carrega("gwa_pontos")           # pontos do Global Wind Atlas 4.0
ALPHA = 0.186                          # cisalhamento (perfil GWA 50-150 m)
TI_BASE = 0.10                         # turbulência ambiente (hipótese)

MODELOS = {  # identificador: (arquivo, diâmetro [m], potência nominal [kW])
    "RD97": ("RD-97m_Pot-2.0MW", 97, 2000),
    "RD116": ("RD-116m_Pot-2.5MW", 116, 2500),
    "RD150": ("RD-150m_Pot-4.5MW", 150, 4500),
    "RD158": ("RD-158m_Pot-5.8MW", 158, 5800),
}


def curvas(modelo):
    """Retorna (tabela de potência [kW], tabela de Ct) do modelo."""
    arq = MODELOS[modelo][0]
    P = pd.read_csv(DADOS / "curvas" / "Curva_Potencia" / f"{arq}.csv")
    C = pd.read_csv(DADOS / "curvas" / "Curva_Ct" / f"{arq}.csv")
    return P, C


def interp_rho(tabela, rho):
    """Interpolação linear entre as duas colunas de densidade que envolvem rho."""
    cols = np.array([float(c) for c in tabela.columns[1:]])
    if not (cols.min() <= rho <= cols.max()):
        raise ValueError(f"densidade {rho:.3f} fora da faixa tabulada")
    j = min(max(np.searchsorted(cols, rho), 1), len(cols) - 1)
    r1, r2 = cols[j - 1], cols[j]
    q1, q2 = tabela.iloc[:, j].values, tabela.iloc[:, j + 1].values
    return tabela.WS.values, q1 + (rho - r1) / (r2 - r1) * (q2 - q1)


def weibull_setorial():
    """Frequência, A e k por setor de 30° (ERA5, 100 m), ajuste pelo método dos momentos."""
    out = []
    for s in ERA5.SECT.split(";"):
        n, m1, m2, _ = (float(v) for v in s.split(","))
        cv = np.sqrt(m2 - m1 ** 2) / m1
        k = brentq(lambda k: np.sqrt(gamma(1 + 2 / k) / gamma(1 + 1 / k) ** 2 - 1) - cv, 0.5, 10)
        out.append((n / ERA5.N, m1 / gamma(1 + 1 / k), k))
    return np.array(out)


def u100_gwa(lat, lon, p=2):
    """Velocidade a 100 m por inverso da distância (potência p) entre os pontos do GWA."""
    P = np.array([(a, b, u) for a, b, u, _ in GWA.GWA])
    d = np.hypot((P[:, 0] - lat) * 110.6, (P[:, 1] - lon) * 109.2)
    if d.min() < 0.05:
        return P[d.argmin(), 2]
    w = 1 / d ** p
    return (w * P[:, 2]).sum() / w.sum()


def densidade(z_abs):
    """Densidade média anual [kg/m3] na altitude z_abs [m], a partir das médias do ERA5."""
    T0 = ERA5.T2M + 273.15
    z0 = ERA5.ZGRID + 2
    T = T0 - 0.0065 * (z_abs - z0)
    p = ERA5.PSURF * 100 * (T / T0) ** (9.80665 / (287.05 * 0.0065))
    es = 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
    e = ERA5.RH / 100 * es
    return p / (287.05 * T) * (1 - 0.378 * e / p)
