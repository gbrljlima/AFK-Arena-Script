# automacao.py
# Este arquivo contém toda a lógica de automação, sem nenhuma interface.

import subprocess
import os
import struct
import time
import cv2
import numpy as np
import pyautogui
import sqlite3
import traceback
from datetime import date, datetime
from ppadb.client import Client as AdbClient
ADB_PORT = 5555 
ADB_PATH = r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe"
device = None
# --- Funções de Inicialização ---
def abrir_bluestacks(caminho_executavel):
    """Abre o BlueStacks minimizado e sem roubar o foco do usuário."""
    try:
        nome_processo = os.path.basename(caminho_executavel)
        # Verifica se o processo já está em execução
        verificacao = subprocess.run(['tasklist'], capture_output=True, text=True)
        if nome_processo in verificacao.stdout:
            print("BlueStacks já está em execução.")
            return True
        
        print("Iniciando BlueStacks minimizado...")
        
        # Configura as propriedades da janela no Windows
        startup_info = None
        if os.name == 'nt': # Verifica se é Windows
            startup_info = subprocess.STARTUPINFO()
            startup_info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup_info.wShowWindow = 7 # 7 = Abre minimizado e não rouba o foco do PC

        # Usa Popen passando as instruções de janela
        subprocess.Popen([caminho_executavel], startupinfo=startup_info)
        
        print("Aguardando o BlueStacks iniciar completamente (40 segundos)...")
        time.sleep(40)
        return True
        
    except FileNotFoundError:
        print(f"ERRO: Executável não encontrado em '{caminho_executavel}'.")
        return False
    except Exception as e:
        print(f"Erro inesperado ao abrir o BlueStacks: {e}")
        return False

# def fechar_bluestacks():
#     """Força o encerramento do BlueStacks."""
#     print("Encerrando o BlueStacks...")
#     try:
#         # /F = Força o encerramento (Force)
#         # /IM = Nome da imagem do processo (Image Name)
#         # /T = Mata os processos filhos associados (Tree)
#         subprocess.run(['taskkill', '/F', '/IM', 'HD-Player.exe', '/T'], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
#         print("BlueStacks fechado com sucesso.")
#     except Exception as e:
#         print(f"Erro ao tentar fechar o BlueStacks: {e}")
def fechar_jogo_seguro(nome_pacote):
    """Fecha apenas o jogo, mantendo o emulador ocioso para garantir o save."""
    global device
    
    if device is not None:
        try:
            print("Aguardando o jogo enviar o loot para o servidor (15s)...")
            time.sleep(15)
            
            print("Minimizando o jogo...")
            device.shell("input keyevent 3")
            time.sleep(5)
            
            print("Matando o processo do jogo no Android...")
            # Força a parada do jogo. Como o emulador continua aberto, 
            # o disco virtual vai salvar os arquivos perfeitamente.
            device.shell(f"am force-stop {nome_pacote}")
            print("Jogo fechado. O BlueStacks ficará ocioso aguardando o próximo ciclo.")
            
        except Exception as e:
            print(f"Aviso: Falha ao fechar o jogo: {e}")
    print("Encerrando o BlueStacks...")
    try:
        subprocess.run(['taskkill', '/F', '/IM', 'HD-Player.exe', '/T'], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        print("BlueStacks fechado com segurança.")
    except Exception as e:
        print(f"Erro ao tentar fechar o BlueStacks: {e}")
    # A conexão ADB antiga morreu junto com o emulador: força reconectar no próximo comando.
    device = None
    # O taskkill é assíncrono: espera o processo sumir de verdade, senão um
    # abrir_bluestacks() logo em seguida acha que ele "já está em execução".
    for _ in range(20):
        lista = subprocess.run(['tasklist'], capture_output=True, text=True).stdout
        if 'HD-Player.exe' not in lista:
            break
        time.sleep(1)

def is_jogo_aberto(nome_pacote):
    print(f"Verificando se '{nome_pacote}' já está em foco...")
    try:
        resultado_output = executar_adb("dumpsys window windows")
        if resultado_output:
            if isinstance(resultado_output, bytes):
                resultado_str = resultado_output.decode('utf-8', 'ignore')
            else:
                resultado_str = resultado_output
            # Olha só a linha do mCurrentFocus: o pacote pode aparecer em outras janelas sem estar em foco.
            for linha in resultado_str.splitlines():
                if "mCurrentFocus" in linha and nome_pacote in linha:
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
    print("Aguardando o jogo carregar (15 segundos)...")
    time.sleep(15)

# --- Funções de Interação com o ADB ---
def iniciar_servidor_adb():
    """Garante que o servidor ADB (do BlueStacks) esteja rodando."""
    try:
        # Tenta iniciar o servidor usando o executável específico do BlueStacks
        subprocess.run([ADB_PATH, "kill-server"], check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        subprocess.run([ADB_PATH, "start-server"], check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        print("Servidor ADB iniciado.")
    except Exception as e:
        print(f"Aviso: Não foi possível iniciar o servidor ADB automaticamente: {e}")

def conectar_device():
    """Gerencia a conexão com o emulador, ignorando dispositivos offline."""
    global device
    client = AdbClient(host="127.0.0.1", port=5037)
    
    try:
        # Força desconectar possíveis IPs que ficaram travados no status "offline"
        subprocess.run([ADB_PATH, "disconnect"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        
        # Conecta no emulador
        client.remote_connect("127.0.0.1", ADB_PORT)
        devices = client.devices()

        if not devices:
            print("ERRO: Nenhum dispositivo encontrado após tentar conectar.")
            return False

        # Testa os dispositivos para garantir que estão realmente ONLINE
        for d in devices:
            try:
                # Envia um comando inofensivo apenas para testar a comunicação
                d.shell("echo 1") 
                device = d
                print(f"Dispositivo conectado e ONLINE: {device.serial}")
                return True
            except Exception:
                print(f"Dispositivo {d.serial} está na lista, mas encontra-se offline.")
                continue # Tenta o próximo dispositivo da lista

        print("ERRO: Não foi possível se comunicar com nenhum emulador online.")
        device = None
        return False
            
    except RuntimeError:
        # Cai aqui se o daemon (servidor) do ADB não estiver rodando
        iniciar_servidor_adb()
        
        # Tenta conectar apenas mais uma vez após reiniciar o servidor para evitar loop infinito
        try:
            client.remote_connect("127.0.0.1", ADB_PORT)
            devices = client.devices()
            if devices:
                d = devices[0]
                d.shell("echo 1")
                device = d
                print(f"Dispositivo conectado na segunda tentativa: {device.serial}")
                return True
        except Exception:
            pass
            
        return False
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
    executar_adb(f"input swipe {x} {y} {x} {y} 100")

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
def procurar_multiplas_imagens(lista_de_caminhos, confianca, grayscale=True):
    screenshot_path = tirar_screenshot_emulador()
    if not screenshot_path:
        return {}

    resultados = {}
    for caminho_imagem in lista_de_caminhos:
        try:
            # grayscale=True ignora variações de cor; use False quando a cor importa
            # (ex.: botão Claim ativo = verde, desabilitado = cinza)
            resultados[caminho_imagem] = pyautogui.locate(caminho_imagem, screenshot_path, confidence=confianca, grayscale=grayscale)
            
            if resultados[caminho_imagem] is not None:
                print(f"-> SUCESSO: Imagem '{os.path.basename(caminho_imagem)}' encontrada!")
                
        except pyautogui.ImageNotFoundException:
            # PyAutoGUI mais recente lança esse erro quando simplesmente não acha a imagem (normal)
            resultados[caminho_imagem] = None
        except Exception as e:
            # Se cair aqui, é um ERRO REAL (ex: falta de OpenCV, caminho da imagem errado, arquivo corrompido)
            print(f"!!! ERRO CRÍTICO ao processar '{os.path.basename(caminho_imagem)}': {e}")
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
            # clicar_na_base_da_imagem(resultados_estado.get(caminho_estatistica))
            # time.sleep(3)
            # salvar_print_vitoria()
            # time.sleep(1)
            # clique_no_emulador(92, 11)
            # time.sleep(1)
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
    status_queue.put("DONE")
# Ordem das imagens em config.LISTA_OBELISK (usado só para dar nome a cada uma)
NOMES_OBELISK = ('loja', 'lootbug1', 'lootbug2', 'claim', 'close', 'confirm', 'x')


def tamanho_tela():
    """Lê a resolução REAL da tela atual pelo cabeçalho do PNG do screenshot.

    (`wm size` não serve: no BlueStacks devolve 1920x1080 mesmo com o jogo em retrato.)
    Padrão 1080x1920 se não conseguir."""
    try:
        if device is None:
            conectar_device()
        dados = device.screencap()
        if dados[:8] == b'\x89PNG\r\n\x1a\n':
            largura, altura = struct.unpack('>II', dados[16:24])
            return largura, altura
    except Exception as e:
        print(f"Aviso: não consegui ler o tamanho da tela: {e}")
    return 1080, 1920


def tela_de_compra_aberta(configs):
    """True se a folha de compra do Google Play está na tela.

    Duas checagens: janela em foco do pacote com.android.vending (rápida) e, se não
    pegar, o template do logo "Google Play" no screenshot."""
    saida = executar_adb("dumpsys window windows")
    if saida:
        for linha in str(saida).splitlines():
            if "mCurrentFocus" in linha and "com.android.vending" in linha:
                return True
    achou = procurar_multiplas_imagens([configs['caminho_google_play']], 0.8)
    return bool(achou.get(configs['caminho_google_play']))


def cancelar_compra_se_aberta(configs, status_queue):
    """Guarda contra compras acidentais: se a folha de compra abriu, cancela com Voltar.

    Nunca desliza o botão de compra. Retorna True se havia uma compra aberta."""
    if not tela_de_compra_aberta(configs):
        return False
    status_queue.put("ATENÇÃO: tela de compra detectada! Cancelando com Voltar...")
    print("!!! Tela de compra do Google Play detectada; enviando Voltar.")
    for _ in range(3):
        executar_adb("input keyevent 4")
        time.sleep(2)
        if not tela_de_compra_aberta(configs):
            break
    return True


def rolar_loja(largura, altura, para_baixo=True):
    """Rola a loja com um swipe colado na borda esquerda.

    A loja tem cards de compra com dinheiro real ocupando quase toda a largura: um
    swipe no meio da tela pode ser lido como toque neles. Na borda (x≈1% da largura)
    só existem rótulos/faixas decorativas."""
    x = max(3, int(largura * 0.01))
    topo, base = int(altura * 0.25), int(altura * 0.70)
    inicio, fim = (base, topo) if para_baixo else (topo, base)
    executar_adb(f"input swipe {x} {inicio} {x} {fim} 500")


def _coletar_claim(img, configs, status_queue, stop_event):
    """Abre a loja, rola até o Claim e clica. Retorna True se clicou no Claim."""
    conf = configs['confianca']
    # O Claim é verde quando ativo e cinza quando em cooldown; em tons de cinza os dois
    # casam. Por isso as buscas do Claim usam cor e confiança alta.
    conf_claim = max(conf, 0.8)
    largura, altura = tamanho_tela()
    for tentativa in range(1, 4):
        status_queue.put("Procurando o botão Claim...")
        tela = procurar_multiplas_imagens([img['claim']], conf_claim, grayscale=False)
        rolagens = 0
        while not tela.get(img['claim']) and rolagens < 10 and not stop_event.is_set():
            rolar_loja(largura, altura)
            time.sleep(2)  # espera o movimento do swipe terminar
            if cancelar_compra_se_aberta(configs, status_queue):
                return False  # algo abriu uma compra: aborta a rotina da loja
            tela = procurar_multiplas_imagens([img['claim']], conf_claim, grayscale=False)
            rolagens += 1
        claim = tela.get(img['claim'])
        if not claim or stop_event.is_set():
            return False

        status_queue.put(f"Claim encontrado! Clicando (tentativa {tentativa})...")
        clicar_na_base_da_imagem(claim)
        time.sleep(3)
        if cancelar_compra_se_aberta(configs, status_queue):
            return False  # o "Claim" era na verdade um botão de compra

        # Pode aparecer um popup de confirmação; se aparecer, confirma.
        apos = procurar_multiplas_imagens([img['confirm']], conf)
        apos.update(procurar_multiplas_imagens([img['claim']], conf_claim, grayscale=False))
        if apos.get(img['confirm']):
            clicar_na_base_da_imagem(apos[img['confirm']])
            time.sleep(2)
            apos = procurar_multiplas_imagens([img['claim']], conf_claim, grayscale=False)
        if not apos.get(img['claim']):
            return True  # o botão sumiu: coleta feita
        status_queue.put("Claim ainda visível após o clique, tentando de novo...")
    status_queue.put("Aviso: Claim continuou visível após 3 cliques; seguindo mesmo assim.")
    return True


def obelisk_miner(app_instance):
    status_queue = app_instance.status_queue
    try:
        _obelisk_loop(app_instance)
    except Exception as e:
        print(f"ERRO no obelisk_miner: {e}")
        traceback.print_exc()
        status_queue.put(f"ERRO: {e}")
    finally:
        # Garante que a UI sempre libera o botão Iniciar, mesmo se a thread quebrar.
        status_queue.put("DONE")


def _obelisk_loop(app_instance):
    status_queue = app_instance.status_queue
    stop_event = app_instance.stop_event
    configs = app_instance.get_configs()
    conf = configs['confianca']

    caminhos = configs['caminhos_obelisk']
    if len(caminhos) != len(NOMES_OBELISK):
        raise ValueError("LISTA_OBELISK não bate com NOMES_OBELISK em script.py")
    img = dict(zip(NOMES_OBELISK, caminhos))

    status_queue.put("Iniciando ambiente...")
    if not abrir_bluestacks(configs['caminho_bluestacks']):
        status_queue.put("ERRO: Falha ao iniciar o BlueStacks.")
        return
    abrir_jogo(configs['pacote_obelisk'])

    desconhecidos = 0
    while not stop_event.is_set():
        # O estado é recalculado do zero a cada iteração: nada fica "preso" do ciclo anterior.
        if cancelar_compra_se_aberta(configs, status_queue):
            time.sleep(2)
            continue
        res = procurar_multiplas_imagens(caminhos, conf)
        time.sleep(1)

        if res.get(img['confirm']):
            estado = "CONFIRM"
        elif res.get(img['close']):
            estado = "CLOSE"
        elif res.get(img['lootbug1']) or res.get(img['lootbug2']):
            estado = "LOOTBUG"
        elif res.get(img['loja']):
            estado = "LOJA"
        elif res.get(img['x']):
            estado = "FECHAR_X"
        else:
            estado = "DESCONHECIDO"

        if estado != "DESCONHECIDO":
            desconhecidos = 0

        if estado in ("CONFIRM", "CLOSE", "FECHAR_X"):
            chave = {"CONFIRM": "confirm", "CLOSE": "close", "FECHAR_X": "x"}[estado]
            status_queue.put(f"Fechando popup ({chave})...")
            clicar_na_base_da_imagem(res.get(img[chave]))
            time.sleep(3)

        elif estado == "LOOTBUG":
            status_queue.put("Lootbug encontrado. Clicando...")
            clicar_na_base_da_imagem(res.get(img['lootbug1']) or res.get(img['lootbug2']))
            # O X que aparece depois é tratado no próprio loop (estado FECHAR_X).
            time.sleep(3)

        elif estado == "LOJA":
            status_queue.put("Na Loja. Clicando...")
            clicar_na_base_da_imagem(res.get(img['loja']))
            time.sleep(5)  # espera a loja abrir completamente

            if not _coletar_claim(img, configs, status_queue, stop_event):
                if stop_event.is_set():
                    break
                status_queue.put("Claim não encontrado. Nova tentativa em 1 min...")
                if stop_event.wait(60):
                    break
                continue

            status_queue.put("Fechando o jogo com segurança...")
            fechar_jogo_seguro(configs['pacote_obelisk'])

            espera_interrompida = False
            minutos = configs.get('minutos_obelisk', 40)
            for minuto_atual in range(minutos, 0, -1):
                status_queue.put(f"Pausa: Retorna em {minuto_atual} min...")
                if stop_event.wait(60):
                    espera_interrompida = True
                    break
            if espera_interrompida or stop_event.is_set():
                status_queue.put("Espera cancelada pelo usuário.")
                break

            status_queue.put("Tempo esgotado! Reabrindo o Obelisk...")
            if not abrir_bluestacks(configs['caminho_bluestacks']):
                status_queue.put("ERRO: Falha ao reabrir o BlueStacks.")
                break
            abrir_jogo(configs['pacote_obelisk'])
            time.sleep(10)  # pausa curta só pro jogo voltar à tela inicial

        else:  # DESCONHECIDO
            desconhecidos += 1
            # Normal quando a recompensa ainda não está pronta: o Loja.png só casa com o
            # ícone da loja COM a bolinha de notificação.
            status_queue.put(f"Aguardando a Loja ficar disponível... ({desconhecidos})")
            if desconhecidos == 10:
                # Guarda a tela uma vez por sequência, para conferir os templates (Loja.png etc.)
                try:
                    os.makedirs("debug_obelisk", exist_ok=True)
                    destino = os.path.join("debug_obelisk", f"desconhecida_{datetime.now().strftime('%H-%M-%S')}.png")
                    with open(destino, "wb") as f:
                        f.write(device.screencap())
                    print(f"Tela desconhecida salva em {destino}")
                except Exception as e:
                    print(f"Falha ao salvar tela desconhecida: {e}")
            time.sleep(3)


# ===================== Evento de Natal (Obelisk Miner) =====================
# Ordem das imagens em config.LISTA_EVENTO_NATAL (só dá nome a cada uma)
NOMES_EVENTO = ('bola', 'leite', 'arena', 'botao', 'pao', 'presente', 'sino', 'bola_d', 'leite_d', 'sino_d')
_cache_templates = {}


def _template(caminho):
    if caminho not in _cache_templates:
        t = cv2.imread(caminho)
        if t is None:
            raise FileNotFoundError(f"Template não encontrado: {caminho}")
        _cache_templates[caminho] = t
    return _cache_templates[caminho]


def screenshot_array():
    """Screenshot do emulador direto em memória (BGR), sem gravar em disco."""
    global device
    if device is None and not conectar_device():
        return None
    try:
        return cv2.imdecode(np.frombuffer(device.screencap(), np.uint8), cv2.IMREAD_COLOR)
    except Exception as e:
        print(f"Erro ao capturar a tela: {e}")
        device = None
        return None


def achar_template(img, caminho, limiar=0.8, y0=0, y1=None, distancia_min=40):
    """Centros (x, y) de todas as ocorrências do template na faixa vertical y0..y1."""
    t = _template(caminho)
    faixa = img[y0:y1]
    if faixa.shape[0] < t.shape[0] or faixa.shape[1] < t.shape[1]:
        return []
    r = cv2.matchTemplate(faixa, t, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(r >= limiar)
    centros = []
    for _, x, y in sorted(zip(r[ys, xs], xs, ys), reverse=True):
        cx, cy = int(x + t.shape[1] // 2), int(y + y0 + t.shape[0] // 2)
        if all((cx - a) ** 2 + (cy - b) ** 2 > distancia_min ** 2 for a, b in centros):
            centros.append((cx, cy))
    return centros


def achar_flocos(img, y0=330, y1=1430):
    """Flocos de neve caindo. O template não serve (eles giram e mudam de tamanho),
    então detecta por cor: ciano claro, em manchas grandes."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= 85) & (h <= 105) & (s >= 60) & (s <= 200) & (v >= 225)).astype(np.uint8) * 255
    m[:y0] = 0
    m[y1:] = 0
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    return [(int(cen[i][0]), int(cen[i][1])) for i in range(1, n) if st[i][4] > 1500]


def achar_manchas_douradas(img, y0=366, y1=1425, x0=160, x1=920):
    """Manchas grandes e arredondadas de dourado vivo dentro da arena (candidatas a RECURSO DOURADO).
    Só serve para descobrir sprites novos: o robô salva o recorte quando nenhum template o reconhece.
    Retorna (x, y, largura, altura) de cada mancha."""
    hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 0] >= 15) & (hsv[..., 0] <= 35) & (hsv[..., 1] >= 150) & (hsv[..., 2] >= 200)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))     # tira letras finas ("+12 coins")
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in st[i])
        if area >= 700 and 36 <= w <= 100 and 36 <= h <= 100 and 0.6 <= w / h <= 1.6:
            out.append((int(cen[i][0]) + x0, int(cen[i][1]) + y0, w, h))
    return out


def _pixels_ouro(img, cx, cy, r=32):
    """Quantos pixels dourados vivos há num quadrado de 2r ao redor de (cx, cy)."""
    hsv = cv2.cvtColor(img[max(0, cy - r):cy + r, max(0, cx - r):cx + r], cv2.COLOR_BGR2HSV)
    return int(((hsv[..., 0] >= 15) & (hsv[..., 0] <= 35) & (hsv[..., 1] >= 150) & (hsv[..., 2] >= 200)).sum())


def toque_longo(x, y, repeticoes=1, ms=70):
    """Toque mantido (o jogo ignora toques instantâneos). Várias repetições num comando só."""
    cmd = " ; ".join([f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {ms}"] * repeticoes)
    executar_adb(cmd)


def fechar_popup_de_abertura(img, configs):
    """Fecha os popups que o jogo mostra ao abrir: 'Offline Gains' (botão vermelho Confirm) e, em seguida,
    o resumo dos ganhos (botão vermelho Close). Os dois botões ficam no mesmo lugar, no pé da tela, e
    cobrem o mapa: sem isso o robô esperava o botão do evento para sempre (perdeu uma noite inteira assim).
    Chame só quando nem a arena nem o botão do evento aparecem. Retorna True se tocou em algum botão."""
    caminhos = dict(zip(NOMES_OBELISK, configs['caminhos_obelisk']))
    for chave in ('confirm', 'close'):
        achados = achar_template(img, caminhos[chave], 0.85, y0=1650, y1=1900)
        if achados:
            cx, cy = achados[0]
            print(f"Popup de abertura ({chave}) em ({cx}, {cy}); fechando...")
            toque_longo(cx, cy, ms=100)
            time.sleep(3)
            return True
    return False


class Vigia:
    """Percebe quando o robô perdeu o evento de vista (tela nova, popup, emulador fechado). Antes ele só
    esperava, às vezes a noite inteira. Agora salva a tela, avisa e reabre o jogo; se não adiantar, desiste."""

    def __init__(self, segundos, reaberturas):
        self.segundos, self.limite = segundos, reaberturas
        self.desde, self.reaberturas, self.desistiu = None, 0, False

    def ok(self):
        self.desde, self.reaberturas = None, 0

    def falhou(self, img, configs, status_queue):
        """Chame a cada vez que o evento não for achado. Retorna False quando é hora de parar."""
        agora = time.time()
        if self.desde is None:
            self.desde = agora
        if agora - self.desde < self.segundos:
            return True
        self.desde = None
        self._registrar(img)
        if self.reaberturas >= self.limite:
            self.desistiu = True
            status_queue.put("ATENÇÃO: evento não encontrado mesmo reabrindo o jogo. Parei; veja debug_evento/.")
            return False
        self.reaberturas += 1
        status_queue.put(f"ATENÇÃO: evento sumiu. Reabrindo o jogo ({self.reaberturas}/{self.limite})...")
        if not abrir_bluestacks(configs['caminho_bluestacks']):
            return True
        executar_adb("input keyevent 3")          # minimiza antes de fechar, para o jogo salvar
        time.sleep(5)
        executar_adb(f"am force-stop {configs['pacote_obelisk']}")
        time.sleep(2)
        abrir_jogo(configs['pacote_obelisk'])
        return True

    @staticmethod
    def _registrar(img):
        os.makedirs("debug_evento", exist_ok=True)
        nome = f"{datetime.now():%Y-%m-%d_%H-%M-%S}"
        with open(os.path.join("debug_evento", "log.txt"), "a", encoding="utf-8") as f:
            f.write(f"{nome} evento não encontrado ({'sem imagem do emulador' if img is None else 'tela salva'})\n")
        if img is not None and len(os.listdir("debug_evento")) < 40:
            cv2.imwrite(os.path.join("debug_evento", nome + ".png"), img)
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass


def achar_botao_evento(img, configs):
    """Botão do evento no mapa principal, no modo normal (ciano) ou no Corrupted Mode (roxo)."""
    import corrompido
    pos = achar_template(img, configs['botao_evento'], 0.85)
    return pos[0] if pos else corrompido.botao_evento(img, configs)


def evento_natal(app_instance):
    status_queue = app_instance.status_queue
    try:
        _evento_natal_loop(app_instance)
    except Exception as e:
        print(f"ERRO no evento_natal: {e}")
        traceback.print_exc()
        status_queue.put(f"ERRO: {e}")
    finally:
        status_queue.put("DONE")


def _evento_natal_loop(app_instance):
    import corrompido                       # aqui dentro: corrompido.py importa este módulo
    status_queue = app_instance.status_queue
    stop_event = app_instance.stop_event
    configs = app_instance.get_configs()
    ev = dict(zip(NOMES_EVENTO, configs['caminhos_evento']))
    offset = configs['offset_arena']

    status_queue.put("Iniciando ambiente...")
    if not abrir_bluestacks(configs['caminho_bluestacks']):
        status_queue.put("ERRO: Falha ao iniciar o BlueStacks.")
        return
    abrir_jogo(configs['pacote_obelisk'])

    flocos_clicados = 0
    recursos_coletados = 0
    alvo = None            # (tipo, posição) do recurso em coleta
    toques_no_alvo = 0
    ultima_guarda = 0.0
    sem_arena = 0
    ignorados = []         # (x, y, até quando): itens abandonados, para não ficar preso neles
    candidatos_dourados = []   # [x, y, visto desde, já salvo]: manchas douradas sem template
    vigia = getattr(app_instance, 'vigia', None) or Vigia(configs['vigia_segundos'], configs['vigia_reaberturas'])

    while not stop_event.is_set():
        # Guarda contra compras acidentais, a cada ~10 s.
        if time.time() - ultima_guarda > 10:
            ultima_guarda = time.time()
            if cancelar_compra_se_aberta(configs, status_queue):
                continue

        img = screenshot_array()
        if img is None:
            if not vigia.falhou(None, configs, status_queue):
                return
            time.sleep(2)
            continue

        # 0) Corrupted Mode (depois da onda 100): outra tela, outro farm.
        abas = corrompido.abas_visiveis(img, configs)
        if abas and corrompido.evento_corrompido(img):
            alvo = None
            if not corrompido.na_luta(img, configs):
                status_queue.put("Voltando para a aba Fight...")
                toque_longo(*corrompido.ABA_FIGHT, ms=100)
                if not vigia.falhou(img, configs, status_queue):
                    return
                stop_event.wait(2)
                continue
            vigia.ok()
            tocados = corrompido.coletar(img, configs)
            recursos_coletados += tocados
            status_queue.put(f"Corrupted Mode: {tocados} minérios na tela | tocados no total: {recursos_coletados}")
            stop_event.wait(configs['corr_pausa'])
            continue

        # 1) Estamos na arena do evento?
        if not achar_template(img, ev['arena'], 0.85, y0=1400, y1=1530):
            alvo = None
            if not vigia.falhou(img, configs, status_queue):
                return
            botao = None if abas else achar_botao_evento(img, configs)
            if botao:
                status_queue.put("Abrindo o evento...")
                toque_longo(botao[0], botao[1], ms=100)
                time.sleep(3)
            elif fechar_popup_de_abertura(img, configs):
                status_queue.put("Fechando popup de abertura do jogo (Offline Gains)...")
            else:
                sem_arena += 1
                status_queue.put(f"Aguardando o mapa principal ou o evento... ({sem_arena})")
                time.sleep(2)
            continue
        sem_arena = 0
        vigia.ok()

        # 2) Flocos de neve têm prioridade: caem rápido. Toque no ponto exato.
        flocos = achar_flocos(img)
        if flocos:
            for x, y in flocos[:2]:
                toque_longo(x, y, ms=60)
                flocos_clicados += 1
            status_queue.put(f"Coletando... flocos tocados: {flocos_clicados} | recursos: {recursos_coletados}")
            continue

        # 3) Recursos parados (bolas e copos): ~90 px abaixo do item.
        itens = [('bola', p) for p in achar_template(img, ev['bola'], 0.8, y0=366, y1=1425)]
        itens += [('leite', p) for p in achar_template(img, ev['leite'], 0.8, y0=366, y1=1425)]
        itens += [('pao', p) for p in achar_template(img, ev['pao'], 0.8, y0=366, y1=1425)]
        itens += [('presente', p) for p in achar_template(img, ev['presente'], 0.8, y0=366, y1=1425)]
        itens += [('sino', p) for p in achar_template(img, ev['sino'], 0.8, y0=366, y1=1425)]
        # Recursos DOURADOS (rendem 5x) vêm primeiro. Já vimos a bola dourada; os outros tipos ainda
        # não apareceram: manchas douradas sem template são salvas em debug_dourados/ para virar template.
        dourados = [('bola_d', p) for p in achar_template(img, ev['bola_d'], 0.8, y0=366, y1=1425)]
        # Leite e sino dourados: o template do dourado também casa com o comum (0,86-0,90), então só vale
        # se o sprite tiver ouro de verdade (600+ pixels dourados contra no máximo ~50 no comum).
        for nome in ('leite_d', 'sino_d'):
            dourados += [(nome, p) for p in achar_template(img, ev[nome], 0.75, y0=366, y1=1425)
                         if _pixels_ouro(img, p[0], p[1]) >= 250]
        # O presente também é prioridade, logo depois dos dourados.
        presentes = [('presente', p) for p in achar_template(img, ev['presente'], 0.8, y0=366, y1=1425)]
        # Efeitos de golpe também são dourados, mas somem em menos de 1 s: só vale a mancha que PERMANECE
        # no mesmo lugar por 3 s (recurso parado).
        agora = time.time()
        novos = []
        for cx, cy, w, h in achar_manchas_douradas(img):
            if any(abs(cx - p[0]) < 45 and abs(cy - p[1]) < 45 for _, p in dourados):
                continue
            ant = next((c for c in candidatos_dourados if abs(c[0] - cx) < 25 and abs(c[1] - cy) < 25), None)
            novos.append([cx, cy, ant[2] if ant else agora, ant[3] if ant else False])
        candidatos_dourados = novos
        for c in candidatos_dourados:
            if not c[3] and agora - c[2] >= 3.0:
                c[3] = True
                pasta = 'debug_dourados'
                os.makedirs(pasta, exist_ok=True)
                if len(os.listdir(pasta)) < 40:
                    cv2.imwrite(os.path.join(pasta, f"{datetime.now():%H%M%S}_{c[0]}x{c[1]}.png"),
                                img[max(0, c[1] - 60):c[1] + 60, max(0, c[0] - 60):c[0] + 60])
                    print(f"Mancha dourada desconhecida e parada em ({c[0]}, {c[1]}): recorte salvo em {pasta}/")
        prioritarios = dourados + presentes
        # Item comum no mesmo lugar de um prioritário é o mesmo sprite (ex.: sino dourado casa com o sino comum).
        itens = [i for i in itens if i[0] != 'presente'
                 and not any(abs(i[1][0] - p[0]) < 45 and abs(i[1][1] - p[1]) < 45 for _, p in prioritarios)]
        itens = prioritarios + itens
        # Só itens cuja posição tocada (y + offset) fica dentro da arena (e que não foram abandonados há pouco).
        itens = [i for i in itens if 400 <= i[1][1] <= 1300]
        ignorados = [g for g in ignorados if g[2] > time.time()]
        itens = [i for i in itens if not any(abs(i[1][0] - g[0]) < 60 and abs(i[1][1] - g[1]) < 60 for g in ignorados)]

        if alvo:  # segue o alvo atual (a arena rola devagar)
            proximos = [i for i in itens if i[0] == alvo[0] and abs(i[1][0] - alvo[1][0]) < 30
                        and abs(i[1][1] - alvo[1][1]) < 220]
            if proximos:
                alvo = min(proximos, key=lambda i: abs(i[1][1] - alvo[1][1]))
            else:
                recursos_coletados += 1
                alvo, toques_no_alvo = None, 0
        if not alvo and itens:
            alvo = itens[0]
            toques_no_alvo = 0
        if alvo:
            x, y = alvo[1]
            toque_longo(x, y + offset, repeticoes=3)
            toques_no_alvo += 3
            if toques_no_alvo > 90:   # não está saindo: abandona este item (e o ignora por 45 s)
                ignorados.append((x, y, time.time() + 45))
                alvo, toques_no_alvo = None, 0
            status_queue.put(f"Coletando... flocos tocados: {flocos_clicados} | recursos: {recursos_coletados}")
        else:
            time.sleep(0.3)
