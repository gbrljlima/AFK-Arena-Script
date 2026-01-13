# automacao.py
# Este arquivo contém toda a lógica de automação, sem nenhuma interface.

import subprocess
import os
import time
import pyautogui
import sqlite3
from datetime import date, datetime
from ppadb.client import Client as AdbClient
ADB_PORT = 5555 
ADB_PATH = r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe"
device = None
# --- Funções de Inicialização ---
def abrir_bluestacks(caminho_executavel):
    """Abre o BlueStacks se ele não estiver rodando."""
    try:
        nome_processo = os.path.basename(caminho_executavel)
        # Verifica se o processo já está em execução
        verificacao = subprocess.run(['tasklist'], capture_output=True, text=True)
        if nome_processo in verificacao.stdout:
            print("BlueStacks já está em execução.")
            return True
        
        print("Iniciando BlueStacks...")
        # Usa Popen para iniciar o programa e não esperar por ele
        subprocess.Popen([caminho_executavel])
        print("Aguardando o BlueStacks iniciar completamente (20 segundos)...")
        time.sleep(20) # Pausa longa para garantir que o emulador carregou
        return True
    except FileNotFoundError:
        print(f"ERRO: Executável do BlueStacks não encontrado em '{caminho_executavel}'. Verifique o caminho no config.py.")
        return False
    except Exception as e:
        print(f"Erro inesperado ao abrir o BlueStacks: {e}")
        return False

def is_jogo_aberto(nome_pacote):
    print(f"Verificando se '{nome_pacote}' já está em foco...")
    try:
        resultado_output = executar_adb("dumpsys window windows")
        if resultado_output:
            if isinstance(resultado_output, bytes):
                resultado_str = resultado_output.decode('utf-8', 'ignore')
            else:
                resultado_str = resultado_output
            if "mCurrentFocus" in resultado_str and nome_pacote in resultado_str:
                print("Jogo já está em primeiro plano.")
                return True
    except Exception as e:
        print(f"Erro ao verificar o foco do jogo: {e}")
    
    print("Jogo não está em foco.")
    return False

def abrir_jogo(nome_pacote):
    if is_jogo_aberto(nome_pacote):
        return # Se já está aberto, não faz nada
    
    print(f"Tentando abrir o jogo: {nome_pacote}")
    executar_adb(f"monkey -p {nome_pacote} -c android.intent.category.LAUNCHER 1")
    print("Aguardando o jogo carregar (40 segundos)...")
    time.sleep(40)

# --- Funções de Interação com o ADB ---
def iniciar_servidor_adb():
    """Garante que o servidor ADB (do BlueStacks) esteja rodando."""
    try:
        # Tenta iniciar o servidor usando o executável específico do BlueStacks
        subprocess.run([ADB_PATH, "start-server"], check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        print("Servidor ADB iniciado.")
    except Exception as e:
        print(f"Aviso: Não foi possível iniciar o servidor ADB automaticamente: {e}")

def conectar_device():
    """Gerencia a conexão com o emulador."""
    global device
    client = AdbClient(host="127.0.0.1", port=5037)
    
    try:
        # Tenta pegar a lista de dispositivos
        devices = client.devices()
        
        if not devices:
            print("Nenhum dispositivo encontrado. Tentando conectar...")
            # Tenta conectar explicitamente na porta do BlueStacks
            client.remote_connect("127.0.0.1", ADB_PORT)
            devices = client.devices()

        if devices:
            # Pega o primeiro dispositivo encontrado
            device = devices[0]
            print(f"Dispositivo conectado: {device.serial}")
            return True
        else:
            print("ERRO: Não foi possível conectar ao emulador.")
            return False
            
    except RuntimeError:
        # Geralmente acontece se o servidor ADB não estiver rodando
        iniciar_servidor_adb()
        return conectar_device() # Tenta de novo recursivamente
def executar_adb(comando):
    global device

    if device is None:
        if not conectar_device():
            return None
    try:
        cmd_limpo = comando.strip()
        resultado = device.shell(cmd_limpo)
    
        return resultado
    except Exception as e:
        print(f"Erro ao executar comando: {e}")
        # Se der erro de conexão, reseta o device para tentar reconectar na próxima
        device = None 
        return None

def clique_no_emulador(x, y):
    x = int(x)
    y = int(y)
    
    print(f"ADB: Simulando clique em ({x}, {y})")
    executar_adb(f"input tap {x} {y}")

def clicar_na_base_da_imagem(posicao, offset_y=10):
    if not posicao:
        print("Aviso: Tentativa de clique em posição nula.")
        return

    # Calcula o centro horizontal (meio da largura)
    centro_x = posicao.left + posicao.width / 2
    
    # Calcula a coordenada Y na base da imagem, com um pequeno recuo para cima
    base_y = posicao.top + posicao.height - offset_y

    # Chama a função de clique do emulador com as novas coordenadas
    clique_no_emulador(centro_x, base_y)

def tirar_screenshot_emulador():
    global device

    if device is None:
        print("Reconectando para tirar print...")
        if not conectar_device():
            return None
    try:
        # O método .screencap() retorna bytes (b'\x89PNG...')
        dados_imagem = device.screencap()
        
        caminho_arquivo = "screenshot.png"
        
        # 'wb' significa Write Binary (Gravação Binária)
        with open(caminho_arquivo, "wb") as f:
            f.write(dados_imagem)     
        return caminho_arquivo

    except Exception as e:
        print(f"Erro ao tirar screenshot: {e}")
        return None
def salvar_print_vitoria():
    global device

    if device is None:
        if not conectar_device():
            return

    try:
        # Pega os bytes da imagem
        dados_imagem = device.screencap()

        # 1. Cria a pasta 'prints_vitorias' se ela não existir
        pasta_destino = "prints_vitorias"
        if not os.path.exists(pasta_destino):
            os.makedirs(pasta_destino)
            
        # 2. Gera um nome único: Ex: vitoria_2023-10-25_14-30-01.png
        nome_arquivo = f"vitoria_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"
        caminho_completo = os.path.join(pasta_destino, nome_arquivo)
        
        # 3. Salva o arquivo
        with open(caminho_completo, "wb") as f:
            f.write(dados_imagem)
            
        print(f"Screenshot de vitória salvo em: {caminho_completo}")

    except Exception as e:
        print(f"Erro ao salvar print de vitória: {e}")

# --- Funções de Lógica do Jogo ---
def procurar_multiplas_imagens(lista_de_caminhos, confianca):
    screenshot_path = tirar_screenshot_emulador()
    if not screenshot_path:
        return {}
    
    resultados = {}
    for caminho_imagem in lista_de_caminhos:
        try:
            resultados[caminho_imagem] = pyautogui.locate(caminho_imagem, screenshot_path, confidence=confianca)
        except Exception:
            resultados[caminho_imagem] = None
        except Exception as e:
            print(f"ERRO ao processar '{caminho_imagem}': {e}")
            resultados[caminho_imagem] = None
    return resultados

def verificar_sucesso_combo(resultados, caminho_fixa, caminhos_raras):
    if resultados.get(caminho_fixa) is None:
        return False
    for rara in caminhos_raras:
        if resultados.get(rara):
            print(f"SUCESSO! Combo encontrado: '{os.path.basename(caminho_fixa)}' + '{os.path.basename(rara)}'")
            return True
    return False

# --- Funções de Banco de Dados ---
def registrar_carta(caminho_completo_carta, arquivo_db):
    data_de_hoje = date.today().strftime('%Y-%m-%d')
    nome_da_carta = os.path.basename(caminho_completo_carta)
    
    conn = sqlite3.connect(arquivo_db)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO cartas (nome_carta, data, contagem) VALUES (?, ?, 1)", (nome_da_carta, data_de_hoje))
        print(f"-> DB: Primeira vez que '{nome_da_carta}' aparece hoje.")
    except sqlite3.IntegrityError:
        cursor.execute("UPDATE cartas SET contagem = contagem + 1 WHERE nome_carta = ? AND data = ?", (nome_da_carta, data_de_hoje))
        print(f"-> DB: Incrementando contador de '{nome_da_carta}' para hoje.")
    conn.commit()
    conn.close()

def registrar_resultados_no_db(resultados_da_busca, arquivo_db):
    data_de_hoje = date.today().strftime('%Y-%m-%d')
    conn = sqlite3.connect(arquivo_db)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO contagem (ciclos, data) VALUES (?, ?)", (1, data_de_hoje))
    except sqlite3.IntegrityError: 
        cursor.execute("UPDATE contagem SET ciclos = ciclos + 1 WHERE data = ?", (data_de_hoje,))
    conn.commit()
    conn.close()
    for imagem, posicao in resultados_da_busca.items():
        if posicao:
            registrar_carta(imagem, arquivo_db)

# --- A Função Principal da Thread ---
def invocacao_ilimitada(app_instance):
    status_queue = app_instance.status_queue
    stop_event = app_instance.stop_event
    configs = app_instance.get_configs() # Pega as configurações no momento do clique
    status_queue.put("Iniciando ambiente...")
    estado_atual = "INICIALIZANDO"
    if not abrir_bluestacks(configs['caminho_bluestacks']):
        status_queue.put("ERRO: Falha ao iniciar o BlueStacks.")
        status_queue.put("DONE")
        return
    abrir_jogo(configs['pacote_jogo'])
    
        
    status_queue.put("Ambiente pronto. Iniciando ciclos de busca.")
    time.sleep(5)
    ciclos = 0
    while not stop_event.is_set():

        resultados_estado = procurar_multiplas_imagens(configs['caminhos_botoes'], configs['confianca'])
        time.sleep(1)
        caminho_seta_menu = configs['caminhos_botoes'][0]
        caminho_icone_ilimit = configs['caminhos_botoes'][1]
        caminho_evocar_ilimit = configs['caminhos_botoes'][2]
        caminho_evocar_novamente = configs['caminhos_botoes'][3]
        caminho_carta_atras = configs['caminhos_botoes'][4]
        if resultados_estado.get(caminho_seta_menu) or resultados_estado.get(caminho_icone_ilimit):
            estado_atual = "PAGINA_INICIAL"
        elif resultados_estado.get(caminho_evocar_ilimit):
            estado_atual = "PAGINA_INICIAL_EVOCACAO_ILIMITADA"
        elif resultados_estado.get(caminho_evocar_novamente) or resultados_estado.get(caminho_carta_atras):
            estado_atual = "PAGINA_EVOCACAO_ILIMITADA"
        else:
            estado_atual = "DESCONHECIDO"
        status_queue.put(f"Estado atual: {estado_atual}")
    
        if estado_atual == "PAGINA_INICIAL":
            status_queue.put("Na Página Inicial. Clicando...")
            posicao_clique = resultados_estado.get(caminho_seta_menu) or resultados_estado.get(caminho_icone_ilimit)
            clicar_na_base_da_imagem(posicao_clique)
            time.sleep(2)
        elif estado_atual == "PAGINA_INICIAL_EVOCACAO_ILIMITADA":
            status_queue.put("Na Página de Evocação Ilimitada. Clicando...")
            clicar_na_base_da_imagem(resultados_estado.get(caminho_evocar_ilimit))
            time.sleep(2)
        elif estado_atual == "PAGINA_EVOCACAO_ILIMITADA":
            ciclos += 1
            status_queue.put(f"Iniciando ciclo #{ciclos}...")
            if ciclos == 1:
                if resultados_estado.get(caminho_evocar_novamente):
                    clique_no_emulador(configs['x_clique'], configs['y_clique'])
                    time.sleep(1)
            clique_no_emulador(configs['x_clique'], configs['y_clique'])
            time.sleep(1)
            clique_no_emulador(configs['x_clique'], configs['y_clique'])
            time.sleep(2.5)
            resultados = procurar_multiplas_imagens(configs['imagens_a_procurar'], configs['confianca'])
            
            if not resultados:
                time.sleep(5)
                continue

            registrar_resultados_no_db(resultados, configs['arquivo_db'])
            if stop_event.is_set():
                break
            if verificar_sucesso_combo(resultados, configs['caminho_fixa'], configs['raras_eu_quero']):
                status_queue.put("SUCESSO! Combo encontrado!")
                stop_event.set() # Sinaliza para si mesma e para a UI que deve parar
            else:
                status_queue.put("Combo não encontrado. Clicando...")
                clique_no_emulador(configs['x_clique'], configs['y_clique'])
            time.sleep(2)

    status_queue.put("DONE")

def jornada_ilusoria(app_instance):
    status_queue = app_instance.status_queue
    count_queue = app_instance.count_queue
    stop_event = app_instance.stop_event
    configs = app_instance.get_configs() # Pega as configurações no momento do clique
    status_queue.put("Iniciando ambiente...")
    estado_atual = "INICIALIZANDO"
    count = 0
    count_queue.put(0)
    if not abrir_bluestacks(configs['caminho_bluestacks']):
        status_queue.put("ERRO: Falha ao iniciar o BlueStacks.")
        status_queue.put("DONE")
        return
    abrir_jogo(configs['pacote_jogo'])
    status_queue.put("Ambiente pronto. Iniciando ciclos de busca.")
    time.sleep(5)
    while not stop_event.is_set():
        resultados_estado = procurar_multiplas_imagens(configs['caminhos_jornada'], configs['confianca'])
        time.sleep(1)
        caminho_jornada = configs['caminhos_jornada'][0]
        caminho_desafio = configs['caminhos_jornada'][1]
        caminho_batalhar = configs['caminhos_jornada'][2]
        caminho_tentarNovamente = configs['caminhos_jornada'][3]
        caminho_vitoria = configs['caminhos_jornada'][4]
        caminho_estatistica = configs['caminhos_jornada'][5]
        if resultados_estado.get(caminho_jornada):
            estado_atual = "PAGINA_INICIAL"
        elif resultados_estado.get(caminho_desafio):
            estado_atual = "PAGINA_INICIAL_JORNADA"
        elif resultados_estado.get(caminho_batalhar):
            estado_atual = "PAGINA_BATALHAR"
        elif resultados_estado.get(caminho_tentarNovamente):
            estado_atual = "PAGINA_DERROTA"
        elif resultados_estado.get(caminho_vitoria):
            status_queue.put("Vitória detectada! Salvando print...")
            clicar_na_base_da_imagem(resultados_estado.get(caminho_estatistica))
            time.sleep(3)
            salvar_print_vitoria()
            time.sleep(1)
            clique_no_emulador(92, 11)
            time.sleep(1)
            clicar_na_base_da_imagem(resultados_estado.get(caminho_vitoria))
            time.sleep(5)
        else:
            estado_atual = "DESCONHECIDO"
        # status_queue.put(f"Estado atual: {estado_atual}")
        
        if estado_atual == "PAGINA_INICIAL":
            status_queue.put("Na Página Inicial. Clicando...")
            posicao_clique = resultados_estado.get(caminho_jornada)
            clicar_na_base_da_imagem(posicao_clique)
            time.sleep(3)
        elif estado_atual == "PAGINA_INICIAL_JORNADA":
            status_queue.put("Na Página Jornada. Clicando...")
            posicao_clique = resultados_estado.get(caminho_desafio)
            clicar_na_base_da_imagem(posicao_clique)
            count += 1
            count_queue.put(count)
            time.sleep(5)
        elif estado_atual == "PAGINA_BATALHAR":
            status_queue.put("Na Página de Seleção. Clicando...")
            posicao_clique = resultados_estado.get(caminho_batalhar)
            clicar_na_base_da_imagem(posicao_clique)
            time.sleep(5)
        elif estado_atual == "PAGINA_DERROTA":
            status_queue.put("Na Página de Derrota. Clicando...")
            posicao_clique = resultados_estado.get(caminho_tentarNovamente)
            clicar_na_base_da_imagem(posicao_clique)
            time.sleep(3)
        elif estado_atual == "DESCONHECIDO":
            # status_queue.put("Nenhum estado conhecido detectado. Aguardando...")
            time.sleep(3)