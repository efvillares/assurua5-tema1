"""Resumo dos resultados finais e preenchimento do relatório LaTeX (marcadores @@NOME@@).

Uso: python resumo_final.py [caminho/para/relatorio.tex]
"""
import sys
import numpy as np
import pandas as pd
from comum import RES

R = pd.read_csv(RES / "resultados_final.csv")
L = pd.read_csv(RES / "layout_completo.csv")
S = pd.read_csv(RES / "perda_por_setor_A5.csv", index_col=0) if (RES / "perda_por_setor_A5.csv").exists() else None
P50 = {"A5-I": 216943.7, "A5-II": 248460.1, "A5-III": 205487.5, "A5-IV": 240725.8, "A5-V": 169381.3, "A5-VI": 179612.6}
POT = 243.6
f = lambda x, d=1: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
sg = lambda x, d=1: ("$+$" if x > 0 else "$-$") + f(abs(x), d)
FC = lambda E: 100 * E / (8.76 * POT)
a5 = (R.fase == "Assuruá 5").values
ex = R.fase.isin(["Assuruá 1–3", "Assuruá 4"]).values
A5 = R[a5]
Eb = L.loc[L.fase == "Assuruá 5", "E_bruta"].sum() / 1e3


def fb(b="autosimilar", mask=a5, lado="com"):
    return R.loc[mask, f"wbg_{b}_{lado}"].sum() / R.loc[mask, f"wg_{lado}"].sum()


def liquida(col="w_niayifar_com", b="autosimilar"):
    return R.loc[a5, col].sum() / 1e3 * fb(b)


def impacto(m="niayifar", b="autosimilar", com_blockage=True):
    tot_s = tot_c = 0; linhas = []
    for fase in ("Assuruá 1–3", "Assuruá 4"):
        mk = (R.fase == fase).values
        s = R.loc[mk, f"w_{m}_sem"].sum(); c = R.loc[mk, f"w_{m}_com"].sum()
        if com_blockage:
            s *= fb(b, mk, "sem"); c *= fb(b, mk, "com")
        linhas.append((fase, s, c)); tot_s += s; tot_c += c
    return linhas, tot_s, tot_c


rep = {"DATA": "dezembro de 2026"}
Ew = A5.w_niayifar_com.sum() / 1e3
El = liquida()
rep.update(EL=f(El), FCL=f(FC(El)), PERDATOT=f(100 * (1 - El / Eb)), WLOSS=f(100 * (1 - Ew / Eb)), BLOSS=f(100 * (Ew - El) / Eb, 2))
rep["TAB_LIQ"] = "\n".join([
    f"Vento livre (bruta) & {f(Eb)} & -- & {f(FC(Eb))}\\%\\\\",
    f"Somente esteira & {f(Ew)} & {f(100 * (1 - Ew / Eb))}\\% & {f(FC(Ew))}\\%\\\\",
    f"\\textbf{{Esteira e \\textit{{blockage}}}} & \\textbf{{{f(El)}}} & \\textbf{{{f(100 * (1 - El / Eb))}\\%}} & \\textbf{{{f(FC(El))}\\%}}\\\\"])
so = A5.w_so_A5.sum() / 1e3; semviz = A5.w_semviz_com.sum() / 1e3; livre = A5.livre.sum() / 1e3
rep.update(SOA5=f(so), INTERNA=f(100 * (1 - so / livre)), EXT14=f(100 * (so - semviz) / livre),
           VSVPP=f(100 * (semviz - Ew) / livre), VSVGWH=f(semviz - Ew))
if S is not None:
    rep.update(S90=f(S.loc[90, "perda_pct"]), S120=f(S.loc[120, "perda_pct"]))
# por parque
R["perda"] = 100 * (1 - R.w_niayifar_com / R.livre)
rows = []
for spe, g in R[a5].groupby("spe"):
    rows.append(f"{spe.replace('A5-', 'A5 ')} & {f(g.livre.sum() / 1e3)} & {f(g.w_niayifar_com.sum() / 1e3)} & "
                f"{f(100 * (1 - g.w_niayifar_com.sum() / g.livre.sum()))}\\% & {f(g.perda.max())}\\%\\\\")
rows.append(f"\\midrule\\textbf{{Total}} & \\textbf{{{f(livre)}}} & \\textbf{{{f(Ew)}}} & \\textbf{{{f(100 * (1 - Ew / livre))}\\%}} & --\\\\")
rep["TAB_PARQUE"] = "\n".join(rows)
rep.update(BLK10=f(100 * (1 - fb()), 2), BLK5=f(100 * (1 - R.loc[a5, "wbg5_autosimilar_com"].sum() / R.loc[a5, "wg5_com"].sum()), 2))
# modelos
mods = [("niayifar", "Niayifar, superposição linear (base)"), ("bastankhah", "Bastankhah, $k=0{,}04$"),
        ("noj", "Jensen, $k=0{,}075$"), ("turbopark", "TurbOPark"), ("niayifar_quad", "Niayifar, superposição quadrática"),
        ("TI07", "Niayifar, $I=7\\%$"), ("TI13", "Niayifar, $I=13\\%$")]
rows = []; perdas = {}; imps = {}
for m, rot in mods:
    e = R.loc[a5, f"w_{m}_com"].sum() / 1e3; p = 100 * (1 - e / livre)
    i = (R.loc[ex, f"w_{m}_sem"].sum() - R.loc[ex, f"w_{m}_com"].sum()) / 1e3
    perdas[m] = p; imps[m] = i
    rows.append(f"{rot} & {f(e)} & {f(p)}\\% & {f(i)}\\\\")
rows.append("\\midrule")
for b, rot in [("autosimilar", "Base + \\textit{blockage} auto-similar"), ("rankine", "Base + \\textit{blockage} de Rankine"), ("hibrido", "Base + \\textit{blockage} híbrido")]:
    e = liquida(b=b); _, s, c = impacto(b=b)
    rows.append(f"{rot} & {f(e)} & {f(100 * (1 - e / livre))}\\% & {f((s - c) / 1e3)}\\\\")
rep["TAB_MODELOS"] = "\n".join(rows)
tres = ["niayifar", "bastankhah", "noj"]
rep.update(WMIN=f(min(perdas[m] for m in tres + ["niayifar_quad"])), WMAX=f(perdas["turbopark"]),
           W3MIN=f(min(perdas[m] for m in tres)), W3MAX=f(max(perdas[m] for m in tres)),
           I3MIN=f(min(imps[m] for m in tres)), I3MAX=f(max(imps[m] for m in tres)),
           TPLOSS=f(perdas["turbopark"]), TPIMP=f(imps["turbopark"]), TI07=f(perdas["TI07"]), TI13=f(perdas["TI13"]))
binc = [100 * (1 - fb(b)) for b in ("autosimilar", "rankine", "hibrido")]
rep.update(BMIN=f(min(binc), 2), BMAX=f(max(binc), 2))
# P50
rows = []; difs = []
for spe, g in R[a5].groupby("spe"):
    el = g.w_niayifar_com.sum() / 1e3 * fb(); d = 100 * (P50[spe] / 1e3 / el - 1); difs.append(d)
    rows.append(f"{spe.replace('A5-', 'A5 ')} & {f(el)} & {f(P50[spe] / 1e3)} & {sg(d)}\\%\\\\")
p50t = sum(P50.values()) / 1e3
rows.append(f"\\midrule\\textbf{{Total}} & \\textbf{{{f(El)}}} & \\textbf{{{f(p50t)}}} & \\textbf{{{sg(100 * (p50t / El - 1))}\\%}}\\\\")
rep.update(TAB_P50="\n".join(rows), DIFP50=f(100 * (1 - p50t / El)), MINP50=sg(min(difs)), MAXP50=sg(max(difs)))
# variantes de recurso
_, s0, c0 = impacto()
var = [("Pontos do GWA (caso base)", Eb, El, (s0 - c0) / 1e3)]
for suf, rot in (("pixel", "Mapa do GWA por pixel"), ("cal", "Nível ajustado ao P50 (A4 e A5)")):
    eb = R.loc[a5, f"livre_{suf}"].sum() / 1e3; el = R.loc[a5, f"w_{suf}_com"].sum() / 1e3 * fb()
    s = R.loc[ex, f"w_{suf}_sem"].sum(); c = R.loc[ex, f"w_{suf}_com"].sum()
    var.append((rot, eb, el, (s - c) / 1e3))
rep["TAB_VAR"] = "\n".join(f"{r} & {f(a)} & {f(b)} & {f(c)}\\\\" for r, a, b, c in var)
rep.update(PIXEL_EB=f(var[1][1]), CAL_EB=f(var[2][1]), CAL_EB_PCT=sg(100 * (var[2][1] / Eb - 1)) + "\\%")
# impacto
linhas, s, c = impacto()
rows = [f"{fa} & {f(a / 1e3)} & {f(b / 1e3)} & {f(a - b, 0)} & {f(100 * (a - b) / a, 2)}\\%\\\\" for fa, a, b in linhas]
rows.append(f"\\midrule\\textbf{{Fases 1 a 4}} & \\textbf{{{f(s / 1e3)}}} & \\textbf{{{f(c / 1e3)}}} & \\textbf{{{f(s - c, 0)}}} & \\textbf{{{f(100 * (s - c) / s, 2)}\\%}}\\\\")
rep.update(TAB_IMP="\n".join(rows), IMP=f((s - c) / 1e3), IMPPCT=f(100 * (s - c) / s, 2))
R["imp"] = 100 * (R.w_niayifar_sem - R.w_niayifar_com) / R.w_niayifar_sem
rep["N1PCT"] = str(int((R.loc[ex, "imp"] > 1).sum()))
pos = {"CU1": "cerca de 2 km a oeste de A5 V e do grupo sul de A5 VI", "A4-I": "a oeste de A5 IV", "A4-II": "a oeste de A5 IV",
       "LA5": "a oeste do grupo sul de A5", "II": "a oeste do grupo sul de A5", "LA1": "a oeste do grupo sul de A5"}
nomes = {"CU1": "Curral de Pedras I", "A4-I": "Assuruá 4 I", "A4-II": "Assuruá 4 II", "LA5": "Laranjeiras V", "II": "Assuruá II", "LA1": "Laranjeiras I"}
g = R[ex].groupby("spe").apply(lambda x: pd.Series({"d": x.w_niayifar_sem.sum() - x.w_niayifar_com.sum(), "p": 100 * (x.w_niayifar_sem.sum() - x.w_niayifar_com.sum()) / x.w_niayifar_sem.sum()}))
g = g.sort_values("p", ascending=False).head(5)
rep["TAB_CENTRAL"] = "\n".join(f"{nomes.get(k, k)} & {pos.get(k, 'a jusante de A5')} & {f(r.d, 0)} & {f(r.p)}\\%\\\\" for k, r in g.iterrows())
# faixas
ebs = [var[1][1], var[2][1], Eb]
els = [liquida(col=f"w_{m}_com") for m in ("niayifar", "bastankhah", "noj", "turbopark", "niayifar_quad", "TI07", "TI13")] + [var[1][2], var[2][2]]
ims = [imps[m] for m in imps] + [var[1][3], var[2][3]]
rep["FAIXA_EB"] = f"{f(min(ebs))} a {f(max(ebs))} GWh/ano (variantes do recurso); $\\pm5\\%$ para $\\pm5\\%$ na velocidade"
els_sem_tp = [e for e, m in zip(els, ("niayifar", "bastankhah", "noj", "turbopark", "niayifar_quad", "TI07", "TI13", "px", "cal")) if m != "turbopark"]
rep["FAIXA_EL"] = f"{f(min(els_sem_tp))} a {f(max(els_sem_tp))} GWh/ano (modelos, turbulência e recurso); {f(els[3])} GWh/ano com o TurbOPark"
ims_sem_tp = [imps[m] for m in imps if m != "turbopark"] + [var[1][3], var[2][3]]
rep["FAIXA_IMP"] = f"{f(min(ims_sem_tp))} a {f(max(ims_sem_tp))} GWh/ano; {f(imps['turbopark'])} GWh/ano com o TurbOPark"

for k, v in rep.items():
    if "\n" not in v:
        print(f"{k}: {v}")
if len(sys.argv) > 1:
    p = sys.argv[1]; t = open(p, encoding="utf-8").read()
    for k, v in rep.items():
        t = t.replace(f"@@{k}@@", v)
    falt = sorted(set(__import__("re").findall(r"@@(\w+)@@", t)))
    open(p, "w", encoding="utf-8").write(t)
    print("marcadores não preenchidos:", falt)
