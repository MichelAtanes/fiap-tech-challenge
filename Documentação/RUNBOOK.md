Runbook — Operação e Deployment (Michel Atanes)
Pré-requisitos

Python 3.10+

AWS CLI configurado (aws configure) ou variáveis de ambiente definidas

Credenciais com acesso ao bucket S3 usado no projeto

Rodar localmente (passo a passo)

Instalar dependências e ativar venv.

Baixar / preparar dados locais (ou garantir que o S3 refined está populado).

Rodar treino:

python Trainmodel2.py

Verifique modelos/modelo.pkl ao final.

Rodar API:

uvicorn predict:app --reload --port 8000

Testar endpoint:

curl -X POST "http://127.0.0.1:8000/predict" -H "Content-Type: application/json" \
  -d '{"Codigo":"PETR4","Tipo":"PN","Qtd_Teorica":"4410990450"}'
Deploy recomendado (resumo)

Dockerize a aplicação FastAPI (arquivo Dockerfile simples com uvicorn como entrypoint).

Push da imagem para ECR.

Criar ECS/Fargate service ou usar AWS App Runner.

Role da Task deve ter permissão de leitura no S3 (s3:GetObject) para carregar modelos/modelo.pkl.

Operação e monitoramento

Logs: CloudWatch para ECS / ECR

Métricas: latência, taxa de erro, contagem de requests

Modelo: armazenar versões em s3://<bucket>/models/ e manter training_stats

Troubleshooting rápido

NoCredentialsError: rodar aws configure ou setar env vars AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY.

405 Method Not Allowed ao usar Power BI: no Power Query usar Web.Contents(..., [Content=...]) ou criar função que envia POST. (ver docs POWER QUERY no repositório)