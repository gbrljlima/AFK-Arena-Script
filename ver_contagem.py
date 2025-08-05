# Em ver_contagem.py
import sqlite3
from datetime import date

ARQUIVO_DB = 'contagem_cartas.db'
conn = sqlite3.connect(ARQUIVO_DB)
# O row_factory abaixo ajuda a acessar os resultados como um dicionário (mais fácil)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# --- Relatório 1: Contagem de HOJE ---
data_de_hoje = date.today().strftime('%Y-%m-%d')
print(f"--- Contagem de Hoje ({data_de_hoje}) ---")
cursor.execute("SELECT * FROM cartas WHERE data = ? ORDER BY contagem DESC", (data_de_hoje,))
resultados_hoje = cursor.fetchall()

if not resultados_hoje:
    print("Nenhuma carta registrada hoje.")
else:
    for linha in resultados_hoje:
        print(f"Carta: {linha['nome_carta']} | Encontrada: {linha['contagem']} vezes")

print("\n" + "="*40 + "\n")

# --- Relatório 2: Contagem TOTAL (somando todos os dias) ---
print("--- Contagem Total (Todos os Dias) ---")
# Usando SUM() e GROUP BY para somar as contagens da mesma carta de dias diferentes
cursor.execute("SELECT nome_carta, SUM(contagem) as contagem_total FROM cartas GROUP BY nome_carta ORDER BY contagem_total DESC")
resultados_totais = cursor.fetchall()

if not resultados_totais:
    print("Nenhuma carta registrada.")
else:
    for linha in resultados_totais:
        print(f"Carta: {linha['nome_carta']} | Total: {linha['contagem_total']} vezes")

cursor.execute("SELECT ciclos, data FROM contagem ORDER BY data DESC")
resultados_ciclos = cursor.fetchall()
print("\n" + "="*40 + "\n")
if not resultados_ciclos:
    print("Nenhum ciclo registrado.")
else:
    for linha in resultados_ciclos:
        print(f"Ciclos: {linha['ciclos']} | Data: {linha['data']}")

conn.close()