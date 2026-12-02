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
]
# O jogo trata o toque na arena ~90px ACIMA do ponto tocado (o círculo de toque aparece
# acima do dedo). Para acertar um recurso é preciso tocar 90px ABAIXO dele. Flocos de
# neve são UI e usam o ponto exato.
OFFSET_TOQUE_ARENA = 90
# Template da folha de compra do Google Play (guarda contra compras acidentais)
IMG_GOOGLE_PLAY = 'GooglePlay.png'
# Minutos de pausa entre coletas do Obelisk Miner
MINUTOS_OBELISK = 40