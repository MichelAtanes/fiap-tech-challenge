Data Dictionary — Campos principais usados no projeto
Origem

Dados originais: arquivos de cotações da B3 (baixados pelo scraper projetofinalfiap.py). Dados refinados: Parquet produzido pelo ETL (bovespa_etl_job.py) e armazenado em S3 (s3://fiappostecdesafiofinal/).

Campos relevantes e descrição

Codigo (string): código de negociação do ativo (ticker). Ex: PETR4, VALE3.

Acao (string): nome/descrição da ação.

Tipo (string): classe/tipo do papel (ex.: ON, PN etc.).

Qtd_Teorica (integer): quantidade teórica usada para calcular participação no índice. Limpeza: remover caracteres não numéricos.

Part_percent (float): participação percentual do ativo no índice (target). Formato: número decimal (ex.: 0.543 ou 54.3 dependendo do padrão do dataset; ver script de limpeza Trainmodel2.py).

PREABE / PREMAX / PREMIN / PREULT (float): preços (se presentes no raw). Utilizados apenas se disponíveis/necessários.

Data / Datault (date/string): data do pregão.

Notes

Valores numéricos são normalizados no ETL/training: vírgulas trocadas por ponto, % removido quando aplicável.

Campos obrigatórios para ML: Codigo, Tipo, Qtd_Teorica, Part_percent.