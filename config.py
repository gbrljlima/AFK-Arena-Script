PASTA_IMAGENS = 'imagens'

ARQUIVO_DB = 'contagem_cartas.db'
# Awakening fixo
NOME_CARTA_FIXA = 'aThoran.png'

LISTA_AWAKENING = ['aThoran.png',
                   'aShemira.png',
                   'aLyca.png',
                   'aAthalia.png',
                   'aEzizh.png',
                   'aBaden.png',
                   'aBrutus.png',
                   'aSafiya.png',
                   'aAntandra.png',
                   'aLucius.png',
                   'aTalene.png',
                   'aEstrilda.png',
                   'aBelinda.png',
                   'aSolise.png',
                   'aEironn.png',
                   'Zhora.png']
# Todas as caras raras
LISTA_NOMES_CARTAS_RARAS = [
    'Envydiel.png',
    'Daemia.png',
    'Zohra.png',
    'aBaden.png',
    'aBrutus.png',
    'Ezizh.png',
    'aEzizh.png',
    'aLyca.png',
    'aAthalia.png',
    'aShemira.png',
    'aSafiya.png',
    'aAntandra.png',
    'Gavus.png',
    'Vyloris.png',
    'aLucius.png',
    'aThane.png',
    'aTalene.png',
    'Talene.png',
    'Olgath.png',
    'Zolrath.png',
    'Mortas.png',
    'Eugene.png',
    'aEstrilda.png',
    'aBelinda.png',
    'Athalia.png',
    'Maetria.png',
    'Audrae.png',
    'Haelus.png',
    'Tarnos.png',
    'Aurelia.png',
    'Lavatune.png',
    'Veithael.png',
    'aSolise.png',
    'aEironn.png',
    'Titus.png',
    'Knox.png',
    'Leofric.png',
    'Flora.png',
    'Zaphrael.png',
    'Wukong.png',
    'Zikis.png',
    'Morael.png',
    'Malkrie.png',
    'Lucretia.png',
    'Kalthin.png',
    'Haelus.png',
    'Olgath.png',
    'Orthros.png',
    'Lucilla.png',
    'Liberta.png',
    'Mehira.png',
    'Twins.png',
    'Lysander.png',
    'Canisa&Ruke.png'
]
#Cartas raras que o usuário deseja encontrar
LISTA_NOME_DESEJO = [
    'Alna.png',
    'Serenmira.png',
]
LISTA_BOTOES = [
    'IconeSetaMenuEsquerdo.png',
    'IconeEvcIlimit.png',
    'EvocarIlimit.png',
    'EvocarNovamente.png',
    'CartaAtras.png'
]
LISTA_JORNADA = [
    'JornadaIlusoria.png',
    'Desafio.png',
    'Batalhar.png',
    'TentarNovamente.png',
    'Vitoria.png',
    'Estatistica.png',
]
LISTA_OBELISK = [
    'Loja.png',
    'Lootbug1.png',
    'Lootbug2.png',
    'Claim.png',
    'Close.png',
    'Confirm.png',
    'X_lootbug.png',
]

# Posição de clique na tela 1920x1080
X_CLIQUE, Y_CLIQUE = 830, 1830
# Nível de confiança para reconhecimento de imagem
CONFIANCA = 0.6

# Em config.py
CAMINHO_BLUESTACKS = "C:\\Program Files\\BlueStacks_nxt\\HD-Player.exe"
PACOTE_JOGO = "com.lilithgame.hgame.gp"
PACOTE_OBELISK = "com.checkbox.minershminer"
# Evento de Natal do Obelisk Miner (ordem usada por NOMES_EVENTO em script.py)
LISTA_EVENTO_NATAL = [
    'Bola.png',
    'Leite.png',
    'EventoNatal.png',
    'BotaoEvento.png',
    'Pao.png',
    'Presente.png',
    'Sino.png',      # recurso novo (galho com sino dourado), aparece após o 1º chefe
]
# O jogo trata o toque na arena ~90px ACIMA do ponto tocado (o círculo de toque aparece
# acima do dedo). Para acertar um recurso é preciso tocar 90px ABAIXO dele. Flocos de
# neve são UI e usam o ponto exato.
OFFSET_TOQUE_ARENA = 90
# Template da folha de compra do Google Play (guarda contra compras acidentais)
IMG_GOOGLE_PLAY = 'GooglePlay.png'
# Minutos de pausa entre coletas do Obelisk Miner
MINUTOS_OBELISK = 40
# ---------------- Comprador automático de melhorias (Training + Refinery) ----------------
# Máximo de compras por execução (trava de segurança)
MAX_COMPRAS_POR_EXECUCAO = 30
# Para de comprar quando o dano esperado no Snow King (onda 10) cair a esta fração da vida
MARGEM_DANO_ALVO = 0.40
# Gasta barras de gema já refinadas (só em dano/vida). Nunca refina gemas.
USAR_BARRAS_DE_GEMA = True
# Banco de dígitos da fonte do jogo (OCR) e rótulos das abas do evento
IMG_DIGITOS = 'digitos_painel.npz'
IMG_TAB_SNOWFLAKES = 'TabSnowflakes.png'
IMG_TAB_REWARDS = 'TabRewards.png'
# Templates das linhas da Refinery que o comprador usa
IMG_REFINERY = {
    'gem_atk': 'refinery_gem_atk.png', 'gem_hp': 'refinery_gem_hp.png',
    'bola_atk': 'refinery_bola_atk.png', 'bola_hp': 'refinery_bola_hp.png',
    'cookie_atk': 'refinery_cookie_atk.png', 'cookie_crit': 'refinery_cookie_crit.png',
}
# Níveis das melhorias que o robô NÃO lê da tela (usados só no modelo) e valores iniciais
NIVEIS_INICIAIS = dict(
    vit=20, str=13, swi=7, tou=5, pre=5,                 # Training lidas da tela
    foot=5, keen=10, fero=5, blood=5,                    # Training fixas (não compradas)
    gem_atk=1, gem_hp=1, gem_ls=1,                       # Refinery (gem_ls é fixo)
    bola_atk=1, bola_hp=1, cookie_atk=1, cookie_crit=1,
)
# Bênçãos ativas: Storm Blade (-0,3 s de ataque), Hawk Eye (+3% crítico) e Iron Hide (+2 armadura)
BOONS = dict(atime=0.3, crit=0.03, armor=2, atk=4)   # + Whetstone Blessing (+4 de ataque)

# ---------------- Aba Snowflakes: melhorias que aumentam a renda de flocos ----------------
USAR_FLOCOS = True
IMG_FLOCOS = {
    'auto': 'flocos_auto.png', 'taxa': 'flocos_taxa.png', 'dourado': 'flocos_dourado.png',
    'mult_dourado': 'flocos_mult_dourado.png', 'arcoiris': 'flocos_arcoiris.png',
}
# Fração dos flocos que o robô pega sozinho tocando (além da captura automática do jogo)
FLOCOS_ACERTO_MANUAL = 0.75
# Último custo conhecido de cada melhoria (usado quando o botão está escuro e o custo não dá para ler)
CUSTOS_FLOCOS_INICIAIS = dict(auto=207, taxa=93, dourado=140, mult_dourado=350, arcoiris=500)

# Onda do chefe usada como alvo do modelo (5, 10, 15...). Acima de 10 os valores são extrapolados.
ONDA_BOSS_ALVO = 15
