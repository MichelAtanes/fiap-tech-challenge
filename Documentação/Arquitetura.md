Componentes

Scraper (projetofinalfiap.py): coleta arquivos da B3 (Selenium), converte para CSV/Parquet.

Data Lake (S3): armazenamento raw/ e refined/ em Parquet.

ETL (bovespa_etl_job.py): limpa, transforma e escreve dados refinados no S3 (Glue ou job Python).

Treino (Trainmodel2.py): lê parquet refinado, faz engenharia de features, treina RandomForest, salva artefato.

Serving (predict.py): FastAPI que expõe previsões.

BI (Power BI / QuickSight / Tableau): consome predições via Athena/RDS ou chamando API.

Fluxo de dados (texto / diagrama lógico)

projetofinalfiap.py → baixa dados da B3 → grava s3://<bucket>/raw/....

bovespa_etl_job.py (Glue) → lê raw → transforma → grava s3://fiappostecdesafiofinal/ (refined parquet).

Trainmodel2.py → lê s3://fiappostecdesafiofinal/ → treina modelo → salva modelos/modelo.pkl.

predict.py → carrega modelos/modelo.pkl → responde a requisições /predict.

Predições podem ser: (a) consultadas diretamente por BI via API; (b) persistidas em S3/RDS e consumidas via Athena/DB.

Requisitos infra

IAM roles para Glue/ECS/Lambda com mínimo privilégio: acesso S3 (GetObject, PutObject), Athena (StartQueryExecution) se necessário.

Log e monitoramento: CloudWatch para EC2/ECS/Lambda; alertas para falhas de ETL e degradação de métricas do modelo.

Observações

Arquitetura modular: qualquer componente pode ser substituído (ex.: trocar RandomForest por XGBoost; Glue por Spark job local).