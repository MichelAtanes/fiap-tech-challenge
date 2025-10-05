# predict.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pandas as pd
import numpy as np
import joblib
import re

# Caminho do modelo treinado
ARTIFACT_PATH = "modelos/modelo.pkl"

# Carregar artefato
artifact = joblib.load(ARTIFACT_PATH)
model = artifact["model"]
encoders = artifact["encoders"]
ord_enc = encoders["ord_enc"]
cat_columns = encoders["cat_columns"]

# Inicializar API
app = FastAPI(title="FIAP ML Predictor", version="1.0")

# Definição do schema de entrada
class PredictRequest(BaseModel):
    Codigo: str
    Tipo: str
    Qtd_Teorica: str  # aceita número em string com pontos/vírgulas

# Função para limpar a quantidade
def clean_qtd(s):
    if s is None:
        return None
    s = str(s).strip()
    s = s.replace('.', '').replace(',', '')
    s = re.sub(r'\D', '', s)
    return int(s) if s != '' else None

# Função para criar features
def make_features(codigo, tipo, qtd):
    qtd_val = clean_qtd(qtd)
    if qtd_val is None:
        raise ValueError("Qtd_Teorica inválida")

    qtd_val = float(qtd_val)
    qtd_log = np.log1p(qtd_val)

    # Codificação categórica
    cat_df = pd.DataFrame([[codigo, tipo]], columns=cat_columns)
    enc = ord_enc.transform(cat_df)

    X = pd.DataFrame({
        "Qtd_Teorica": [qtd_val],
        "Qtde_log1p": [qtd_log],
        "Codigo_enc": [enc[0, 0]],
        "Tipo_enc": [enc[0, 1]]
    })
    return X

# Endpoint de healthcheck
@app.get("/health")
def health():
    return {"status": "ok"}

# Endpoint de previsão
@app.post("/predict")
def predict(req: PredictRequest):
    try:
        X = make_features(req.Codigo, req.Tipo, req.Qtd_Teorica)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    pred = model.predict(X)[0]
    return {
        "input": {
            "Codigo": req.Codigo,
            "Tipo": req.Tipo,
            "Qtd_Teorica": req.Qtd_Teorica
        },
        "prediction": {
            "Part_percent": float(pred)
        }
    }

# Para rodar a API:
# uvicorn predict:app --reload --port 8000
