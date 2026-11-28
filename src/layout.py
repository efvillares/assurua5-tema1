"""Monta o layout das 240 turbinas (EPE para A4/A5, SIGEL para A1-A3) e calcula vento e densidade por turbina."""
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol
from pyproj import Transformer
from comum import DADOS, RES, ALPHA, u100_gwa, densidade

E = DADOS / "entradas"
# Assuruá 4 e 5: nota técnica EPE-DEE-RE-088/2024 (UTM 23S, SIRGAS 2000)
rows = []
for l in (E / "epe_a4_a5_coordenadas.txt").read_text().replace("\n", ";").split(";"):
    if l.strip():
        tid, g, e, n, _ = l.split()
        rows.append((tid, int(g), float(e), float(n)))
a = pd.DataFrame(rows, columns=["id", "grupo", "x", "y"])
a["fase"] = a.id.str[:2].map({"A4": "Assuruá 4", "A5": "Assuruá 5"})
a["spe"] = a.id.str.rsplit("-", n=1).str[0]


def cubo(r):
    if r.fase == "Assuruá 4":
        return 100 if r.spe == "A4-I" else 120
    if r.spe == "A5-V" or (r.spe == "A5-VI" and r.grupo == 2):
        return 125
    return 101


a["hub"] = a.apply(cubo, axis=1)
a["modelo"] = a.fase.map({"Assuruá 4": "RD150", "Assuruá 5": "RD158"})
a["lon"], a["lat"] = Transformer.from_crs(31983, 4326, always_xy=True).transform(a.x.values, a.y.values)

# Assuruá 1-3: SIGEL (lon/lat codificados como deslocamentos de 1e-5 grau)
r = [l.split(",") for l in (E / "sigel_a1_a3.txt").read_text().replace("\n", ";").split(";") if l.strip()]
o = pd.DataFrame(r, columns=["spe", "dx", "dy"])
o["lon"] = o.dx.astype(float) / 1e5 - 42.6
o["lat"] = o.dy.astype(float) / 1e5 - 11.0
o["x"], o["y"] = Transformer.from_crs(4674, 31983, always_xy=True).transform(o.lon.values, o.lat.values)
o["modelo"] = o.spe.map(lambda s: "RD97" if s in ("II", "IV", "V", "VII") else "RD116")
o["hub"] = o.modelo.map({"RD97": 78, "RD116": 90})
o["fase"] = "Assuruá 1–3"
o["id"] = [f"{s}-{i + 1:02d}" for s, i in zip(o.spe, o.groupby("spe").cumcount())]

cols = ["id", "fase", "spe", "modelo", "hub", "x", "y", "lon", "lat"]
L = pd.concat([o[cols], a[cols]], ignore_index=True)
L = L.merge(pd.read_csv(E / "elevacao_terreno.csv"), on="id")
L["u100_gwa"] = [u100_gwa(la, lo) for la, lo in zip(L.lat, L.lon)]
L["u_hub"] = L.u100_gwa * (L.hub / 100) ** ALPHA
L["z_cubo"] = L.z_terreno + L.hub
L["rho"] = densidade(L.z_cubo)
RES.mkdir(exist_ok=True)


def amostra_gwa(lon, lat):
    """Velocidade do GWA (50, 100 e 150 m) no pixel de 250 m de cada posição (pixel mais próximo dentro do recorte)."""
    out = {}
    for h in (50, 100, 150):
        with rasterio.open(E / "gwa_raster" / f"area_1_wind-speed_{h}m.tif") as s:
            a = s.read(1)
            r, c = rowcol(s.transform, lon, lat)
            r = np.clip(np.asarray(r), 0, a.shape[0] - 1); c = np.clip(np.asarray(c), 0, a.shape[1] - 1)
            out[h] = a[r, c]
    return out


g = amostra_gwa(L.lon.values, L.lat.values)
L["g50"], L["g100"], L["g150"] = g[50], g[100], g[150]
L.to_csv(RES / "layout_completo.csv", index=False)

# Vizinhos externos: Ventos de São Vitor (SIGEL), 6,2 MW e D = 170 m
v = [l.split(",") for l in (E / "sigel_ventos_sao_vitor.txt").read_text().replace("\n", ";").split(";")
     if l.strip() and not l.startswith("#")]
V = pd.DataFrame(v, columns=["central", "hub", "dx", "dy"])
V["lon"] = V.dx.astype(float) / 1e5 - 42.6
V["lat"] = V.dy.astype(float) / 1e5 - 11.0
V["x"], V["y"] = Transformer.from_crs(4674, 31983, always_xy=True).transform(V.lon.values, V.lat.values)
V["hub"] = V.hub.astype(int)
V["id"] = [f"VSV{c}-{i + 1:02d}" for c, i in zip(V.central, V.groupby("central").cumcount())]
V["fase"] = "Ventos de São Vitor"; V["spe"] = "VSV" + V.central; V["modelo"] = "VSV170"
V["u100_gwa"] = [u100_gwa(la, lo) for la, lo in zip(V.lat, V.lon)]
V["z_terreno"] = 850.0  # elevação típica do platô (sem dado por turbina)
V["rho"] = densidade(V.z_terreno + V.hub)
V[["id", "fase", "spe", "modelo", "hub", "x", "y", "lon", "lat", "u100_gwa", "z_terreno", "rho"]].to_csv(RES / "layout_vizinhos.csv", index=False)
print("vizinhos:", len(V))
print(L.groupby(["fase", "modelo", "hub"]).size().to_string())
