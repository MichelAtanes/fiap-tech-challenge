Model Card — IBOV Part% Predictor

Autor: Michel Atanes Data: (ver training_stats em modelos/modelo.pkl após executar treino)

Objetivo

Prever a participação percentual (Part_percent) de ativos no índice Bovespa com base em Qtd_Teorica, Codigo e Tipo.

Dados de Treino

Fonte: parquet refinado em S3 (s3://fiappostecdesafiofinal/).

Pré-processamento: limpeza de texto, conversão numérica, log1p para Qtd_Teorica, codificação ordinal para Codigo e Tipo.

Arquitetura do Modelo

Algoritmo: RandomForestRegressor do scikit-learn

Hiperparâmetros: n_estimators=200, random_state=42, n_jobs=-1.

Features

Qtd_Teorica (float)

Qtde_log1p (float)

Codigo_enc (int)

Tipo_enc (int)

Métricas (após o treino)

As métricas são salvas em modelos/modelo.pkl dentro do campo training_stats. Para visualizar após o treino local:

import joblib
art = joblib.load('modelos/modelo.pkl')
print(art['training_stats'])
Interpretação e limitações

OrdinalEncoder é simples e rápido, mas pode introduzir ordem artificial entre categorias. Para grande número de tickers, considerar one-hot, target encoding ou embeddings.

O modelo pode super-ajustar se alguns tickers dominarem o dataset; avaliar estratificação ou regularização se necessário.

Recomendações

Monitorar métricas em produção (MAE/RMSE/R²).

Re-treinar semanalmente ou após alteração significativa na composição do índice.



---


