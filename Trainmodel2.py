# train.py
"""
Treinamento do modelo e salvamento do artefato.
Este script lê parquet do S3, faz limpeza, feature engineering,
treina RandomForestRegressor e salva o artefato contendo:
  - model
  - encoders
  - feature_names (ordem exata das features)

OBS: Força AWS region = us-east-2 para evitar warnings como:
  "falling back to us-east-1"
"""

import os
import logging
import joblib
import numpy as np
import pandas as pd
import boto3

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# -------- CONFIGURAÇÕES --------
# Força a região correta (corrige o warning que você viu).
# Se quiser sobrescrever a região por variável de ambiente, defina AWS_DEFAULT_REGION antes de executar.
AWS_REGION = os.environ.get("AWS_DEFAULT_REGION") or "us-east-2"
os.environ["AWS_DEFAULT_REGION"] = AWS_REGION
os.environ["AWS_REGION"] = AWS_REGION

# Também ajuda criar uma sessão boto3 com a região correta
try:
    boto3.setup_default_session(region_name=AWS_REGION)
except Exception:
    # Não é crítico se essa chamada falhar; manterá as variáveis de ambiente que definimos acima.
    pass

# S3 path com os dados refinados
DATA_PATH = "s3://fiappostecdesafiofinal/"

# Onde salvar o artefato
ARTIFACT_DIR = "modelos"
ARTIFACT_PATH = os.path.join(ARTIFACT_DIR, "modelo.pkl")

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("train")

# -------- Funções --------
def load_data():
    """
    Lê parquet do S3. Tenta passar storage_options (região).
    Se falhar por versão de pandas/pyarrow, tenta sem storage_options.
    """
    logger.info("Lendo parquet do S3 em %s (região=%s)...", DATA_PATH, AWS_REGION)

    storage_options = {"region_name": AWS_REGION}
    try:
        # tenta com storage_options (pandas >= 1.2 / fsspec compatível)
        df = pd.read_parquet(
            DATA_PATH,
            engine="pyarrow",
            dtype_backend="numpy_nullable",
            storage_options=storage_options
        )
    except TypeError:
        # fallback: versão antiga de pandas/pyarrow que não aceita storage_options
        logger.warning("read_parquet não aceitou storage_options — tentando sem storage_options")
        df = pd.read_parquet(
            DATA_PATH,
            engine="pyarrow",
            dtype_backend="numpy_nullable"
        )
    except Exception as e:
        logger.exception("Erro ao ler parquet do S3: %s", e)
        msg = str(e)
        if "Unable to locate credentials" in msg or "NoCredentialsError" in msg:
            raise RuntimeError(
                "Credenciais AWS não encontradas. Configure 'aws configure' ou variáveis de ambiente AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY."
            ) from e
        raise

    logger.info("Shape original lido: %s", getattr(df, "shape", None))
    return df

def clean_and_prepare(df):
    """
    Normaliza nomes de colunas, renomeia para padrão esperado, e faz limpeza dos campos numéricos.
    Retorna df com colunas padronizadas.
    """
    logger.info("Iniciando limpeza e normalização de colunas...")
    # Normalizar nomes: remover espaços e pontos
    df.columns = [str(c).strip().replace(".", "").replace(" ", "_") for c in df.columns]

    # Mapear colunas por palavras-chave
    col_map = {}
    for c in df.columns:
        low = c.lower()
        if "cod" in low:
            col_map[c] = "Codigo"
        elif "acao" in low or "ação" in low:
            col_map[c] = "Acao"
        elif "tipo" in low:
            col_map[c] = "Tipo"
        elif "qtde" in low or "quantidade" in low:
            col_map[c] = "Qtd_Teorica"
        elif "part" in low:
            col_map[c] = "Part_percent"
    df = df.rename(columns=col_map)

    expected = ["Codigo", "Acao", "Tipo", "Qtd_Teorica", "Part_percent"]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise RuntimeError(f"Colunas esperadas ausentes: {missing}. Colunas disponíveis: {list(df.columns)}")

    # Limpar Qtd_Teorica: remover qualquer caracter não dígito e converter para numérico
    df["Qtd_Teorica"] = df["Qtd_Teorica"].astype(str).fillna("")
    df["Qtd_Teorica"] = df["Qtd_Teorica"].str.replace(r"[^\d]", "", regex=True)
    df["Qtd_Teorica"] = pd.to_numeric(df["Qtd_Teorica"], errors="coerce")

    # Limpar Part_percent: trocar vírgula por ponto, remover '%' e converter float
    df["Part_percent"] = df["Part_percent"].astype(str).str.replace(",", ".", regex=False).str.replace("%", "", regex=False).str.strip()
    df["Part_percent"] = pd.to_numeric(df["Part_percent"], errors="coerce")

    # Drop de nulos nas colunas essenciais
    before = df.shape[0]
    df = df.dropna(subset=["Qtd_Teorica", "Part_percent"]).reset_index(drop=True)
    after = df.shape[0]
    logger.info("Linhas antes/after limpeza: %d -> %d", before, after)
    logger.info("Shape após limpeza: %s", df.shape)
    return df

def feature_engineering(df):
    """
    Cria features numéricas e codifica categorias. Retorna X, y e encoders.
    """
    logger.info("Criando features...")

    X = pd.DataFrame()
    # Mantemos a quantidade bruta e a transformação log1p (poderá ser ajustado)
    X["Qtd_Teorica"] = df["Qtd_Teorica"].astype(float)
    X["Qtde_log1p"] = np.log1p(X["Qtd_Teorica"])

    # Ordinal encoding para Codigo e Tipo
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    cat_cols = df[["Codigo", "Tipo"]].fillna("NA").astype(str)
    enc_arr = enc.fit_transform(cat_cols)
    X["Codigo_enc"] = enc_arr[:, 0]
    X["Tipo_enc"] = enc_arr[:, 1]

    y = df["Part_percent"].astype(float)

    encoders = {
        "ord_enc": enc,
        "cat_columns": ["Codigo", "Tipo"]
    }
    logger.info("Features criadas: %s", list(X.columns))
    return X, y, encoders

def train_and_save(X, y, encoders):
    """
    Treina RandomForest, imprime métricas, salva modelo + encoders + feature_names.
    """
    logger.info("Iniciando treino...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    mae = mean_absolute_error(y_test, y_pred)
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test, y_pred)

    logger.info("Avaliação do modelo:")
    logger.info("MAE: %.6f", mae)
    logger.info("MSE: %.6f", mse)
    logger.info("RMSE: %.6f", rmse)
    logger.info("R2: %.6f", r2)

    # imprimir importância das features (útil para diagnóstico)
    fi = getattr(model, "feature_importances_", None)
    if fi is not None:
        fi_map = dict(zip(X.columns, fi))
        logger.info("Feature importances: %s", fi_map)

    # salvar o artefato com ordem de features para evitar mismatch na inferência
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    artifact = {
        "model": model,
        "encoders": encoders,
        "feature_names": list(X.columns),  # ordem exata das colunas esperadas pelo modelo
        "training_stats": {
            "n_train": int(X_train.shape[0]),
            "n_test": int(X_test.shape[0]),
            "mae": float(mae),
            "mse": float(mse),
            "rmse": float(rmse),
            "r2": float(r2)
        }
    }
    joblib.dump(artifact, ARTIFACT_PATH)
    logger.info("Modelo salvo em: %s", ARTIFACT_PATH)

# -------- Execução principal --------
if __name__ == "__main__":
    logger.info("Região AWS forçada para: %s", AWS_REGION)
    try:
        df = load_data()
        df = clean_and_prepare(df)
        X, y, encoders = feature_engineering(df)
        train_and_save(X, y, encoders)
        logger.info("Treinamento finalizado com sucesso.")
    except Exception as e:
        logger.exception("Erro durante o processo de treinamento: %s", e)
        raise
