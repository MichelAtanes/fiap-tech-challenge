API Specification — predict.py

Arquivo: predict.py

Endpoints
GET /health

Retorno: 200 OK

Body:

{ "status": "ok" }
POST /predict

Descrição: recebe JSON com Codigo, Tipo, Qtd_Teorica e retorna Part_percent prevista.

Request body (JSON):

{
  "Codigo": "PETR4",
  "Tipo": "PN",
  "Qtd_Teorica": "4410990450"
}

Response (200):

{
  "input": { "Codigo": "PETR4", "Tipo": "PN", "Qtd_Teorica": "4410990450" },
  "prediction": { "Part_percent": 0.54321 }
}

Errors:

400 Bad Request: problemas no payload (ex.: Qtd_Teorica inválida)

500 Internal Server Error: falha inesperada no servidor

Notas de implementação

predict.py carrega modelos/modelo.pkl que contém model, encoders e feature_names.

Antes de chamar model.predict, garantir que o DataFrame de features esteja na ordem artifact['feature_names'].

Em produção, adicionar autenticação e TLS (HTTPS).