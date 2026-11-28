"""Modelo do complexo no PyWake: turbinas, site (recurso por turbina) e modelos de esteira e blockage."""
import numpy as np
import pandas as pd
import xarray as xr
from py_wake.site import XRSite
from py_wake.site.shear import PowerShear
from py_wake.wind_turbines import WindTurbine, WindTurbines
from py_wake.wind_turbines.power_ct_functions import PowerCtTabular
from py_wake.deficit_models.gaussian import NiayifarGaussianDeficit
from py_wake.deficit_models import SelfSimilarityDeficit2020
from py_wake.deficit_models.no_wake import NoWakeDeficit
from py_wake.superposition_models import LinearSum
from py_wake.turbulence_models import CrespoHernandez
from py_wake.wind_farm_models import PropagateDownwind, All2AllIterative
from comum import RES, ALPHA, TI_BASE, ERA5, MODELOS, curvas, interp_rho, weibull_setorial

L = pd.read_csv(RES / "layout_completo.csv")
L["tipo_key"] = L.modelo + "_" + L.hub.astype(str)
CHAVES = sorted(L.tipo_key.unique())
L["tipo"] = L.tipo_key.map({k: i for i, k in enumerate(CHAVES)})


def turbinas():
    """Uma turbina por combinação modelo-altura, com curvas na densidade média do grupo."""
    lst = []
    for k in CHAVES:
        m, h = k.split("_")
        rho = L.loc[L.tipo_key == k, "rho"].mean()
        ws, p = interp_rho(curvas(m)[0], rho)
        _, ct = interp_rho(curvas(m)[1], rho)
        lst.append(WindTurbine(name=k, diameter=MODELOS[m][1], hub_height=float(h),
                               powerCtFunction=PowerCtTabular(ws, p, "kW", ct, ws_cutin=None, ws_cutout=None, method="linear")))
    return WindTurbines.from_WindTurbine_lst(lst)


WT = turbinas()
SW = weibull_setorial()
WD_SET = np.arange(0, 360, 30)
WS = np.arange(0, 30.01, 0.5)


def site(Ls, ti=TI_BASE, speedup=True):
    data = {"Sector_frequency": ("wd", SW[:, 0]), "Weibull_A": ("wd", SW[:, 1]),
            "Weibull_k": ("wd", SW[:, 2]), "TI": ti}
    coords = {"wd": WD_SET}
    if speedup:
        data["Speedup"] = ("i", (Ls.u100_gwa / ERA5.U100).values)
        coords["i"] = np.arange(len(Ls))
    return XRSite(xr.Dataset(data, coords=coords), shear=PowerShear(h_ref=100, alpha=ALPHA), interp_method="nearest")


def modelo(s, tipo):
    est = dict(wake_deficitModel=NiayifarGaussianDeficit(use_effective_ti=True), superpositionModel=LinearSum(),
               turbulenceModel=CrespoHernandez())
    if tipo == "livre":
        return PropagateDownwind(s, WT, wake_deficitModel=NoWakeDeficit())
    if tipo == "esteira":
        return PropagateDownwind(s, WT, **est)
    if tipo == "esteira+blockage":
        return All2AllIterative(s, WT, blockage_deficitModel=SelfSimilarityDeficit2020(), **est)
    raise ValueError(tipo)


def simula(Ls, tipo, passo_wd=2, ws=WS, ti=TI_BASE, **kw):
    """kw é repassado ao PyWake (ex.: wd_chunks=12 para reduzir o uso de memória)."""
    m = modelo(site(Ls, ti), tipo)
    return m(Ls.x.values, Ls.y.values, type=Ls.tipo.values, wd=np.arange(0, 360, passo_wd), ws=ws, **kw)


def aep(Ls, tipo, **kw):
    """Energia anual por turbina [MWh/ano]."""
    return simula(Ls, tipo, **kw).aep(normalize_probabilities=False).sum(["wd", "ws"]).values * 1e3
