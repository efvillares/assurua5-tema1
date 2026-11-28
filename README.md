# Geração bruta e líquida do Assuruá 5 — PME3562 (Tema 1, Serena Energia)

Grupo 1, Tema 1 — Escola Politécnica da USP, PME3562 Engenharia de Energia Eólica.

Rotinas de cálculo, dados de entrada e resultados do estudo de geração bruta, geração após esteira e
*blockage* de Assuruá 5 e do impacto da expansão sobre as fases Assuruá 1 a 4.

## Resultados finais (caso base: complexo de Assuruá + Ventos de São Vitor)

| Grandeza | Valor |
|---|---|
| Geração bruta de Assuruá 5 | 1.360,0 GWh/ano (FC 63,7%) |
| Geração após esteira | 1.306,2 GWh/ano (perda 4,0%) |
| Geração após esteira e *blockage* | 1.305,5 GWh/ano (FC 61,2%) |
| Energia perdida pelas fases 1 a 4 | 13,9 GWh/ano (0,44%) |

Esteira: Niayifar e Porté-Agel (superposição linear, I = 10%); blockage: auto-similar. As faixas das
sensibilidades (modelos, turbulência e recurso) estão no relatório final e em `resultados/resultados_final.csv`.

## Estrutura

```
dados/
  curvas/Curva_Potencia, Curva_Ct   curvas fornecidas pela Serena (potência em kW, Ct adimensional)
  entradas/
    epe_a4_a5_coordenadas.txt        coordenadas UTM 23S (SIRGAS 2000) de A4 e A5, nota técnica EPE-DEE-RE-088/2024
    sigel_a1_a3.txt                  turbinas de A1–A3 do SIGEL/ANEEL (central, (lon+42,6)·1e5, (lat+11)·1e5)
    elevacao_terreno.csv             elevação do terreno por turbina (Open-Meteo Elevation API, DEM Copernicus 90 m)
    era5_estatisticas.py             estatísticas ERA5 2015–2024 a 100 m (Open-Meteo, models=era5), ponto (-11,06; -42,63)
    gwa_pontos.py                    7 pontos do Global Wind Atlas 4.0 (100 m) e perfil vertical 50/100/150 m
    gwa_raster/                      mapas de velocidade média do GWA 4.0 (250 m) a 50, 100 e 150 m
    era5_mensal.py                   ERA5 por mês (setores, temperatura, pressão, umidade) e médias anuais 1995-2024
    sigel_ventos_sao_vitor.txt       turbinas de Ventos de São Vitor (SIGEL)
src/
  comum.py            constantes, leitura das curvas, interpolação por densidade, Weibull setorial, densidade do ar
  layout.py           monta o layout das 240 turbinas e calcula vento e densidade por turbina
  bruta.py            geração bruta por turbina e sensibilidade ao nível de vento
  modelo_pywake.py    turbinas, site e modelos de esteira (Niayifar) e blockage (auto-similar) no PyWake
  simulacoes.py       executa os cenários (livre, esteira com/sem A5, A5 isolado, blockage, turbulência)
  perda_setor.py      perda por esteira de A5 por setor de direção
  mapa_escoamento.py  mapas de escoamento ilustrativos
  figuras.py          figuras do relatório
  resumo.py           tabelas-resumo da entrega parcial
  final.py            cenários da entrega final (vizinhos, modelos alternativos, turbulência, variantes do recurso)
  sensibilidade_bruta.py  geração mensal, densidade sazonal, cisalhamento, interpolação e longo prazo
  figuras_final.py    figuras do relatório final
  resumo_final.py     resumo final e preenchimento do LaTeX
resultados/           layout_completo.csv, resultados.csv (MWh/ano por turbina e cenário), tabelas auxiliares
figuras/              figuras geradas
```

## Como executar

```bash
pip install -r requirements.txt
cd src
python layout.py          # resultados/layout_completo.csv
python bruta.py           # geração bruta e sensibilidade
python simulacoes.py      # cenários PyWake (~20 min; use --rapido para pular o blockage)
python perda_setor.py
python figuras.py
python mapa_escoamento.py
python resumo.py
# entrega final
python final.py               # ~45 min
python sensibilidade_bruta.py
python perda_setor.py
python figuras_final.py
python mapa_escoamento.py
python resumo_final.py
```

## Colunas de `resultados/resultados.csv` (MWh/ano por turbina)

- `E_bruta`: geração bruta (cálculo direto); `livre`: vento livre no PyWake
- `w_com`, `w_sem`: somente esteira, complexo com e sem Assuruá 5 (direções a cada 2°, velocidades a cada 0,5 m/s)
- `w_so_A5`: Assuruá 5 isolado, somente esteira
- `w_com_TI0.07`, `w_sem_TI0.07`, `w_com_TI0.13`, `w_sem_TI0.13`: sensibilidade à turbulência ambiente
- `w_com_g`, `w_sem_g`, `wb_com_g`, `wb_sem_g`: somente esteira e esteira + blockage na grade de 10° e 1 m/s.
  A geração com blockage é `w_com × wb_com_g / w_com_g`.

## Fontes

- Serena Energia, *Temas para Elaboração de Trabalho Semestral – PME3562*, 2026, e curvas do Tema 1.
- EPE, Nota técnica EPE-DEE-RE-088/2024-r0 (Assuruá 4 I a 4 VI e 5 I a 5 VI).
- ANEEL, SIGEL – camada Aerogeradores.
- Copernicus C3S, ERA5 (via Open-Meteo Historical Weather API).
- DTU / Banco Mundial, Global Wind Atlas 4.0.
- DTU, PyWake.
