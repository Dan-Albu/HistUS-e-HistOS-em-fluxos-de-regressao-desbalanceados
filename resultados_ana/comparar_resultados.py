
import pandas as pd
import numpy as np
from pathlib import Path

# Localização dos arquivos
raiz = Path(__file__).resolve().parent.parent

daniel = pd.read_csv(raiz / "resultados/execucoes.csv")
ana = pd.read_csv(raiz / "resultados_ana/execucoes.csv")

# Identificação das configurações experimentais
chaves = [
    "base", "aprendiz", "metodo",
    "beta", "alpha", "reps", "semente"
]

# Correspondência entre as execuções
m = daniel.merge(
    ana,
    on=chaves,
    suffixes=("_daniel", "_ana"),
    how="outer",
    indicator=True,
    validate="one_to_one"
)

print("\n=== CORRESPONDÊNCIA EXPERIMENTAL ===")
print(m["_merge"].value_counts())

# Comparação das métricas
metricas = [
    "rmse", "rmse_phi",
    "sera_bruta", "sera_propria"
]

print("\n=== DIFERENÇAS ABSOLUTAS MÁXIMAS ===")

for c in metricas:
    diferenca = (
        m[c + "_daniel"] - m[c + "_ana"]
    ).abs()
    print(f"{c}: {diferenca.max():.12e}")

# Diferença relativa da SERA bruta
dif_abs = (
    m["sera_bruta_daniel"] -
    m["sera_bruta_ana"]
).abs()

dif_rel = (
    100 * dif_abs /
    m["sera_bruta_daniel"].abs().replace(0, np.nan)
)

print("\n=== SERA BRUTA ===")
print(f"Diferença relativa máxima: {dif_rel.max():.12e}%")

# Comparação das contagens
print("\n=== DIFERENÇAS NAS CONTAGENS ===")

for c in ["passos", "n", "n_teste", "n_raros_teste"]:
    diferenca = (
        m[c + "_daniel"] - m[c + "_ana"]
    ).abs()
    print(f"{c}: {diferenca.max()}")

# Verificação de valores ausentes
print("\n=== VALORES AUSENTES ===")

print(pd.DataFrame({
    "Daniel": daniel.isna().sum(),
    "Ana": ana.isna().sum()
}))

print("\nComparação concluída.")
