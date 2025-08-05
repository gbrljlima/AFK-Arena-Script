# automacao.py
# Este arquivo contém toda a lógica de automação, sem nenhuma interface.

import subprocess
import os
import time
import pyautogui
import sqlite3
from datetime import date
import config

# --- Funções de Interação com o ADB ---
def executar_adb(comando):
    try:
        resultado = subprocess.run(['adb'] + comando.split(), check=True, capture_output=True)
        return resultado.stdout
    except FileNotFoundError:
        print("ERRO: O comando 'adb' não foi encontrado.")
        return None
    except subprocess.CalledProcessError as e:
        print(f"Erro ao executar comando ADB: {e.stderr.decode('utf-8', 'ignore')}")
        print("conectando ao emulador...")
        try:
            subprocess.run(['adb', 'connect', 'localhost:5555'], check=True)
            print("Emulador conectado com sucesso.")
        except subprocess.CalledProcessError:
            print("Falha ao conectar ao emulador.")
        return None

def clique_no_emulador(x, y):
    print(f"ADB: Simulando clique em ({x}, {y})")
    executar_adb(f"shell input tap {x} {y}")

def tirar_screenshot_emulador(caminho_salvar='tela_emulador.png'):
    dados_imagem = executar_adb("exec-out screencap -p")
    if dados_imagem:
        with open(caminho_salvar, 'wb') as f:
            f.write(dados_imagem)
        return caminho_salvar
    print("Falha ao tirar screenshot do emulador.")
    return None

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
    estado_atual = "PAGINA_INICIAL"

    ciclos = 0
    while not stop_event.is_set():
        if estado_atual == "PAGINA_INICIAL":
            status_queue.put("Procurando....")
            screenshot = procurar_multiplas_imagens(configs['caminhos_botoes'], configs['confianca'])
            
            caminho_botao_alvo = os.path.join(configs['pasta_imagens'], 'IconeEvcIlimit.png')
            posicao = screenshot.get(caminho_botao_alvo)

            if posicao:
                centro_botao = pyautogui.center(posicao)
                clique_no_emulador(centro_botao.x, centro_botao.y)
                time.sleep(2)
            estado_atual = "PAGINA_INICIAL_EVOCACAO_ILIMITADA"
        elif estado_atual == "PAGINA_INICIAL_EVOCACAO_ILIMITADA":
            status_queue.put("Na Página inicial de Evocação Ilimitada...")
            screenshot = procurar_multiplas_imagens(configs['caminhos_botoes'], configs['confianca'])

            caminho_botao_alvo = os.path.join(configs['pasta_imagens'], 'EvocarIlimit.png')
            posicao = screenshot.get(caminho_botao_alvo)
            if posicao:
                centro_botao = pyautogui.center(posicao)
                clique_no_emulador(centro_botao.x, centro_botao.y)
                time.sleep(2)
            estado_atual = "PAGINA_EVOCACAO_ILIMITADA"
        elif estado_atual == "PAGINA_EVOCACAO_ILIMITADA":
            status_queue.put("Na Página de Evocação Ilimitada...")
            ciclos += 1
            status_queue.put(f"Iniciando ciclo #{ciclos}...")
            if ciclos == 1:
                extra = procurar_multiplas_imagens(configs['caminhos_botoes'], configs['confianca'])
                if extra:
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
