import os
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import numpy as np

# ----------------------------
# 1. Carregar os dados refinados
# ----------------------------

import pandas as pd

# Caminho no S3 refinado
DATA_PATH = "s3://refinedfiapfinal/refined/"

# Lê todos os Parquet (mesmo dentro das subpastas de partição)
df = pd.read_parquet(
    "s3://refinedfiapfinal/refined/",
    engine="pyarrow",
    dtype_backend="numpy_nullable"
)




print(f"✅ Dados carregados: {df.shape[0]} linhas, {df.shape[1]} colunas")
print(df.head())


# ----------------------------
# 2. Seleção e limpeza das features
# ----------------------------

# Supondo que as colunas do parquet incluam pelo menos:
# 'PREABE' (abertura), 'PREMAX' (máximo), 'PREMIN' (mínimo), 'VOLTOT' (volume),
# 'PREULT' (fechamento) -> alvo
colunas_utilizadas = ['Somada_Quantidade', 'Numde_Ações', 'MeddePart', 'Part_%_', 'Qtd_Teorica']

df = df[colunas_utilizadas].dropna()

X = df[["Somada_Quantidade", "Numde_Ações", "MeddePart%"]]
y = df["Part_%_"]

# ----------------------------
# 3. Divisão treino/teste
# ----------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# ----------------------------
# 4. Treinamento do modelo
# ----------------------------
modelo = RandomForestRegressor(
    n_estimators=200,
    random_state=42,
    n_jobs=-1
)

modelo.fit(X_train, y_train)

# ----------------------------
# 5. Avaliação
# ----------------------------
y_pred = modelo.predict(X_test)

mae = mean_absolute_error(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
r2 = r2_score(y_test, y_pred)

print("📊 Métricas de Avaliação do Modelo:")
print(f"MAE:  {mae:.2f}")
print(f"RMSE: {rmse:.2f}")
print(f"R²:   {r2:.2f}")

# ----------------------------
# 6. Salvar modelo treinado
# ----------------------------
os.makedirs("modelos", exist_ok=True)
joblib.dump(modelo, "modelos/modelo.pkl")

print("✅ Modelo salvo em 'modelos/modelo.pkl'")
