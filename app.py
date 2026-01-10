import tkinter as tk
from tkinter import ttk
import threading
import queue
import os
import config
from script import invocacao_ilimitada
from script import jornada_ilusoria
import sys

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
        self.root.geometry("450x300")

        # --- CRIAÇÃO DOS WIDGETS ---
        self.fixa_frame = ttk.LabelFrame(root, text="Carta Fixa do Combo")
        self.fixa_frame.pack(pady=10, padx=10, fill="x")
        
        self.check_var_fixa = tk.BooleanVar(value=True)

        nome_amigavel_fixa = config.NOME_CARTA_FIXA.replace('.png', '').replace('_', ' ').title()
        chk_fixa = ttk.Checkbutton(self.fixa_frame, text=nome_amigavel_fixa, variable=self.check_var_fixa)
        chk_fixa.pack(anchor="w", padx=10)

        self.status_label = ttk.Label(root, text="Pronto para iniciar.", font=("Helvetica", 12))
        self.status_label.pack(pady=10)

        self.count_label = ttk.Label(root, text="Batalhas: 0", font=("Helvetica", 12))
        self.count_label.pack(pady=10)
        self.earlier_count_label = ttk.Label(root, text="Ultima tentativa: 0", font=("Helvetica", 12))
        self.earlier_count_label.pack(pady=20)
        
        button_frame = ttk.Frame(root)
        button_frame.pack(pady=5)
        self.start_button = ttk.Button(button_frame, text="Iniciar", command=self.start_automation)
        self.start_button.pack(side="left", padx=5)
        self.start_jornada_button = ttk.Button(button_frame, text="Iniciar Jornada", command=self.start_automation_jornada)
        self.start_jornada_button.pack(side="left", padx=5)
        self.stop_button = ttk.Button(button_frame, text="Parar", command=self.stop_automation, state="disabled")
        self.stop_button.pack(side="left", padx=5)
        

        # --- Ferramentas de Comunicação ---
        self.status_queue = queue.Queue()
        self.count_queue = queue.Queue()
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
            'caminhos_jornada': caminhos_jornada,
        }
        return configs

    def start_automation(self):
        self.stop_event.clear()
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        
        self.automation_thread = threading.Thread(
            target=invocacao_ilimitada,
            args=(self,),
            daemon=True
        )
        self.automation_thread.start()

    def start_automation_jornada(self):
        self.stop_event.clear()
        self.start_jornada_button.config(state="disabled")
        self.stop_button.config(state="normal")
        
        self.automation_thread = threading.Thread(
            target=jornada_ilusoria,
            args=(self,),
            daemon=True
        )
        self.automation_thread.start()

    def stop_automation(self):
        self.stop_event.set()
        self.start_jornada_button.config(state="enabled")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Script Parado")
        tries = self.count_queue.get_nowait();
        self.earlier_count_label.config(text=f"Ultima tentativa: {tries}")
        print(f"Botão Parar ativado")

    def process_queue(self):
        try:
            message = self.status_queue.get_nowait()
            count = self.count_queue.get_nowait()
            if message == "DONE":
                self.start_button.config(state="normal")
                self.stop_button.config(state="disabled")
                self.status_label.config(text="Tarefa finalizada.")
            else:
                self.status_label.config(text=message)
                self.count_label.config(text=f"Batalhas: {count}")
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.process_queue)


if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()
