"""Modelo do complexo no PyWake: turbinas, site (recurso por turbina) e modelos de esteira e blockage."""
import numpy as np
import pandas as pd
import xarray as xr
from py_wake.site import XRSite
from py_wake.site.shear import PowerShear
from py_wake.wind_turbines import WindTurbine, WindTurbines
from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
from py_wake.wind_turbines.generic_wind_turbines import GenericWindTurbine
from py_wake.deficit_models.gaussian import NiayifarGaussianDeficit, BastankhahGaussianDeficit, TurboGaussianDeficit
from py_wake.deficit_models.noj import NOJDeficit
from py_wake.deficit_models import SelfSimilarityDeficit2020, RankineHalfBody, HybridInduction
from py_wake.deficit_models.no_wake import NoWakeDeficit
from py_wake.superposition_models import LinearSum, SquaredSum
from py_wake.turbulence_models import CrespoHernandez
from py_wake.wind_farm_models import PropagateDownwind, All2AllIterative
from comum import RES, ALPHA, TI_BASE, ERA5, MODELOS, curvas, interp_rho, weibull_setorial

L = pd.read_csv(RES / "layout_completo.csv")
VIZ = pd.read_csv(RES / "layout_vizinhos.csv") if (RES / "layout_vizinhos.csv").exists() else None
L["tipo_key"] = L.modelo + "_" + L.hub.astype(str)
CHAVES = sorted(L.tipo_key.unique())
CHAVES_VIZ = sorted((VIZ.modelo + "_" + VIZ.hub.astype(str)).unique()) if VIZ is not None else []
TIPO = {k: i for i, k in enumerate(CHAVES + CHAVES_VIZ)}
L["tipo"] = L.tipo_key.map(TIPO)
if VIZ is not None:
    VIZ["tipo_key"] = VIZ.modelo + "_" + VIZ.hub.astype(str)
    VIZ["tipo"] = VIZ.tipo_key.map(TIPO)


def turbinas():
    """Uma turbina por combinação modelo-altura, com curvas na densidade média do grupo.
    Os vizinhos (sem curvas fornecidas) usam a turbina genérica do PyWake com 6,2 MW e D = 170 m."""
    lst = []
    for k in CHAVES:
        m, h = k.split("_")
        rho = L.loc[L.tipo_key == k, "rho"].mean()
        ws, p = interp_rho(curvas(m)[0], rho)
        _, ct = interp_rho(curvas(m)[1], rho)
        lst.append(WindTurbine(name=k, diameter=MODELOS[m][1], hub_height=float(h),
                               powerCtFunction=PowerCtTabular(ws, p, "kW", ct, ws_cutin=None, ws_cutout=None, method="linear")))
    for k in CHAVES_VIZ:
        h = float(k.split("_")[1])
        lst.append(GenericWindTurbine(k, diameter=170, hub_height=h, power_norm=6200,
                                      air_density=float(VIZ.rho.mean()), ws_cutin=3, ws_cutout=25))
    return WindTurbines.from_WindTurbine_lst(lst)


WT = turbinas()
SW = weibull_setorial()
WD_SET = np.arange(0, 360, 30)
WS = np.arange(0, 30.01, 0.5)


def com_vizinhos(Ls):
    """Acrescenta Ventos de São Vitor ao conjunto de turbinas."""
    return pd.concat([Ls, VIZ[Ls.columns.intersection(VIZ.columns)]], ignore_index=True)


def site(Ls, ti=TI_BASE, speedup=True, col_u="u100_gwa", sw=None):
    sw = SW if sw is None else sw
    data = {"Sector_frequency": ("wd", sw[:, 0]), "Weibull_A": ("wd", sw[:, 1]),
            "Weibull_k": ("wd", sw[:, 2]), "TI": ti}
    coords = {"wd": WD_SET}
    if speedup:
        u = Ls[col_u].fillna(Ls["u100_gwa"]) if col_u in Ls else Ls["u100_gwa"]
        data["Speedup"] = ("i", (u / ERA5.U100).values)
        coords["i"] = np.arange(len(Ls))
    return XRSite(xr.Dataset(data, coords=coords), shear=PowerShear(h_ref=100, alpha=ALPHA), interp_method="nearest")


ESTEIRA = {
    "niayifar": lambda: NiayifarGaussianDeficit(use_effective_ti=True),
    "bastankhah": lambda: BastankhahGaussianDeficit(k=0.04),
    "turbopark": lambda: TurboGaussianDeficit(),
    "noj": lambda: NOJDeficit(k=0.075),
}
SOBREP = {"linear": LinearSum, "quadratica": SquaredSum}
BLOCKAGE = {"autosimilar": SelfSimilarityDeficit2020, "rankine": RankineHalfBody, "hibrido": HybridInduction}


def modelo(s, tipo, esteira="niayifar", sobreposicao="linear", blockage="autosimilar"):
    est = dict(wake_deficitModel=ESTEIRA[esteira](), superpositionModel=SOBREP[sobreposicao](),
               turbulenceModel=CrespoHernandez())
    if tipo == "livre":
        return PropagateDownwind(s, WT, wake_deficitModel=NoWakeDeficit())
    if tipo == "esteira":
        return PropagateDownwind(s, WT, **est)
    if tipo == "esteira+blockage":
        return All2AllIterative(s, WT, blockage_deficitModel=BLOCKAGE[blockage](), **est)
    raise ValueError(tipo)


def simula(Ls, tipo, passo_wd=2, ws=WS, ti=TI_BASE, col_u="u100_gwa", sw=None, opcoes=None, **kw):
    """opcoes: esteira, sobreposicao, blockage. kw vai para o PyWake (ex.: wd_chunks=12 reduz a memória)."""
    m = modelo(site(Ls, ti, col_u=col_u, sw=sw), tipo, **(opcoes or {}))
    kw.setdefault("wd_chunks", max(1, int(360 / passo_wd) // 6))  # limita o uso de memória
    return m(Ls.x.values, Ls.y.values, type=Ls.tipo.values, wd=np.arange(0, 360, passo_wd), ws=ws, **kw)


def aep(Ls, tipo, **kw):
    """Energia anual por turbina [MWh/ano]."""
    return simula(Ls, tipo, **kw).aep(normalize_probabilities=False).sum(["wd", "ws"]).values * 1e3
