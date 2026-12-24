# base.py
# Farm do jogo base do Obelisk Miner (o que fica quando os eventos acabam), sempre aberto ou em sessões curtas (modo econômico):
#  - andar Golden Rainbow: o jogo pausa os drones e espera o jogador; o robô usa 1 Transmuter e 1 Bomb of Plenty
#    (https://shminer.miraheze.org/wiki/Guides/Grainbow_Strategy)
#  - estrelas: toca nas que passam voando e, se pedido, muda para o andar da estrela escolhida
#  - lootbugs: a recompensa grátis e, se ligado, as ofertas "Game Speed 2x" e "Bomb Recharge 10x" com gemas (as outras são fechadas no X)
#  - Freebie da loja, quando há algum guardado
# Fora a velocidade 2x e a recarga de bombas 10x dos lootbugs, nunca gasta gemas. Nunca gasta dinheiro.

import ctypes
import json
import os
import time
from datetime import datetime

import cv2
import numpy as np

import auto_upgrades as A
import script as S

BOTAO_LOJA = (919, 1815)
BOTAO_MENU = (540, 1815)
BOTAO_STARGAZING = (800, 657)
BOTAO_FIRE = (790, 1698)
BOTAO_BOMBAS = (982, 1560)                # abre e fecha o painel de bombas
BOTAO_AUTO = (143, 1288)                  # "Auto" (vermelho, parado) ou "Stop" (verde, rodando)
BOTAO_ANDARES = (1010, 790)              # abre o mapa de andares (Floor Select)
FECHAR_ANDARES = (540, 1558)              # X do mapa de andares (igual nos mundos 1 e 2)
ARQUIVO_ANDAR = os.path.join('debug_evento', 'seu_andar.json')
BOTAO_OFERTA = (740, 1058)                # oferta paga do lootbug
# Os lootbugs esperam sempre nestes pontos (1 ou 3 de cada vez). O visual muda com as skins, então o robô não
# procura o bicho: toca num ponto por vez e vê se a janela abriu. Um toque sem lootbug não faz nada.
LOOTBUGS = ((426, 965), (588, 965), (746, 965))
ATRASO_TOQUE = 0.25                       # segundos entre a imagem e o toque chegar ao jogo
LIMITE_PARADO = 0.035                    # medido: até 0,012 parado; de 0,071 para cima com os drones minerando


def tpl(cfg, nome):
    return os.path.join(cfg['pasta_base'], nome + '.png')


def tocar(x, y, ms=60):
    S.executar_adb(f"input swipe {x} {y} {x} {y} {ms}")


# ----------------------------------------------------------------------------
# Reconhecimento
# ----------------------------------------------------------------------------
def no_mapa(img, cfg):
    """As setas de andar só aparecem limpas no mapa principal (menus e popups cobrem ou escurecem)."""
    p = S.achar_template(img, tpl(cfg, 'mapa_setas'), 0.88, y0=755, y1=835)
    if not p:
        return False
    x, y = p[0]
    # O template ignora brilho: atrás de um popup as setas continuam lá, só que escuras.
    return float(img[y - 16:y + 16, x - 24:x + 24].mean()) > 0.7 * float(S._template(tpl(cfg, 'mapa_setas')).mean())


def andar_arco_iris(img):
    """Fundo com as estrelas de todas as cores: vermelho, laranja, verde, azul e roxo bem saturados ao mesmo tempo."""
    hsv = cv2.cvtColor(img[420:1240:3, 130:930:3], cv2.COLOR_BGR2HSV)
    vivo = (hsv[..., 1] > 130) & (hsv[..., 2] > 150)
    h = hsv[..., 0][vivo]
    faixas = [((h < 7) | (h > 172)), (h >= 7) & (h < 22), (h >= 45) & (h < 80), (h >= 98) & (h < 122),
              (h >= 122) & (h < 150)]
    return all(int(f.sum()) > 0.004 * vivo.size for f in faixas)


def parado(a, b):
    """True se as pedras não mudaram entre as duas imagens. Num andar normal os drones limpam a tela em ~1 s."""
    # Compara miniaturas: as pedras balançam alguns pixels mesmo paradas.
    mini = [cv2.resize(i[300:1240, 330:900], (19, 31), interpolation=cv2.INTER_AREA).astype(int) for i in (a, b)]
    return float((np.abs(mini[0] - mini[1]).max(2) > 45).mean()) < LIMITE_PARADO


def loja_com_freebie(img):
    """O botão da loja fica com o pé verde quando há Freebie guardado e vermelho quando não há."""
    b = img[1832:1846, 868:970].astype(int)
    return float(((b[..., 1] > 130) & (b[..., 2] < 90)).mean()) > 0.4


def _manchas_de_estrela(m):
    n, lb, st, ce = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((13, 13), np.uint8)))
    return [(int(ce[i][0]) + 110, int(ce[i][1]) + 125) for i in range(1, n)
            if st[i][4] > 1500 and max(st[i][2], st[i][3]) <= 260 and int((m[lb == i] > 0).sum()) > 1000]


def achar_estrelas(img, cfg):
    """Estrelas voando: miolo amarelo-claro. Medido: ~2800 px dessa cor na estrela, contra ~260 no drone
    dourado; as paredes douradas e os números de dano têm outra cor."""
    area = img[125:1240, 110:940]
    m = cv2.inRange(area, (105, 205, 220), (160, 250, 255))
    achadas = _manchas_de_estrela(m)
    if achadas:
        # O minério de buraco negro (andares 29 e 30) é um anel dourado da mesma cor: apaga os anéis e refaz.
        aneis = S.achar_template(area, tpl(cfg, 'buraco_negro'), 0.7)
        for x, y in aneis:
            m[max(0, y - 66):y + 66, max(0, x - 72):x + 72] = 0
        if aneis:
            achadas = _manchas_de_estrela(m)
    return achadas


# ----------------------------------------------------------------------------
# Golden Rainbow
# ----------------------------------------------------------------------------
def bomba_selecionada(img):
    """Centro da bomba com a moldura amarela (para devolver a seleção, que é a usada pelo Auto do jogo)."""
    for y in (1368, 1488):
        for x in range(170, 819, 108):
            topo = img[y - 48:y - 40, x - 40:x + 40].astype(int)
            if float(((topo[..., 2] > 200) & (topo[..., 1] > 140) & (topo[..., 0] < 120)).mean()) > 0.25:
                return x, y
    return None


def disparar(cfg, bomba, stop):
    """Seleciona a bomba, confere o nome no painel e dispara 1 vez. Retorna True se disparou."""
    img = S.screenshot_array()
    if img is None:
        return False
    icone = S.achar_template(img, tpl(cfg, 'ico_' + bomba), 0.8, y0=1310, y1=1550)
    if not icone:
        return False
    tocar(*icone[0])
    for _ in range(4):
        time.sleep(0.15)
        img = S.screenshot_array()
        if img is None or stop.is_set():
            return False
        if S.achar_template(img, tpl(cfg, 'nome_' + bomba), 0.9, y0=1555, y1=1615):
            tocar(*BOTAO_FIRE)
            return True
    return False


def golden_rainbow(cfg, img, stop):
    """Chame com o jogo pausado no andar. Retorna True se o andar foi limpo."""
    aberto = _painel(cfg, stop)                   # o painel volta fechado quando o jogo reabre
    if aberto is None:
        return False, False
    antes = bomba_selecionada(aberto)
    usou = disparar(cfg, 'transmuter', stop)     # marca as pedras para darem barras (sem dano)
    time.sleep(0.5)
    ok = False
    for _ in range(4):
        if stop.is_set() or not disparar(cfg, 'plenty', stop):
            break
        time.sleep(1.0)
        depois = S.screenshot_array()
        if depois is not None and not (andar_arco_iris(depois) and parado(img, depois)):
            ok = True
            break
    if antes:
        tocar(*antes)
    return ok, usou


# ----------------------------------------------------------------------------
# Bombas principais no modo econômico (Gem, Cherry, Battery e D20)
#  - com o jogo fechado, a Cherry fica no Auto: ela acumula cargas grátis, que o Auto não gasta offline
#  - ao abrir, o Auto é desligado e as cargas grátis vão para a Battery (recarrega as outras e aumenta a capacidade)
# ----------------------------------------------------------------------------
def auto_ligado(img):
    """True (Stop, verde), False (Auto, vermelho) ou None se o botão não está na tela."""
    b, g, r = img[1272:1278, 125:162].reshape(-1, 3).mean(0)
    if g > 140 and r < 80:
        return True
    return False if r > 130 and g < 80 else None


def achar_bomba(img, cfg, nome):
    """Centro da célula da bomba no painel aberto; None se não está visível."""
    p = S.achar_template(img, tpl(cfg, 'ico_' + nome), 0.9, y0=1310, y1=1550)
    return (p[0][0] + 15, p[0][1] - 3) if p else None


def contagem(img, ponto):
    """(quantas bombas há na célula, se o próximo disparo dela é grátis). O texto é branco, amarelo no máximo e
    verde enquanto há cargas da Cherry. Quantidade None se não deu para ler."""
    x, y = ponto
    c = img[y + 14:y + 46, x - 46:x + 44].astype(int)
    b, g, r = c[..., 0], c[..., 1], c[..., 2]
    verde = (g > 150) & (g > b + 50) & (r < 120)
    m = ((((r > 152) & (g > 137)) | verde) * 255).astype(np.uint8)          # separa o texto do ícone
    st = cv2.connectedComponentsWithStats(m)[2][1:]
    letras = sorted((tuple(int(v) for v in s[:4]) for s in st if 19 <= s[3] <= 25 and 5 <= s[2] <= 14 and s[4] > 20),
                    key=lambda s: s[0])
    d = A._digitos(m, letras)
    return (int(d) if d else None), int(verde.sum()) > 40


def cherry_no_auto(img, cfg):
    """O Auto está rodando e a miniatura acima dele é a Cherry."""
    return bool(auto_ligado(img)) and bool(S.achar_template(img[:, 104:184], tpl(cfg, 'ico_cherry'), 0.8, y0=1175, y1=1250))


def _painel(cfg, stop):
    """Tela com o painel de bombas aberto, ou None (fora do mapa, Parar, ou você voltou a jogar)."""
    for _ in range(3):
        img = S.screenshot_array()
        if img is None or stop.is_set() or voce_jogando() or not no_mapa(img, cfg):
            return None
        if achar_bomba(img, cfg, 'cherry'):
            return img
        tocar(*BOTAO_BOMBAS)
        time.sleep(1.0)
    return None


def _selecionar(cfg, nome, stop):
    """Seleciona a bomba e confere a moldura. Retorna a tela, ou None."""
    for _ in range(4):
        img = _painel(cfg, stop)
        ponto = achar_bomba(img, cfg, nome) if img is not None else None
        if not ponto:
            return None
        sel = bomba_selecionada(img)
        if sel and abs(sel[0] - ponto[0]) < 40 and abs(sel[1] - ponto[1]) < 40:
            return img
        tocar(*ponto)
        time.sleep(0.5)
    return None


def disparar_todas(cfg, nome, stop):
    """Segura o Fire até a bomba acabar (primeiro as cargas grátis, depois as dela). True se acabou."""
    for _ in range(6):
        img = _selecionar(cfg, nome, stop)
        if img is None:
            return False
        n, gratis = contagem(img, achar_bomba(img, cfg, nome))
        if n is not None and n <= 2 and not gratis:
            return True
        tocar(*BOTAO_FIRE, 2000)                  # segurando, o jogo acelera: ~500 disparos em 2 s
        time.sleep(0.6)
    return False


def parar_auto(cfg, stop):
    for _ in range(4):
        img = _painel(cfg, stop)
        if img is None:
            return False
        auto = auto_ligado(img)
        if auto is False:
            return True
        # Sem bomba selecionada o botão some, mesmo com o Auto rodando: seleciona uma para ele aparecer.
        tocar(*(BOTAO_AUTO if auto else achar_bomba(img, cfg, 'cherry')))
        time.sleep(0.7)
    return False


def gastar_bombas(cfg, q, stop):
    """Gasta as quatro sem desperdiçar recarga. True se terminou; False se parou no meio (pode chamar de novo)."""
    if not parar_auto(cfg, stop):
        return False
    img = _painel(cfg, stop)
    if img is None:
        return False
    # Com cargas grátis, qualquer disparo as consome: a Battery vem antes de tudo.
    if contagem(img, achar_bomba(img, cfg, 'battery'))[1] and not disparar_todas(cfg, 'battery', stop):
        return False
    # Cherry dá as cargas, Battery as usa e recarrega as outras; a D20 às vezes recarrega 20. A Gem fica por
    # último para levar tudo o que recebeu, a não ser que esteja perto do máximo (a recarga dela se perderia).
    for _ in range(6):
        img = _painel(cfg, stop)
        if img is None:
            return False
        n = {b: contagem(img, achar_bomba(img, cfg, b) or (0, 0))[0] or 0 for b in ('gem', 'cherry', 'battery', 'd20')}
        q.put(f"Gastando as bombas... Gem {n['gem']} | Cherry {n['cherry']} | Battery {n['battery']} | D20 {n['d20']}")
        if n['cherry'] + n['battery'] + n['d20'] <= 15:
            break
        ordem = (['gem'] if n['gem'] > cfg['base_gem_cheia'] else []) + ['d20', 'cherry', 'battery']
        for b in ordem:
            if not disparar_todas(cfg, b, stop):
                return False
    return disparar_todas(cfg, 'gem', stop)


def deixar_cherry_no_auto(cfg, stop):
    for _ in range(3):
        img = _painel(cfg, stop)
        if img is None:
            return False
        if cherry_no_auto(img, cfg):
            return True
        # Para o Auto antes de trocar: assim a bomba nova é sempre a que ele vai usar.
        if not parar_auto(cfg, stop) or _selecionar(cfg, 'cherry', stop) is None:
            return False
        tocar(*BOTAO_AUTO)
        time.sleep(0.8)
    img = S.screenshot_array()
    return img is not None and cherry_no_auto(img, cfg)


def preparar_bombas_para_fechar(cfg, q, stop):
    """Gasta as quatro e deixa a Cherry no Auto. Algo pode cobrir o mapa no meio: volta a ele e tenta de novo."""
    gastou = False
    for _ in range(3):
        if stop.is_set() or voce_jogando():
            return False
        voltar_ao_mapa(cfg, q)
        gastou = gastou or gastar_bombas(cfg, q, stop)
        if gastou and deixar_cherry_no_auto(cfg, stop):
            return True
    return deixar_cherry_no_auto(cfg, stop)       # não deu para gastar tudo: a Cherry no Auto é o que importa


# ----------------------------------------------------------------------------
# Lootbug, loja e estrelas
# ----------------------------------------------------------------------------
def achar_x(img, cfg):
    """X de fechar: o do rodapé dos menus ou o da janela do lootbug."""
    p = S.achar_template(img, cfg['x_lootbug'], 0.85, y0=1100, y1=1500) or \
        S.achar_template(img, tpl(cfg, 'x_menu'), 0.85, y0=1700, y1=1880)
    return p[0] if p else None


# Ofertas pagas que o robô pode comprar; as outras são sempre fechadas no X. Templates: oferta_<nome>.png (texto) e
# oferta_icone_<nome>.png.
OFERTAS = {'velocidade': 'Velocidade 2x', 'bombas': 'Recarga de bombas 10x'}


def ler_oferta(img, cfg, nome):
    """(preço, gemas que você tem) se a janela oferece `nome` por gemas; None em qualquer outra oferta."""
    if not S.achar_template(img[:, 560:920], tpl(cfg, 'oferta_' + nome), 0.95, y0=800, y1=880) or \
            not S.achar_template(img[:, 630:850], tpl(cfg, 'gema_botao'), 0.95, y0=1020, y1=1100):
        return None
    preco, gemas = A.ler_numero(img[1036:1080, 645:748]), A.ler_numero(img[50:90, 632:800])
    return (preco, gemas) if preco and gemas is not None else None


def esperar_oferta(cfg, img, stop):
    """(nome, (preço, gemas)) da oferta, ou None. O aviso da recompensa grátis cobre o texto por alguns segundos.
    O ícone diz se vale esperar; a compra só segue com ícone, texto, preço e gemas lidos."""
    nome = None
    for _ in range(3):
        if img is not None:
            nome = next((n for n in OFERTAS if cfg['base_comprar_' + n] and S.achar_template(
                img[:, 680:800], tpl(cfg, 'oferta_icone_' + n), 0.9, y0=620, y1=740)), None)
            if nome:
                break
        time.sleep(0.3)
        img = S.screenshot_array()
    else:
        return None
    fim = time.time() + 8
    while time.time() < fim and not stop.is_set():
        oferta = ler_oferta(img, cfg, nome) if img is not None else None
        if oferta:
            return nome, oferta
        time.sleep(0.3)
        img = S.screenshot_array()
    return None


def comprar_oferta(cfg, img, q, stop):
    """Compra a oferta se ela estiver ligada e o preço e a reserva de gemas permitirem. Retorna o nome dela se as
    gemas baixaram; None se não comprou."""
    if not any(cfg['base_comprar_' + n] for n in OFERTAS):
        return None
    achada = esperar_oferta(cfg, img, stop)
    if not achada or stop.is_set():
        return None
    nome, (preco, gemas) = achada
    if preco > cfg[f'base_{nome}_preco_max'] or gemas - preco < cfg['base_gemas_reserva']:
        q.put(f"{OFERTAS[nome]} por {preco} gemas recusada (você tem {gemas})")
        return None
    nova = S.screenshot_array()                   # confere de novo logo antes do toque
    if nova is None or ler_oferta(nova, cfg, nome) != (preco, gemas):
        return None
    tocar(*BOTAO_OFERTA)
    for _ in range(6):
        time.sleep(0.4)
        img = S.screenshot_array()
        depois = A.ler_numero(img[50:90, 632:800]) if img is not None else None
        if depois is not None and gemas - preco <= depois < gemas:
            q.put(f"{OFERTAS[nome]}: comprada por {preco} gemas (restam {depois})")
            return nome
    q.put(f"{OFERTAS[nome]}: não consegui confirmar a compra")
    return None


def pegar_lootbug(cfg, ponto, q, stop):
    """Tocar já dá a recompensa grátis; a oferta paga só é aceita se estiver em OFERTAS. Retorna (havia lootbug,
    nome da oferta comprada). Um toque só: um segundo toque poderia cair no botão de gemas da janela."""
    tocar(*LOOTBUGS[ponto])
    for espera in (0.5, 0.4, 0.4, 0.6, 0.8, 1.0):
        time.sleep(espera)
        img = S.screenshot_array()
        if img is None or stop.is_set() or no_mapa(img, cfg):
            return False, None
        if achar_x(img, cfg):
            comprou = comprar_oferta(cfg, img, q, stop)
            img = S.screenshot_array()            # a janela pode ter fechado sozinha com a compra
            x = achar_x(img, cfg) if img is not None else None
            if x:
                tocar(*x)
            time.sleep(0.6)
            return True, comprou
    return False, None


def pegar_freebie(cfg, q, stop):
    """Abre a loja, coleta (1 toque leva todos os guardados) e volta ao mapa."""
    tocar(*BOTAO_LOJA)
    time.sleep(2.5)
    if S.cancelar_compra_se_aberta(cfg, q):
        return False
    nomes = dict(zip(S.NOMES_OBELISK, cfg['caminhos_obelisk']))
    ok = S._coletar_claim(nomes, cfg, q, stop)
    voltar_ao_mapa(cfg, q)
    return ok


def tocar_estrelas(cfg, estrelas, t0):
    """Toca onde cada estrela deve estar agora: mede a velocidade com uma segunda imagem."""
    img = S.screenshot_array()
    if img is None:
        return 0
    dt = max(0.05, time.time() - t0)
    tocadas = 0
    for x, y in achar_estrelas(img, cfg)[:3]:
        ax, ay = min(estrelas, key=lambda e: (e[0] - x) ** 2 + (e[1] - y) ** 2)
        vx, vy = (x - ax) / dt, (y - ay) / dt
        if abs(vx) + abs(vy) > 1200:
            vx = vy = 0                           # era outra estrela
        px, py = int(x + vx * ATRASO_TOQUE), int(y + vy * ATRASO_TOQUE)
        if 110 <= px <= 940 and 140 <= py <= 1230:   # fora disso há botões do jogo
            tocar(px, py, 40)
            tocadas += 1
    return tocadas


def voltar_ao_mapa(cfg, q=None):
    for _ in range(4):
        img = S.screenshot_array()
        if img is None:
            return False
        if no_mapa(img, cfg):
            return True
        x = FECHAR_ANDARES if mapa_de_andares(img, cfg) else achar_x(img, cfg)
        if x:
            tocar(*x)
            time.sleep(1.2)
        elif not S.fechar_popup_de_abertura(img, cfg):
            time.sleep(0.8)
    img = S.screenshot_array()
    return img is not None and no_mapa(img, cfg)


def ir_para_estrela(cfg, nome, q, stop):
    """Abre o Stargazing e toca na seta que leva ao andar onde a estrela está agora."""
    tocar(*BOTAO_MENU)
    time.sleep(1.2)
    tocar(*BOTAO_STARGAZING)
    time.sleep(1.5)
    # O jogo guarda a rolagem da lista: sobe até a primeira estrela (o topo) e só então procura para baixo.
    ok, subindo, desceu = False, True, 0
    for _ in range(16):
        img = S.screenshot_array()
        if img is None or stop.is_set() or \
                not S.achar_template(img, tpl(cfg, 'stargazing_topo'), 0.85, y0=130, y1=190):
            break
        p = S.achar_template(img, tpl(cfg, 'estrela_' + nome), 0.9, y0=560, y1=1500)
        if p:
            tocar(163, p[0][1] + 95)              # seta à esquerda do cartão da estrela
            time.sleep(1.5)
            ok = True
            break
        if subindo and S.achar_template(img, tpl(cfg, 'estrela_' + cfg['base_primeira_estrela']), 0.9, y0=560, y1=1500):
            subindo = False
        if subindo:
            S.executar_adb("input swipe 1040 500 1040 1550 350")
        elif desceu < 4:
            desceu += 1
            S.executar_adb("input swipe 1040 1400 1040 1000 500")
        else:
            break
        time.sleep(1.0)
    voltar_ao_mapa(cfg, q)
    return ok


# ----------------------------------------------------------------------------
# Seu andar: anotado antes de caçar estrelas, para o jogo fechar nele (o ganho offline depende do andar)
# ----------------------------------------------------------------------------
def mapa_de_andares(img, cfg):
    return bool(S.achar_template(img, tpl(cfg, 'andares_topo'), 0.9, y0=120, y1=200))


def ler_andar(img, cfg):
    """(aba do mundo, x, y) do botão verde no mapa de andares; None se o mapa não está aberto ou não dá para ler."""
    if not mapa_de_andares(img, cfg):
        return None
    m = cv2.inRange(cv2.cvtColor(img, cv2.COLOR_BGR2HSV), (50, 150, 120), (80, 255, 255))
    st = cv2.connectedComponentsWithStats(m)[2][1:]
    centro = [(int(x + w // 2), int(y + h // 2), w, h) for x, y, w, h, area in st
              if area > 0.6 * w * h]              # preenchido: descarta linhas do cenário
    mundos = [c[0] for c in centro if 130 < c[1] < 190 and c[0] > 660 and 45 < c[2] < 70]
    andares = [c[:2] for c in centro if c[1] > 200 and 100 < c[2] < 135 and 34 < c[3] < 52]
    return (mundos[0], *andares[0]) if len(mundos) == 1 and len(andares) == 1 else None


def nome_andar(andar):
    primeiro = {700: 1, 790: 43}.get(round(andar[0], -1))   # primeiro andar do mundo 1 e do mundo 2
    if primeiro is None:
        return "seu andar"
    return f"andar {round((andar[2] - 222) / 61.8) * 2 + primeiro + (0 if andar[1] < 600 else 1)}"


def _mesmo_andar(a, b):
    return bool(a and b) and all(abs(i - j) < 20 for i, j in zip(a, b))


def _abrir_andares(cfg):
    tocar(*BOTAO_ANDARES)
    for _ in range(4):
        time.sleep(0.6)
        img = S.screenshot_array()
        andar = ler_andar(img, cfg) if img is not None else None
        if andar:
            return andar
    return None


def andar_atual(cfg, q):
    """Abre o mapa de andares, lê o andar atual e fecha."""
    andar = _abrir_andares(cfg)
    voltar_ao_mapa(cfg, q)
    return andar


def voltar_ao_andar(cfg, andar, q, stop):
    """Vai ao andar anotado e confere no próprio mapa de andares. True se o jogo está nele."""
    for _ in range(3):
        if stop.is_set() or not voltar_ao_mapa(cfg, q):
            return False
        atual = _abrir_andares(cfg)
        if _mesmo_andar(atual, andar):
            voltar_ao_mapa(cfg, q)
            return True
        if atual:
            if abs(atual[0] - andar[0]) > 20:
                tocar(andar[0], 158)              # aba do mundo
                time.sleep(1.0)
            tocar(*andar[1:])
            time.sleep(1.5)
    voltar_ao_mapa(cfg, q)
    return False


def guardar_andar(seu, robo):
    """Guarda o seu andar e aquele aonde o robô foi: se a automação parar no meio, a próxima sabe voltar."""
    try:
        os.makedirs(os.path.dirname(ARQUIVO_ANDAR), exist_ok=True)
        with open(ARQUIVO_ANDAR, 'w', encoding='utf-8') as f:
            json.dump({'seu': seu, 'robo': robo}, f)
    except OSError as e:
        print(f"Não consegui guardar o andar: {e}")


def seu_andar(cfg, q):
    """O andar em que você deixou o jogo. Se ele ainda está onde o robô parou da última vez, vale o anotado antes."""
    atual = andar_atual(cfg, q)
    try:
        with open(ARQUIVO_ANDAR, encoding='utf-8') as f:
            salvo = json.load(f)
        if _mesmo_andar(atual, salvo['robo']) and salvo['seu']:
            return tuple(salvo['seu'])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return atual


# ----------------------------------------------------------------------------
# Laço principal
# ----------------------------------------------------------------------------
def farm_base(cfg, q, stop):
    A.carregar_banco(cfg['caminho_digitos'])
    if not S.abrir_bluestacks(cfg['caminho_bluestacks']):
        q.put("ERRO: Falha ao iniciar o BlueStacks.")
        return
    S.abrir_jogo(cfg['pacote_obelisk'])
    vigia = S.Vigia(cfg['vigia_segundos'], cfg['vigia_reaberturas'])
    total = dict(gr=0, estrelas=0, lootbugs=0, freebies=0, velocidade=0, bombas=0)
    arco, prox_loja, prox_lootbug, prox_status, estrela_em = None, 0.0, 0.0, 0.0, None
    falhas_gr = ponto = 0
    vel_fim, fim_normal = 0.0, None
    cacar, alvo, prox_troca = cfg['base_estrelas'], -1 if len(cfg['base_estrelas']) > 1 else 0, 0.0
    bombas_faltam = 0                         # tentativas de gastar as bombas no começo da sessão
    casa, falhas_casa = None, 0               # seu andar, anotado antes da primeira viagem da sessão
    fim_sessao = None                         # modo econômico: hora de fechar (conta a partir do mapa aberto)

    while not stop.is_set():
        if voce_jogando():
            q.put("Você está usando o BlueStacks: robô em espera...")
            arco = None
            stop.wait(3)
            continue
        agora = time.time()
        img = S.screenshot_array()
        if img is None:
            if not vigia.falhou(None, cfg, q):
                return
            stop.wait(2)
            continue
        if not no_mapa(img, cfg):
            arco = None
            if S.cancelar_compra_se_aberta(cfg, q) or voltar_ao_mapa(cfg, q):
                continue
            q.put("Procurando o mapa principal...")
            if not vigia.falhou(img, cfg, q):
                return
            stop.wait(2)
            continue
        vigia.ok()

        # 0) Modo econômico: a sessão acabou.
        if cfg['base_sessao_min']:
            if fim_sessao is None:
                fim_sessao = fim_normal = agora + cfg['base_sessao_min'] * 60
                bombas_faltam = 3 if cfg['base_gerir_bombas'] else 0
            elif agora >= fim_sessao:
                if casa:
                    q.put(f"Voltando ao {nome_andar(casa)} antes de fechar...")
                    if voltar_ao_andar(cfg, casa, q, stop):
                        guardar_andar(casa, casa)
                        casa = None                   # anota de novo na próxima sessão: você pode mudar na pausa
                    elif stop.is_set():
                        return
                    else:
                        q.put(f"ATENÇÃO: não consegui voltar ao {nome_andar(casa)}.")
                if cfg['base_gerir_bombas']:
                    ok = preparar_bombas_para_fechar(cfg, q, stop)
                    if stop.is_set():
                        return
                    if voce_jogando():
                        continue                      # você voltou: não fecha agora
                    q.put("Cherry Bomb no automático." if ok
                          else "ATENÇÃO: não consegui deixar a Cherry Bomb no automático.")
                    if not ok:
                        S.Vigia._registrar(S.screenshot_array())
                if not _pausa_com_jogo_fechado(cfg, q, stop):
                    return
                estrela_em, falhas_casa = None, 0
                arco, fim_sessao, prox_loja, prox_lootbug = None, None, 0.0, 0.0
                continue

        # 1) Estrelas somem em segundos: vêm primeiro.
        estrelas = achar_estrelas(img, cfg)
        if estrelas:
            total['estrelas'] += tocar_estrelas(cfg, estrelas, agora)

        # 2) Freebies: antes das bombas, para a contagem dos próximos recomeçar logo. Eles acumulam, então não
        #    precisa abrir a loja a cada um.
        if agora >= prox_loja and loja_com_freebie(img):
            q.put("Coletando os Freebies...")
            if pegar_freebie(cfg, q, stop):
                total['freebies'] += 1
                prox_loja = time.time() + cfg['base_minutos_freebie'] * 60
            else:
                prox_loja = time.time() + 300
            continue

        # Bombas: uma vez por sessão, antes do Golden Rainbow (as bombas dele gastariam as cargas grátis).
        if bombas_faltam:
            ok = gastar_bombas(cfg, q, stop)
            bombas_faltam = 0 if ok else bombas_faltam - 1
            q.put("Bombas gastas." if ok else "Não terminei de gastar as bombas.")
            arco = None
            continue

        # 3) Golden Rainbow: o jogo está parado esperando.
        if andar_arco_iris(img):
            if arco is None:
                arco = (agora, img)
            elif agora - arco[0] >= 1.0:
                if parado(arco[1], img):
                    ok, transmuter = golden_rainbow(cfg, img, stop)
                    falhas_gr = 0 if ok else falhas_gr + 1
                    if ok:
                        total['gr'] += 1
                        q.put(f"Golden Rainbow limpo ({total['gr']})" + ("" if transmuter else " sem Transmuter"))
                    elif falhas_gr == 5:
                        q.put("ATENÇÃO: não consigo limpar o Golden Rainbow. Confira as bombas; tela em debug_evento/.")
                        S.Vigia._registrar(img)
                    if not ok:
                        stop.wait(min(30, 2 * falhas_gr))
                arco = None
                continue
        else:
            arco = None

        # 4) Lootbugs: um ponto a cada poucos segundos; achou um, tenta o seguinte logo.
        if agora >= prox_lootbug:
            # No modo econômico, não compra mais se a velocidade já paga cobre o resto da sessão: senão compras
            # seguidas manteriam o jogo aberto sem fim. Assim ela passa do normal em no máximo uma duração.
            pode = not cfg['base_sessao_min'] or (fim_normal is not None and max(vel_fim, agora) < fim_normal)
            cfg_bug = cfg if pode else {**cfg, 'base_comprar_velocidade': False}
            if cfg['base_sessao_min'] and (fim_normal is None or agora >= fim_normal):
                cfg_bug = {**cfg_bug, 'base_comprar_bombas': False}     # mesma regra: não estica a sessão sem fim
            achou, comprou = pegar_lootbug(cfg_bug, ponto, q, stop)
            ponto = (ponto + 1) % len(LOOTBUGS)
            prox_lootbug = time.time() + (0 if achou else 4)
            if achou:
                total['lootbugs'] += 1
                q.put(f"Lootbug coletado ({total['lootbugs']})")
            if comprou:
                total[comprou] += 1
            if comprou == 'velocidade':
                # Não desperdiça o que foi pago: a sessão só fecha quando a velocidade comprada acabar.
                vel_fim = max(vel_fim, time.time()) + cfg['base_velocidade_min'] * 60
                if fim_sessao is not None:
                    fim_sessao = max(fim_sessao, vel_fim)
            elif comprou == 'bombas' and fim_sessao is not None:
                fim_sessao = max(fim_sessao, time.time() + cfg['base_bombas_min'] * 60)
            continue

        # 5) Estrelas: elas mudam de andar às xx:00 e xx:30. Com várias na lista, reveza: a chance de aparecer é
        #    por tela limpa no andar da estrela, então trocar de andar não perde progresso.
        if cacar:
            h = datetime.now()
            turno = (h.date(), h.hour, h.minute // 30)
            trocar = len(cacar) > 1 and agora >= prox_troca
            if (turno != estrela_em or trocar) and h.minute % 30 >= 1:
                if casa is None and falhas_casa < 3:
                    casa = seu_andar(cfg, q)
                    if casa is None:
                        falhas_casa += 1
                        q.put("Não consegui ler o seu andar" + ("; tentando de novo..." if falhas_casa < 3 else
                              ": o robô não vai voltar a ele antes de fechar."))
                        stop.wait(3)
                        continue
                    q.put(f"Seu andar anotado: {nome_andar(casa)}")
                if trocar:
                    alvo = (alvo + 1) % len(cacar)
                    prox_troca = agora + cfg['base_estrela_minutos'] * 60
                estrela_em = turno
                ok = ir_para_estrela(cfg, cacar[alvo], q, stop)
                q.put(f"Indo para o andar de {cacar[alvo]}" if ok else f"Não achei {cacar[alvo]} no Stargazing")
                if ok and casa:
                    guardar_andar(casa, andar_atual(cfg, q))
                if not ok:
                    prox_troca = 0.0              # com várias, tenta logo a próxima
                    stop.wait(5)
                continue

        if agora >= prox_status:
            prox_status = agora + 10
            q.put(f"Farm base | Golden Rainbow: {total['gr']} | estrelas tocadas: {total['estrelas']} | "
                  f"lootbugs: {total['lootbugs']} | velocidade 2x: {total['velocidade']} | "
                  f"bombas 10x: {total['bombas']} | loja: {total['freebies']}")
        stop.wait(0.05)


class _UltimaEntrada(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]


def voce_jogando(segundos=30):
    """True se a janela do BlueStacks está na frente e houve mouse ou teclado há pouco (o robô não conta: ele
    toca pelo ADB). Nesse caso o robô espera, para não fechar um menu ou o jogo no meio do que você faz."""
    try:
        u = ctypes.windll.user32
        titulo = ctypes.create_unicode_buffer(200)
        u.GetWindowTextW(ctypes.c_void_p(u.GetForegroundWindow()), titulo, 200)
        ult = _UltimaEntrada(ctypes.sizeof(_UltimaEntrada), 0)
        u.GetLastInputInfo(ctypes.byref(ult))
        parado_ha = ((ctypes.windll.kernel32.GetTickCount() - ult.dwTime) & 0xFFFFFFFF) / 1000
        return 'BlueStacks' in titulo.value and parado_ha < segundos
    except Exception:
        return False


def _pausa_com_jogo_fechado(cfg, q, stop):
    """Fecha o jogo e o BlueStacks até a próxima sessão; os minérios seguem rendendo offline."""
    q.put("Sessão encerrada: fechando o jogo...")
    S.fechar_jogo_seguro(cfg['pacote_obelisk'])
    fim = time.time() + cfg['base_pausa_min'] * 60
    while time.time() < fim:
        falta = int((fim - time.time()) // 60) + 1
        q.put(f"Modo econômico: jogo fechado. Próxima sessão às {datetime.fromtimestamp(fim):%H:%M} (em {falta} min)")
        if stop.wait(min(60, max(0.1, fim - time.time()))):
            return False
    q.put("Abrindo o jogo para uma nova sessão...")
    if not S.abrir_bluestacks(cfg['caminho_bluestacks']):
        q.put("ERRO: Falha ao reabrir o BlueStacks.")
        return False
    if stop.is_set():
        return False
    S.abrir_jogo(cfg['pacote_obelisk'])
    return True
