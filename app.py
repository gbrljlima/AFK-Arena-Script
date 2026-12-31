import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import os
import config
from script import invocacao_ilimitada
from script import jornada_ilusoria
from script import obelisk_miner
from script import evento_natal
from auto_upgrades import melhorias_automaticas, natal_com_melhorias
import sys

if getattr(sys, 'frozen', False):
    # Logs e banco de dados ficam ao lado do .exe, não importa de onde ele foi aberto.
    os.chdir(os.path.dirname(sys.executable))

def resource_path(relative_path):
    try:
        # PyInstaller cria uma pasta temporária e armazena o caminho em _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Script")
        self.estrelas_escolhidas = ()
        self.modo_economico = True
        self.comprar_velocidade = True
        self.comprar_bombas = True
        self.contratos = False
        self.contratos_gastar = True
        self.gerir_bombas = True
        self.root.geometry("450x400")

        self.abas = ttk.Notebook(self.root)
        self.abas.pack(expand=True, fill="both")

        self.frame_invocacao = ttk.Frame(self.abas)
        self.frame_jornada = ttk.Frame(self.abas)
        self.frame_obelisk = ttk.Frame(self.abas)
        self.frame_natal = ttk.Frame(self.abas)

        self.abas.add(self.frame_invocacao, text="Invocação Ilimitada")
        self.abas.add(self.frame_jornada, text="Jornada Ilusória")
        self.abas.add(self.frame_obelisk, text="Obelisk Miner")
        self.abas.add(self.frame_natal, text="Evento de Natal")

        # --- CRIAÇÃO DOS WIDGETS ---
        self.fixa_frame = ttk.LabelFrame(self.frame_invocacao, text="Carta Fixa do Combo")
        self.fixa_frame.pack(pady=10, padx=10, fill="x")
        
        self.check_var_fixa = tk.BooleanVar(value=True)

        nome_amigavel_fixa = config.NOME_CARTA_FIXA.replace('.png', '').replace('_', ' ').title()
        chk_fixa = ttk.Checkbutton(self.fixa_frame, text=nome_amigavel_fixa, variable=self.check_var_fixa)
        chk_fixa.pack(anchor="w", padx=10)

        self.status_jornada_label = tk.Label(self.frame_jornada, text="Pronto para iniciar.", font=("Helvetica", 12))
        self.status_jornada_label.pack(side='top', pady=10)
        self.status_invocacao_label = tk.Label(self.frame_invocacao, text="Pronto para iniciar.", font=("Helvetica", 12))
        self.status_invocacao_label.pack(side='top', pady=10)
        self.status_obelisk_label = tk.Label(self.frame_obelisk, text="Pronto para iniciar.", font=("Helvetica", 12),
                                              wraplength=420)
        self.status_obelisk_label.pack(side='top', pady=10)
        self.status_natal_label = tk.Label(self.frame_natal, text="Pronto para iniciar.", font=("Helvetica", 12))
        self.status_natal_label.pack(side='top', pady=10)
        self.status_melhorias_label = self.status_natal_label     # as compras agora ficam na aba do Natal

        self.start_invocacao_button = ttk.Button(self.frame_invocacao, text="Iniciar", command=self.start_automation)
        self.start_invocacao_button.pack(side="left", padx=5, pady=5)
        self.start_jornada_button = ttk.Button(self.frame_jornada, text="Iniciar Jornada", command=self.start_automation_jornada)
        self.start_jornada_button.pack(padx=5, pady=10)
        self.start_obelisk_button = ttk.Button(self.frame_obelisk, text="Iniciar obelisk", command=self.start_automation_obelisk)
        self.start_obelisk_button.pack(padx=5, pady=10)
        # Estrela que o robô manda o jogo seguir (Ctrl+F). "Todas" reveza; "A do jogo" não mexe no que você deixou.
        tk.Label(self.frame_obelisk, text="Seguir estrela (Ctrl+F Stars):").pack()
        self.combo_estrela = ttk.Combobox(self.frame_obelisk, state='readonly', width=12,
                                          values=('A do jogo', 'Todas') + config.BASE_ESTRELAS)
        self.combo_estrela.set('A do jogo')
        self.combo_estrela.pack(pady=5)
        self.check_var_economico = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_economico,
                        text=f"Modo econômico: joga {config.BASE_SESSAO_MIN} min, fecha por {config.BASE_PAUSA_MIN} min"
                        ).pack(pady=5)
        self.check_var_bombas = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_bombas,
                        text="No modo econômico, gastar as bombas e fechar com a Cherry no Auto").pack()
        self.check_var_velocidade = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_velocidade,
                        text="Comprar velocidade 2x dos lootbugs (gasta gemas)").pack()
        self.check_var_bombas10 = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_bombas10,
                        text="Comprar recarga de bombas 10x dos lootbugs (gasta gemas)").pack()
        self.check_var_contratos = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_contratos,
                        text="Farmar contratos (fabrica as barras e vai ao andar que o contrato pede)").pack()
        self.check_var_contratos_gastar = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_obelisk, variable=self.check_var_contratos_gastar,
                        text="Gastar os pontos de contrato nas melhorias").pack()
        self.start_natal_button = ttk.Button(self.frame_natal, text="Iniciar evento de Natal", command=self.start_automation_natal)
        self.start_natal_button.pack(padx=5, pady=10)
        # Compras de melhorias dentro do Natal: o farm e as compras se alternam na mesma automação
        self.check_var_melhorias = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_natal, text="Comprar melhorias durante o farm",
                        variable=self.check_var_melhorias).pack(anchor="w", padx=20)
        linha_min = ttk.Frame(self.frame_natal)
        linha_min.pack(anchor="w", padx=20, pady=2)
        ttk.Label(linha_min, text="Comprar a cada").pack(side="left")
        self.minutos_farm_var = tk.StringVar(value="20")
        ttk.Spinbox(linha_min, from_=5, to=120, width=4, textvariable=self.minutos_farm_var).pack(side="left", padx=4)
        ttk.Label(linha_min, text="minutos de farm").pack(side="left")
        self.start_melhorias_button = ttk.Button(self.frame_natal, text="Só comprar melhorias (uma vez)",
                                                 command=self.start_automation_melhorias)
        self.start_melhorias_button.pack(padx=5, pady=10)

        self.count_label = ttk.Label(self.frame_jornada, text="Batalhas: 0", font=("Helvetica", 12))
        self.count_label.pack(pady=20)
        self.earlier_count_label = ttk.Label(self.frame_jornada, text="Ultima tentativa: 0", font=("Helvetica", 12))
        self.earlier_count_label.pack(pady=5)
        
        button_frame = ttk.Frame(root)
        button_frame.pack(pady=5)
        self.stop_button = ttk.Button(button_frame, text="Parar", command=self.stop_automation, state="disabled")
        self.stop_button.pack(side="bottom", padx=5)
        

        # --- Ferramentas de Comunicação ---
        self.status_queue = queue.Queue()
        self.count_queue = queue.Queue()
        self.current_count = 0
        self.stop_event = threading.Event()
        self.automation_thread = None
        self.process_queue()

    def get_configs(self):
        """Prepara um dicionário com todas as configurações para a thread."""
        caminho_fixa = resource_path(os.path.join(config.PASTA_IMAGENS, config.NOME_CARTA_FIXA))
        caminhos_raras = [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_NOMES_CARTAS_RARAS]
        raras_eu_quero = [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_NOME_DESEJO]
        caminhos_botoes = [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_BOTOES]
        caminhos_jornada = [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_JORNADA]
        caminhos_obelisk = [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_OBELISK]
        

        configs = {
            'pasta_imagens': config.PASTA_IMAGENS,
            'caminhos_botoes': caminhos_botoes,
            'caminho_fixa': caminho_fixa if self.check_var_fixa.get() else None,
            'caminhos_raras': caminhos_raras,
            'raras_eu_quero': raras_eu_quero,
            'imagens_a_procurar': ([caminho_fixa] if self.check_var_fixa.get() else []) + caminhos_raras + raras_eu_quero,
            'x_clique': config.X_CLIQUE,
            'y_clique': config.Y_CLIQUE,
            'confianca': config.CONFIANCA,
            'arquivo_db': config.ARQUIVO_DB,
            'caminho_bluestacks': config.CAMINHO_BLUESTACKS,
            'pacote_jogo': config.PACOTE_JOGO,
            'pacote_obelisk': config.PACOTE_OBELISK,
            'caminhos_jornada': caminhos_jornada,
            'caminhos_obelisk': caminhos_obelisk,
            'pasta_base': resource_path(os.path.join(config.PASTA_IMAGENS, config.PASTA_BASE)),
            'x_lootbug': resource_path(os.path.join(config.PASTA_IMAGENS, 'X_lootbug.png')),
            'base_minutos_freebie': config.BASE_MINUTOS_FREEBIE,
            'base_sessao_min': config.BASE_SESSAO_MIN if self.modo_economico else 0,
            'base_pausa_min': config.BASE_PAUSA_MIN,
            'base_sessao_max_min': config.BASE_SESSAO_MAX_MIN,
            'base_gerir_bombas': self.gerir_bombas,
            'pasta_contratos': resource_path(os.path.join(config.PASTA_IMAGENS, config.PASTA_CONTRATOS)),
            'base_contratos': self.contratos,
            'base_contratos_gastar': self.contratos_gastar,
            'base_contratos_seg': config.BASE_CONTRATOS_SEG,
            'base_contratos_seg_max': config.BASE_CONTRATOS_SEG_MAX,
            'base_gem_cheia': config.BASE_GEM_CHEIA,
            'base_comprar_velocidade': self.comprar_velocidade,
            'base_velocidade_preco_max': config.BASE_VELOCIDADE_PRECO_MAX,
            'base_comprar_bombas': self.comprar_bombas,
            'base_bombas_preco_max': config.BASE_BOMBAS_PRECO_MAX,
            'base_bombas_min': config.BASE_BOMBAS_MIN,
            'base_gemas_reserva': config.BASE_GEMAS_RESERVA,
            'base_velocidade_min': config.BASE_VELOCIDADE_MIN,
            'base_estrelas': self.estrelas_escolhidas,
            'base_primeira_estrela': config.BASE_ESTRELAS[0],
            'base_estrela_minutos': config.BASE_ESTRELA_MINUTOS,
            'caminhos_evento': [resource_path(os.path.join(config.PASTA_IMAGENS, nome)) for nome in config.LISTA_EVENTO_NATAL],
            'offset_arena': config.OFFSET_TOQUE_ARENA,
            'caminho_digitos': resource_path(os.path.join(config.PASTA_IMAGENS, config.IMG_DIGITOS)),
            'tab_snowflakes': resource_path(os.path.join(config.PASTA_IMAGENS, config.IMG_TAB_SNOWFLAKES)),
            'tab_rewards': resource_path(os.path.join(config.PASTA_IMAGENS, config.IMG_TAB_REWARDS)),
            'botao_evento': resource_path(os.path.join(config.PASTA_IMAGENS, config.LISTA_EVENTO_NATAL[3])),
            'max_compras': config.MAX_COMPRAS_POR_EXECUCAO,
            'margem_dano': config.MARGEM_DANO_ALVO,
            'usar_gema': config.USAR_BARRAS_DE_GEMA,
            'niveis_iniciais': dict(config.NIVEIS_INICIAIS),
            'boons': dict(config.BOONS),
            'usar_flocos': config.USAR_FLOCOS,
            'flocos_manual': config.FLOCOS_ACERTO_MANUAL,
            'custos_flocos': dict(config.CUSTOS_FLOCOS_INICIAIS),
            **{'flocos_' + k: resource_path(os.path.join(config.PASTA_IMAGENS, v)) for k, v in config.IMG_FLOCOS.items()},
            **{'refinery_' + k: resource_path(os.path.join(config.PASTA_IMAGENS, v)) for k, v in config.IMG_REFINERY.items()},
            **{'treino_' + k: resource_path(os.path.join(config.PASTA_IMAGENS, v)) for k, v in config.IMG_TREINO.items()},
            **{'maq_' + k: resource_path(os.path.join(config.PASTA_IMAGENS, v)) for k, v in config.IMG_MAQUINAS.items()},
            'usar_fila_barras': config.USAR_FILA_BARRAS,
            'pasta_corrompido': resource_path(os.path.join(config.PASTA_IMAGENS, config.PASTA_CORROMPIDO)),
            'corr_offset': config.CORR_OFFSET_TOQUE,
            'corr_toques': config.CORR_TOQUES,
            'corr_pausa': config.CORR_PAUSA,
            'corr_fim_evento': config.CORR_FIM_EVENTO,
            'corr_payback': config.CORR_PAYBACK,
            'corr_peso_moeda': config.CORR_PESO_MOEDA,
            'vigia_segundos': config.VIGIA_SEGUNDOS,
            'vigia_reaberturas': config.VIGIA_REABERTURAS,
            'caminho_google_play': resource_path(os.path.join(config.PASTA_IMAGENS, config.IMG_GOOGLE_PLAY)),
        }
        return configs

    def _botoes_iniciar(self):
        return [self.start_invocacao_button, self.start_jornada_button, self.start_obelisk_button,
                self.start_natal_button, self.start_melhorias_button]

    def _iniciar_automacao(self, alvo, nome):
        """Só uma automação por vez: todas mexem no mesmo emulador. Duas juntas se atrapalhavam (o loop
        do Obelisk fechava a tela do evento, o do evento reabria) e o Parar só alcançava a última."""
        ativa = getattr(self, 'automation_thread', None)
        if ativa is not None and ativa.is_alive():
            messagebox.showwarning(
                "Automação em andamento",
                "Já existe uma automação rodando. Clique em Parar, espere ela terminar e só então inicie outra: "
                "duas ao mesmo tempo disputam o mesmo emulador.")
            return
        # Event novo a cada execução: uma thread antiga ainda parada num sleep
        # continua com o Event antigo (já "set") e não é ressuscitada.
        self.stop_event = threading.Event()
        self.automacao_ativa = nome
        for b in self._botoes_iniciar():
            b.config(state="disabled")
        self.stop_button.config(state="normal")
        self.automation_thread = threading.Thread(target=alvo, args=(self,), daemon=True)
        self.automation_thread.start()

    def start_automation(self):
        self._iniciar_automacao(invocacao_ilimitada, 'invocacao')

    def start_automation_jornada(self):
        self._iniciar_automacao(jornada_ilusoria, 'jornada')

    def start_automation_obelisk(self):
        # Lido aqui, na thread da janela: o tkinter não pode ser usado pela thread da automação.
        escolha = self.combo_estrela.get()
        self.estrelas_escolhidas = {'A do jogo': (), 'Todas': config.BASE_ESTRELAS}.get(escolha, (escolha,))
        self.modo_economico = self.check_var_economico.get()
        self.comprar_velocidade = self.check_var_velocidade.get()
        self.comprar_bombas = self.check_var_bombas10.get()
        self.contratos = self.check_var_contratos.get()
        self.contratos_gastar = self.check_var_contratos_gastar.get()
        self.gerir_bombas = self.check_var_bombas.get()
        self._iniciar_automacao(obelisk_miner, 'obelisk')

    def start_automation_natal(self):
        if self.check_var_melhorias.get():
            try:
                minutos = max(5, min(120, int(self.minutos_farm_var.get())))
            except ValueError:
                minutos = 20
            self._iniciar_automacao(lambda app: natal_com_melhorias(app, minutos), 'natal')
        else:
            self._iniciar_automacao(evento_natal, 'natal')

    def start_automation_melhorias(self):
        self._iniciar_automacao(melhorias_automaticas, 'melhorias')

    def stop_automation(self):
        self.stop_event.set()
        self.start_jornada_button.config(state="normal")
        self.start_obelisk_button.config(state="normal")
        self.start_invocacao_button.config(state="normal")
        self.start_natal_button.config(state="normal")
        self.start_melhorias_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_natal_label.config(text="Script Parado")
        self.status_melhorias_label.config(text="Script Parado")

        self.status_jornada_label.config(text="Script Parado")
        self.status_invocacao_label.config(text="Script Parado")
        self.status_obelisk_label.config(text="Script Parado")

        self.earlier_count_label.config(text=f"Ultima tentativa: {self.current_count}")
        print(f"Botão Parar ativado")

    def process_queue(self):
        # 1. Processa todas as mensagens de STATUS de forma independente
        try:
            while True: # O while garante que ele leia todas as mensagens se chegarem várias juntas
                message = self.status_queue.get_nowait()
                
                if message == "DONE":
                    for b in self._botoes_iniciar():
                        b.config(state="normal")
                    self.stop_button.config(state="disabled")

                    if not self.status_natal_label.cget("text").startswith("ATENÇÃO"):   # não apaga o alerta
                        self.status_natal_label.config(text="Tarefa finalizada.")
                    self.status_invocacao_label.config(text="Tarefa finalizada.")
                    self.status_jornada_label.config(text="Tarefa finalizada.")
                    self.status_obelisk_label.config(text="Tarefa finalizada.")
                    
                    self.stop_event.set()
                else:
                    rotulo = {'jornada': self.status_jornada_label, 'invocacao': self.status_invocacao_label,
                              'obelisk': self.status_obelisk_label, 'natal': self.status_natal_label,
                              'melhorias': self.status_melhorias_label}.get(getattr(self, 'automacao_ativa', None))
                    if rotulo is not None:
                        rotulo.config(text=message)
        except queue.Empty:
            pass # Se não tiver status novo, não tem problema

        # 2. Processa os números do CONTADOR separadamente
        try:
            while True:
                count = self.count_queue.get_nowait()
                self.current_count = count
                self.count_label.config(text=f"Batalhas/Ciclos: {count}")
        except queue.Empty:
            pass # Se não tiver contagem nova, não tem problema

        # 3. Agenda a próxima verificação
        self.root.after(100, self.process_queue)


if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()
