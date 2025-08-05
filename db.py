import sqlite3

ARQUIVO_DB = 'contagem_cartas.db'
conn = sqlite3.connect(ARQUIVO_DB)
cursor = conn.cursor()

# A nova estrutura da tabela 'cartas'
cursor.execute('''
    CREATE TABLE IF NOT EXISTS cartas (
        nome_carta TEXT,
        data TEXT,
        contagem INTEGER,
        PRIMARY KEY (nome_carta, data)
    )
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS contagem (
        ciclos INTEGER,
        data TEXT PRIMARY KEY
    )
''')
print("Banco de dados recriado com a nova estrutura de data!")
conn.commit()
conn.close()