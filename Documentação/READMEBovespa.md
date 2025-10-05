
# Pipeline Batch Bovespa: Ingestão e Arquitetura de Dados

## 📚 Visão Geral do Projeto

Este projeto implementa um pipeline de dados *serverless* e automatizado para extrair, processar e analisar dados do pregão da B3 (Bolsa de Valores do Brasil). [cite\_start]Utilizando serviços da AWS como S3, Lambda, Glue e Athena, o pipeline garante a ingestão eficiente de dados brutos, sua transformação em informações refinadas e sua posterior disponibilização para consultas analíticas. [cite: 9]

O pipeline é projetado para ser robusto, escalável e de baixa manutenção, aproveitando a natureza gerenciada e sem servidor dos serviços da AWS.

## 🏛️ Arquitetura do Pipeline

[cite\_start]A arquitetura do pipeline segue um modelo de Data Lake e é composta pelas seguintes etapas: [cite: 8, 9]

1.  [cite\_start]**Extração de Dados (Scraping):** Um script local faz o scraping dos dados do pregão da B3. [cite: 13]
2.  [cite\_start]**Ingestão de Dados Brutos no S3:** Os dados extraídos são transformados em formato Parquet e carregados em um bucket S3 `raw`, particionados por data (`ano/mês/dia`). [cite: 14]
3.  [cite\_start]**Gatilho com AWS Lambda:** A chegada de novos arquivos no bucket S3 `raw` aciona uma função Lambda. [cite: 15]
4.  [cite\_start]**Processamento e Transformação com AWS Glue:** A função Lambda inicia um job do AWS Glue, que limpa, transforma e enriquece os dados brutos. [cite: 17]
5.  [cite\_start]**Armazenamento de Dados Refinados:** Os dados processados são salvos em um bucket S3 `refined`, também em formato Parquet, particionados por data (`data_pregao`) e pelo ticker da ação (`acao`). [cite: 21]
6.  [cite\_start]**Catalogação de Dados:** O job do Glue automaticamente cataloga os dados refinados no AWS Glue Data Catalog, criando uma tabela para consulta. [cite: 23]
7.  [cite\_start]**Consulta com Amazon Athena:** Os dados catalogados tornam-se acessíveis para consultas SQL interativas via Amazon Athena. [cite: 24]

[cite\_start] [cite: 29]

## 📋 Requisitos do Projeto

[cite\_start]Este pipeline foi desenvolvido para atender aos seguintes requisitos obrigatórios: [cite: 12]

  * [cite\_start]**Scraping de Dados:** Extração de dados do site da B3. [cite: 13]
  * [cite\_start]**Ingestão S3 Raw:** Dados brutos ingeridos no S3 em formato Parquet com partição diária (`ano/mês/dia`). [cite: 14]
  * [cite\_start]**Gatilho Lambda-Glue:** Bucket S3 aciona Lambda que chama o job de ETL no Glue. [cite: 15]
  * [cite\_start]**Lambda:** A função Lambda inicia apenas o job Glue. [cite: 16]
  * [cite\_start]**Job Glue Visual:** Job Glue criado no modo visual com as seguintes transformações: [cite: 17]
      * [cite\_start]Agrupamento numérico (soma, contagem, sumarização). [cite: 18]
      * [cite\_start]Renomeação de pelo menos duas colunas existentes, além das de agrupamento. [cite: 19]
      * [cite\_start]Cálculo com campos de data (duração, comparação, diferença). [cite: 20]
  * [cite\_start]**Armazenamento Refinado:** Dados refinados salvos em formato Parquet em pasta `refined`, particionados por `data` e `ação`. [cite: 21]
  * [cite\_start]**Catalogação Glue:** Job Glue cataloga automaticamente os dados no Glue Data Catalog, criando uma tabela. [cite: 23]
  * [cite\_start]**Consulta Athena:** Dados disponíveis e legíveis no Athena. [cite: 24]

## ⚙️ Configuração e Execução

Para replicar e executar este pipeline, siga os passos abaixo:

### Passo 1: Extração de Dados (Scraping) - Local

O script `projetofinalfiap.py` é responsável pela extração dos dados e conversão para Parquet.

1.  **Pré-requisitos Locais:**

      * Python 3.x
      * `pip install selenium pandas openpyxl`
      * **Chromedriver:** Baixe o Chromedriver compatível com a sua versão do Google Chrome e adicione-o ao seu PATH do sistema, ou especifique seu caminho no script.

2.  **Configuração do Script:**

      * O script tenta baixar um arquivo via Selenium. A URL `https://sistemaswebb3-listados.b3.com.br/indexPage/day/IBOV?language=pt-br` é usada para demonstração.
      * Ele também contém uma função `convert_latest_csv_to_parquet` que assume um CSV da B3 com `encoding='latin-1'`, `sep=';'`, `decimal=','`, `thousands='.'`, `skiprows=2` e `header=None`. Você precisará garantir que o formato do CSV baixado ou fornecido corresponda a esta leitura.
      * O script salva os arquivos Parquet inicialmente em `dados_brutos/ano={ano}/mes={mes}/dia={dia}` localmente.

3.  **Execução:**

    ```bash
    python projetofinalfiap.py
    ```

    Isso fará o download (se o Selenium for bem-sucedido) ou converterá o CSV mais recente para Parquet, salvando-o localmente.

### Passo 2: Ingestão dos Dados Brutos no S3 (Manual/Script)

Após o script de scraping gerar os arquivos Parquet localmente, você precisa fazer o upload para o S3.

1.  **Crie o Bucket S3 Raw:** Crie um bucket S3 na sua conta AWS, por exemplo, `repositoriodadosbrutos-bovespa-raw`.
2.  **Estrutura de Pastas:** Crie a estrutura de pastas para particionamento: `s3://repositoriodadosbrutos-bovespa-raw/bovespa/ano=YYYY/mes=MM/dia=DD/`.
3.  **Upload:** Faça o upload dos arquivos `.parquet` gerados localmente para a pasta correspondente no S3.
      * Exemplo de upload via AWS CLI:
        ```bash
        aws s3 cp dados_brutos/ano=2024/mes=07/dia=23/dados_bovespa.parquet s3://repositoriodadosbrutos-bovespa-raw/bovespa/ano=2024/mes=07/dia=23/ --recursive
        ```
      * Alternativamente, você pode configurar o `projetofinalfiap.py` para fazer o upload direto para o S3 usando `boto3`.

### Passo 3: Gatilho com AWS Lambda

[cite\_start]Configure o bucket S3 de dados brutos para acionar uma função AWS Lambda. [cite: 15]

1.  **Crie a Função Lambda:**
      * No console da AWS, vá para **Lambda** \> **Functions** \> **Create function**.
      * **Function name:** `trigger-glue-job-bovespa`.
      * **Runtime:** Python 3.9 (ou superior).
      * **Permissions:** Crie ou use uma Role existente que tenha permissão para `lambda:InvokeFunction` e `glue:StartJobRun`.
      * Use o código fornecido em `lambda_function.py`.
2.  **Configurações da Função Lambda:**
      * Defina uma variável de ambiente: `GLUE_JOB_NAME = bovespa_etl_job` (ou o nome real do seu job Glue).
      * Aumente o `Timeout` para 1 minuto (em **Configuration** \> **General configuration**).
3.  **Configurar Gatilho S3:**
      * No console do **S3**, vá para seu bucket `repositoriodadosbrutos-bovespa-raw`.
      * Vá para **Properties** \> **Event notifications** \> **Create event notification**.
      * **Events:** Selecione `All object create events` (`s3:ObjectCreated:*`).
      * **Destination:** Escolha **Lambda function** e selecione `trigger-glue-job-bovespa`.
      * **Suffix (opcional):** Se seus arquivos Parquet tem uma extensão específica como `.parquet`, você pode adicioná-la aqui.

### Passo 4: Processamento e Transformação com AWS Glue

[cite\_start]Crie o job de ETL no Glue Studio. [cite: 17]

1.  **Crie o Job Glue:**
      * No console da AWS, vá para **Glue** \> **Glue Studio** \> **Jobs** \> **Create job**.
      * Selecione **"Visual with a blank graph"**.
2.  **Defina a Fonte (S3 Source):**
      * Arraste um nó **"S3 source"**.
      * **S3 S3 location:** `s3://fiappostecdesafiofinal/IBOVDia_25-07-25.parquet` (ou o prefixo raiz do seu bucket raw, ex: `s3://repositoriodadosbrutos-bovespa-raw/bovespa/`). O formato é Parquet.
3.  **Adicione as Transformações:**
      * **Add Current Timestamp:** (`AddCurrentTimestamp_node1753493376470`) Adiciona uma coluna `Data` com o timestamp atual.
      * **Drop Fields:** (`DropFields_node1753495141360`) Remove colunas desnecessárias (seu script mostra que `paths=[]`, então ele não está removendo nada neste momento, mas a funcionalidade está lá).
      * **Aggregate:** (`Aggregate_node1753493051658`) Agrupa por `Data`, `CodPreg`, `Acao`, `Tipo`, `Qtd Teorica`, `Part%`. Efetua:
          * `max(Data)`
          * `sum(Qtd Teorica)`
          * `count(Acao)`
          * `avg(Part%)`
      * **Rename Fields:**
          * `RenameField_node1753494025287`: Renomeia `max(Data)` para `Datault`.
          * `RenameField_node1753494080191`: Renomeia `CodPreg` para `Código`.
          * `RenameField_node1753494083690`: Renomeia `Part%` para `Part(%)`.
          * `RenameField_node1753494086711`: Renomeia `sum(Qtd Teorica)` para `Somada Quantidade`.
          * `RenameField_node1753494089642`: Renomeia `count(Acao)` para `Numde Ações`.
          * `RenameField_node1753495651781`: Renomeia `avg(Part%)` para `MeddePart%`.
      * **Data Quality Evaluation:** (`EvaluateDataQuality().process_rows`) Verifica a qualidade dos dados.
4.  **Defina o Destino (S3 Target):**
      * Arraste um nó **"S3 target"**.
      * **S3 target location:** `s3://refinedfiapfinal/refined/`.
      * **Format:** `glueparquet` (com compressão `snappy`).
      * **Data Catalog update options:** Marque **"Create a table in the Data Catalog"**.
          * **Database:** `bovespa_db`.
          * **Table name:** `bovespa_refined_daily`.
      * **Partitions:** `Data` e `Acao`.
5.  **Job Details:**
      * **Name:** `bovespa_etl_job`.
      * **IAM Role:** Selecione uma Role com permissões de leitura/escrita S3 (raw e refined), acesso ao Glue e ao Data Catalog.
      * **Glue Version:** Recomenda-se a versão mais recente (`Glue 4.0` ou `3.0`).

### Passo 5: Armazenamento dos Dados Refinados

[cite\_start]Esta etapa é configurada no **Passo 4** ao definir o nó "S3 target" do seu Job Glue. [cite: 21]

  * **Localização:** `s3://refinedfiapfinal/refined/`
  * **Formato:** Parquet.
  * **Particionamento:** `Data` e `Acao`.

### Passo 6: Catalogação dos Dados

[cite\_start]Esta etapa é configurada no **Passo 4** ao definir o nó "S3 target" do seu Job Glue. [cite: 23]

  * **Opção:** Marque **"Create a table in the Data Catalog"**.
  * **Database:** `bovespa_db`.
  * **Table name:** `bovespa_refined_daily`.

### Passo 7: Consulta com Amazon Athena

[cite\_start]Verifique a acessibilidade dos dados no Athena. [cite: 24]

1.  **Acesse o Amazon Athena:** No console da AWS, procure e selecione "Athena".
2.  **Configure o Workgroup:** Garanta que um bucket de resultados de consulta esteja configurado (ex: `s3://seu-bucket-athena-results/`).
3.  **Selecione o Banco de Dados:** No "Query editor", selecione `AwsDataCatalog` como Data source e `bovespa_db` como Database. Sua tabela `bovespa_refined_daily` deve estar listada.
4.  **Execute a Consulta:** Digite e execute uma consulta SQL simples, por exemplo:
    ```sql
    SELECT *
    FROM "bovespa_refined_daily"
    LIMIT 10;
    ```
    Você deve ver os resultados da consulta, confirmando que os dados estão legíveis e bem estruturados.

## 📁 Estrutura de Arquivos

```
.
├── projetofinalfiap.py             # Script de scraping e ingestão local (Passo 1 & 2)
├── lambda_function.py              # Código da função Lambda (Passo 3)
├── bovespa_etl_job.py              # Script PySpark gerado pelo Glue Studio (Passo 4)
├── README.md                       # Este arquivo
└── Imagens/                        # (Opcional) Capturas de tela da arquitetura e console
    ├── arquitetura.png
    └── ...
```

