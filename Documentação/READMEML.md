## Objetivo
Construir um pipeline end-to-end que:
- captura dados da B3 (scraper);
- executa ETL e armazena Parquet no S3;
- treina um modelo de ML para prever `Part_percent` (peso do ativo no índice);
- serve o modelo via API (FastAPI);
- integra previsões com BI (Power BI / QuickSight / Tableau).


## Estrutura do repositório (principais arquivos)
- `projetofinalfiap.py` — scraper / conversão CSV → Parquet (Selenium).
- `bovespa_etl_job.py` — ETL/Glue job (transformações e escrita no S3 refined).
- `Trainmodel2.py` — preparação, treino e salvamento do artefato (modelo + encoders + feature_names).
- `predict.py` — FastAPI expondo `/predict` e `/health`.
- `modelos/modelo.pkl` — artefato salvo pelo script de treino (gerado após executar o treino).
- `docs/` — documentação técnica (este repositório contém os arquivos em `docs/`).


## Dependências (exemplo)
Crie um virtualenv e instale dependências:


```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate


pip install -r requirements.txt