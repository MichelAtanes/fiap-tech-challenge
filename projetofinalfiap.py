import os
import time
import zipfile
import io
import pandas as pd
from datetime import datetime

# Importa as bibliotecas do Selenium
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

# --- Configurações Iniciais ---
DOWNLOAD_DIR = os.path.join(os.getcwd(), 'downloads_b3') # Diretório onde os arquivos serão baixados
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# URL da página da B3 onde o download de cotações históricas pode estar
URL_B3_HISTORICAL_DATA = 'https://sistemaswebb3-listados.b3.com.br/indexPage/day/IBOV?language=pt-br'

# --- Passo 1: Configurar o Selenium WebDriver para baixar arquivos ---
def configure_chrome_driver():
    """
    Configura as opções do Chrome para headless mode e para baixar arquivos
    diretamente para um diretório específico, sem abrir o diálogo de download.
    """
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Descomente para rodar sem abrir a janela do navegador
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    prefs = {
        "download.default_directory": DOWNLOAD_DIR,
        "download.prompt_for_download": False, # Não perguntar onde salvar
        "download.directory_upgrade": True,
        "safeBrowse.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    
    # Adiciona a opção para evitar detecção como bot (pode ser útil)
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36")
    
    # Certifique-se de que o chromedriver está no seu PATH ou especifique o caminho completo
    # service = Service(executable_path='/path/to/chromedriver') # Descomente e ajuste se necessário
    driver = webdriver.Chrome(options=chrome_options) # , service=service)
    return driver

# --- Passo 2: Baixar o arquivo usando Selenium ---
def baixar_dados_b3_selenium():
    """
    Navega até a página da B3 usando Selenium, clica no link de download,
    e retorna o caminho do arquivo baixado.
    """
    driver = configure_chrome_driver()
    downloaded_filepath = None
    
    try:
        print(f"1. Navegando para a página: {URL_B3_HISTORICAL_DATA}")
        driver.get(URL_B3_HISTORICAL_DATA)

        # Esperar por algum elemento na página para garantir que carregou
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        print("Página carregada.")

        # --- A PARTE CRÍTICA: Encontrar e clicar no link/botão de download ---
        
        # Tentativa 1: Link com o texto "Download"
        try:
            print("2. Tentando encontrar o link de download pelo texto 'Download'...")
            download_link = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Download')]"))
            )
            # Verifica se o href parece um arquivo real (.zip, .xlsx, .csv)
            href = download_link.get_attribute('href')
            if href and ('.zip' in href.lower() or '.csv' in href.lower() or '.txt' in href.lower()):
                print(f"Link 'Download' encontrado e parece um download de arquivo: {href}")
                download_link.click()
            else:
                print(f"Link 'Download' encontrado, mas o href '{href}' não parece um arquivo. Tentando outros seletores...")
                download_link = None # Reset para tentar outras opções
        except Exception:
            print("Link 'Download' pelo texto não encontrado ou não clicável.")
            download_link = None

        # Tentativa 2: Link com "download" no href (case-insensitive)
        if not download_link:
            try:
                print("2.2. Tentando encontrar o link de download por 'download' no href...")
                download_link = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(@href, 'download') or contains(@href, '/indexPage/day/IBOV?language=pt-br')]"))
                )
                print(f"Link com 'download' ou '.zip' no href encontrado: {download_link.get_attribute('href')}")
                download_link.click()
            except Exception:
                print("Link por 'download'/'zip' no href não encontrado ou não clicável.")
                download_link = None
        
        # Se nenhuma tentativa encontrou um link clicável que leve a um download direto,
        # o script não conseguirá prosseguir.
        if not download_link:
            print("ERRO: Nenhum link de download de arquivo reconhecível foi encontrado na página.")
            print("Você precisará inspecionar manualmente a página da B3 para encontrar o seletor correto do botão de download de dados históricos.")
            print("Pode ser um botão, um input, ou um link com um ID ou classe específica para o download do COTA HIST.")
            return None

        print("3. Clicou no link de download. Aguardando o arquivo ser baixado...")
        
        # --- Esperar o download terminar ---
        
        # Inicia a contagem de arquivos antes do download
        files_before = os.listdir(DOWNLOAD_DIR)
        
        timeout_seconds = 60
        start_time = time.time()
        downloaded_filename = None

        while time.time() - start_time < timeout_seconds:
            files_after = os.listdir(DOWNLOAD_DIR)
            new_files = [f for f in files_after if f not in files_before and not f.endswith(('.crdownload', '.tmp'))]
            
            if new_files:
                # Assume que o primeiro novo arquivo é o que queremos
                downloaded_filename = new_files[0]
                downloaded_filepath = os.path.join(DOWNLOAD_DIR, downloaded_filename)
                
                # Certifica-se de que o download foi concluído (tamanho não muda por um curto período)
                initial_size = -1
                for _ in range(5): # Verifica 5 vezes a cada 1 segundo
                    time.sleep(1)
                    current_size = os.path.getsize(downloaded_filepath)
                    if current_size == initial_size:
                        print(f"Download '{downloaded_filename}' concluído.")
                        break
                    initial_size = current_size
                else:
                    print(f"AVISO: Download '{downloaded_filename}' pode não ter sido concluído dentro do tempo esperado.")
                break
            time.sleep(1) # Espera 1 segundo antes de verificar novamente
        
        if not downloaded_filepath:
            print("ERRO: O arquivo não foi baixado ou não foi encontrado no diretório de download após o tempo limite.")
            return None
        
        return downloaded_filepath

    except Exception as e:
        print(f"ERRO durante o processo de download com Selenium: {e}")
        return None
    finally:
        driver.quit() # Sempre fechar o navegador

# --- Passo 3: Processar os dados do arquivo baixado (o mesmo do script original) ---
def processar_e_salvar(filepath):
    """
    Processa o conteúdo do arquivo de texto de layout fixo,
    converte para um DataFrame e salva em formato Parquet particionado.
    """
    if not filepath or not os.path.exists(filepath):
        print("Caminho do arquivo inválido ou arquivo não encontrado para processamento.")
        return

    print(f"5. Processando o arquivo baixado: {filepath}...")
    
    conteudo_txt = None
    if filepath.lower().endswith('.zip'):
        try:
            print("Extraindo conteúdo do ZIP...")
            with zipfile.ZipFile(filepath, 'r') as z:
                # Assume que o primeiro arquivo dentro do ZIP é o TXT de dados
                nome_arquivo_txt = z.namelist()[0]
                with z.open(nome_arquivo_txt) as f:
                    conteudo_txt = f.read().decode('latin-1')
            os.remove(filepath) # Opcional: remover o arquivo ZIP após extração
            print(f"Arquivo ZIP {filepath} extraído e removido.")
        except Exception as e:
            print(f"ERRO ao extrair o ZIP: {e}")
            return
    elif filepath.lower().endswith('.txt'):
        try:
            with open(filepath, 'r', encoding='latin-1') as f:
                conteudo_txt = f.read()
            os.remove(filepath) # Opcional: remover o arquivo TXT após leitura
            print(f"Arquivo TXT {filepath} lido e removido.")
        except Exception as e:
            print(f"ERRO ao ler o TXT: {e}")
            return
    else:
        print(f"Formato de arquivo não suportado para processamento: {filepath}")
        return

    if not conteudo_txt:
        print("Nenhum conteúdo para processar após extração/leitura.")
        return

    # Define o layout das colunas conforme a documentação da B3
    # (Este layout é específico para os arquivos COTA HIST da B3)
    col_specs = [
        ('TIPREG', 0, 2),     # Tipo de Registro
        ('DATAPREG', 2, 10), # Data do Pregão
        ('CODNEG', 12, 24),   # Código de Negociação do Papel
        ('PREABE', 56, 69),   # Preço de Abertura
        ('PREMAX', 69, 82),   # Preço Máximo
        ('PREMIN', 82, 95),   # Preço Mínimo
        ('PREULT', 108, 121),# Preço de Fechamento
        ('VOLTOT', 170, 188) # Volume Total Negociado
    ]
    
    col_names = [spec[0] for spec in col_specs]
    
    try:
        # Usa o pandas.read_fwf para ler arquivos de largura fixa
        df = pd.read_fwf(io.StringIO(conteudo_txt), colspecs=[spec[1:] for spec in col_specs], names=col_names, header=None)
        
        # Filtra apenas os registros de cotações (Tipo 1) e remove o trailer (Tipo 99)
        df = df[df['TIPREG'] == 1].copy()

        # Limpeza e conversão de tipos de dados
        df['DATAPREG'] = pd.to_datetime(df['DATAPREG'], format='%Y%m%d')
        
        cols_numericas = ['PREABE', 'PREMAX', 'PREMIN', 'PREULT', 'VOLTOT']
        for col in cols_numericas:
            df[col] = pd.to_numeric(df[col], errors='coerce') / 100
        
        df.dropna(inplace=True)
        
        if df.empty:
            print("Não foram encontrados dados válidos após a limpeza.")
            return

        print("6. Dados processados com sucesso. Salvando em formato Parquet...")

        data_particao = df['DATAPREG'].iloc[0]
        ano = data_particao.year
        mes = data_particao.month
        dia = data_particao.day
        
        caminho_output = os.path.join('dados_brutos', f'ano={ano}', f'mes={mes}', f'dia={dia}')
        os.makedirs(caminho_output, exist_ok=True)
        
        caminho_arquivo = os.path.join(caminho_output, 'dados_bovespa.parquet')
        df.to_parquet(caminho_arquivo)

        print(f"✅ Sucesso! Arquivo salvo em: {caminho_arquivo}")

    except Exception as e:
        print(f"ERRO: Falha ao processar ou salvar o arquivo: {e}")

# --- Nova Função para converter o CSV mais recente para Parquet ---
def convert_latest_csv_to_parquet(download_dir):
    """
    Converte o arquivo CSV mais recente encontrado no diretório de download
    para um arquivo Parquet, salvando-o no mesmo diretório.
    """
    print(f"Buscando o arquivo CSV mais recente em: {download_dir}")
    
    csv_files = [f for f in os.listdir(download_dir) if f.lower().endswith('.csv')]
    
    if not csv_files:
        print("Nenhum arquivo CSV encontrado no diretório de download.")
        return None

    # Encontra o arquivo CSV mais recente com base na data de modificação
    latest_csv_file = max(csv_files, key=lambda f: os.path.getmtime(os.path.join(download_dir, f)))
    input_csv_path = os.path.join(download_dir, latest_csv_file)
    
    # Define o nome do arquivo Parquet com base no nome do CSV
    base_filename = os.path.splitext(latest_csv_file)[0]
    output_parquet_path = os.path.join(download_dir, f"{base_filename}.parquet")

    print(f"Arquivo CSV mais recente encontrado: {input_csv_path}")
    
    try:
        df = pd.read_csv(input_csv_path, encoding='latin-1', sep=';', decimal=',', thousands='.', skipinitialspace= True, skiprows=2, header=None)
        df.columns = ['CodPreg','Acao','Tipo','Qtd Teorica','Part%',''] # Assuming these are the correct columns for your daily IBOV CSVs
        
        # Opcional: Remover o CSV após a conversão
        # os.remove(input_csv_path) 
        # print(f"Arquivo CSV {input_csv_path} removido após conversão.")

    except Exception as e:
        print(f"ERRO: Falha ao ler o arquivo CSV. Verifique o formato e o encoding. Detalhes: {e}")
        return None

    print(f"2. Convertendo e salvando para Parquet em: {output_parquet_path}")
    try:
        output_dir = os.path.dirname(output_parquet_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        df.to_parquet(output_parquet_path, index=False)
        print(f"✅ Sucesso! Arquivo Parquet salvo em: {output_parquet_path}")
        return output_parquet_path
    except Exception as e:
        print(f"ERRO: Falha ao salvar o arquivo Parquet. Detalhes: {e}")
        return None

# Orquestração principal
if __name__ == "__main__":
    # Primeiro, tente baixar o arquivo usando Selenium (se for o caso de um arquivo COTA HIST)
    downloaded_file = baixar_dados_b3_selenium()
    if downloaded_file:
        processar_e_salvar(downloaded_file)
    else:
        print("❌ Falha no download do arquivo. Verifique os logs acima para mais detalhes.")
        # Se o download falhou ou não é o tipo de arquivo esperado, 
        # você ainda pode tentar converter o CSV mais recente se já existir.
    
    print("\n--- Iniciando a conversão do CSV mais recente para Parquet ---")
    converted_parquet_file = convert_latest_csv_to_parquet(DOWNLOAD_DIR)
    
    if not converted_parquet_file:
        print("❌ Não foi possível converter o CSV mais recente para Parquet.")