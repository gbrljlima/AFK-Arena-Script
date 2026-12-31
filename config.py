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
    'BolaDourada.png',   # bola DOURADA: recurso dourado (rende 5x), mesmo sprite da bola em ouro com brilhos
    'LeiteDourado.png',  # leite DOURADO (5x). Só é aceito se o sprite tiver ouro de verdade (ver _ouro em script.py)
    'SinoDourado.png',   # sino DOURADO (5x). Idem
]
# O jogo trata o toque na arena ~90px ACIMA do ponto tocado (o círculo de toque aparece
# acima do dedo). Para acertar um recurso é preciso tocar 90px ABAIXO dele. Flocos de
# neve são UI e usam o ponto exato.
OFFSET_TOQUE_ARENA = 90
# Template da folha de compra do Google Play (guarda contra compras acidentais)
IMG_GOOGLE_PLAY = 'GooglePlay.png'
# ---------------- Farm do jogo base (aba Obelisk Miner): ver base.py ----------------
PASTA_BASE = 'base'                      # subpasta de imagens/ com os templates do mapa principal
BASE_MINUTOS_FREEBIE = 60                # intervalo entre idas à loja (cabem 18 Freebies: enche em ~2h20)
# Modo econômico: joga BASE_SESSAO_MIN e fecha tudo por BASE_PAUSA_MIN (some os dois: tem de ficar abaixo das ~2h20
# que os Freebies levam para encher). Medido: o jogo aberto usa ~7% da CPU (Ryzen 5 5600X) e ~5% da GPU.
BASE_SESSAO_MIN = 15
BASE_PAUSA_MIN = 105
BASE_SESSAO_MAX_MIN = 60                 # as compras com gemas esticam a sessão; daqui em diante não compra mais
# Oferta "Game Speed 2x" e "Bomb Recharge 10x" dos lootbugs: únicas compras com gemas do farm base (dá para desligar na janela)
BASE_VELOCIDADE_PRECO_MAX = 20           # acima disso não compra (preço visto: 14)
BASE_BOMBAS_PRECO_MAX = 20               # idem (preço visto: 14)
BASE_GEMAS_RESERVA = 0                   # nunca deixa você com menos gemas que isto
BASE_VELOCIDADE_MIN = 12.3               # duração vista: 12:19. A sessão do modo econômico espera ela acabar
BASE_BOMBAS_MIN = 2.5                    # recarga 10x: duração vista 2:27. A sessão também espera ela acabar
PASTA_CONTRATOS = 'contratos'            # subpasta de imagens/ com os templates do farm de contratos (contratos.py)
BASE_CONTRATOS_SEG = 60                  # intervalo entre passadas; sobe até o máximo enquanto o contrato não muda
BASE_CONTRATOS_SEG_MAX = 300
BASE_GEM_CHEIA = 900                     # acima disso a Gem Bomb é gasta antes (máximo visto: 1036)
BASE_ESTRELA_MINUTOS = 5                 # opção "Todas": tempo seguindo cada estrela antes de ir à próxima
BASE_ESTRELAS = ('Aries', 'Taurus', 'Gemini')   # na ordem da lista do jogo; templates em imagens/base/estrela_<nome>.png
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
# Ícones (60x60) dos nós do Training que o comprador localiza na tela (a posição varia com o
# banner de boon pendente e com a rolagem, então os nós são achados por imagem).
IMG_TREINO = {
    'vit': 'treino_vit.png', 'str': 'treino_str.png', 'swi': 'treino_swi.png', 'pre': 'treino_pre.png',
    'shred': 'treino_shred.png', 'fero': 'treino_fero.png', 'weary': 'treino_weary.png',
    'foot': 'treino_foot.png', 'blood': 'treino_blood.png', 'rec': 'treino_rec.png',
}
# Máquinas da Refinery que NÃO têm refino automático (é preciso enfileirar com "Max"):
# Gingerbread (7 pães -> 1 barra) e Sleigh Bell (5 sinos -> 1 barra). Nunca a de gemas.
USAR_FILA_BARRAS = True
IMG_MAQUINAS = {'pao': 'refinery_maq_pao.png', 'sino': 'refinery_maq_sino.png'}
# Níveis que o modelo usa e o robô NÃO lê da tela (os lidos da tela são atualizados a cada passada)
NIVEIS_INICIAIS = dict(
    vit=22, str=14, swi=8, tou=15, pre=6,                # Training (lidos da tela)
    foot=5, keen=10, fero=5, blood=5,                    # Training fixos (não comprados)
    weary=10, shred=5, rec=5,                            # Weary Enemies, Armor Shred, Recovery
    gem_atk=2, gem_hp=1, gem_ls=1,                       # Refinery (gem_ls é fixo)
    bola_atk=7, bola_hp=8, cookie_atk=7, cookie_crit=5,
)
# Bônus fixos: Storm Blade (-0,3 s) + Berserker (-0,25 s) de tempo de ataque, Hawk Eye (+3% crítico),
# Iron Hide (+2 armadura por nível) e Whetstone Blessing (+4 de ataque)
BOONS = dict(atime=0.55, crit=0.03, armor=2, atk=4)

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

# Onda do chefe usada como alvo do modelo (5, 10, 15...). A onda 15 foi confirmada (624 de vida);
# acima disso os valores são extrapolados. Melhor onda já alcançada: 24, então o próximo chefe é o da 25.
ONDA_BOSS_ALVO = 25

# ---------------- Corrupted Mode (depois da onda 100): ver corrompido.py ----------------
PASTA_CORROMPIDO = 'corrompido'          # subpasta de imagens/ com os templates do tema roxo
CORR_OFFSET_TOQUE = 90                   # o jogo registra o toque 90 px ACIMA do dedo (medido na arena roxa)
CORR_TOQUES = 2                          # toques por minério (azevinho e sino precisam de 2)
CORR_PAUSA = 3.0                         # segundos entre coletas (nasce 1 minério a cada ~5 s)
CORR_FIM_EVENTO = '2026-12-31 19:30'     # contador da aba Rewards: define até quando vale investir em renda
CORR_PAYBACK = 0.45                      # só compra renda de flocos que se paga em até 45% do tempo restante
CORR_PESO_MOEDA = 0                      # reta final: renda de moedas não se paga mais
# Segundos sem achar o evento até o robô salvar a tela e reabrir o jogo; e quantas vezes ele tenta
VIGIA_SEGUNDOS = 180
VIGIA_REABERTURAS = 3
