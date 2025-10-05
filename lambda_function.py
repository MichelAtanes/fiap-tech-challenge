import json
import os
import boto3

print('Loading function')

# Inicializa o cliente do AWS Glue
glue_client = boto3.client('glue')

# Nome do Job do AWS Glue que esta função irá iniciar

GLUE_JOB_NAME = os.environ.get('GLUE_JOB_NAME', 'bovespa_etl_job')

def lambda_handler(event, context):
    print("Received event: " + json.dumps(event, indent=2))

    # Extrair informações do evento S3 (opcional, mas recomendado para debugging e especificidade)
    # O evento S3 pode conter múltiplos registros se vários objetos forem criados rapidamente
    for record in event['Records']:
        bucket_name = record['s3']['bucket']['name']
        object_key = record['s3']['object']['key']

        print(f"Novo objeto criado no bucket '{bucket_name}': '{object_key}'")

        try:
            # Inicia o job do AWS Glue
            # Você pode passar parâmetros para o job do Glue, como o caminho do arquivo,
            # para que o job saiba qual arquivo específico processar.
            response = glue_client.start_job_run(
                JobName=GLUE_JOB_NAME,
                Arguments={
                    '--S3_INPUT_BUCKET': bucket_name,
                    '--S3_INPUT_KEY': object_key
                    # Adicione outros parâmetros necessários para o seu job do Glue
                }
            )
            print(f"Job Glue '{GLUE_JOB_NAME}' iniciado com sucesso. JobRunId: {response['JobRunId']}")
            return {
                'statusCode': 200,
                'body': json.dumps(f'Successfully started Glue job {GLUE_JOB_NAME}')
            }
        except Exception as e:
            print(f"ERRO ao iniciar o job Glue '{GLUE_JOB_NAME}': {e}")
            raise e # Re-lança o erro para que a invocação Lambda falhe