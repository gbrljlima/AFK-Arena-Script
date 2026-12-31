# auto_upgrades.py
# Comprador automático de melhorias do evento de Natal (Training + Refinery).
#
# Como decide: calcula, com um modelo da luta contra o Snow King da onda 10, quanto de
# "vida efetiva" cada nível extra de cada melhoria adiciona POR unidade de custo, e compra a
# melhor que dá para pagar. Lê níveis e custos da tela (OCR com a fonte do jogo) e confere o
# resultado de cada compra. Só mexe em uma lista fixa de melhorias (WHITELIST abaixo).
#
# Importante: tudo aqui usa moedas/barras do próprio evento. Gemas só são gastas se já
# estiverem refinadas em barras de gema (este módulo NUNCA refina gemas).

import os
import threading
import time
import traceback
import types
from datetime import datetime

import cv2
import numpy as np

import script as S

# ----------------------------------------------------------------------------
# OCR (fonte do jogo: glifos de 12x22 px; "/" tem ~14x28; "v" de "Lv" ~14x16)
# ----------------------------------------------------------------------------
_BANCO = {}


def carregar_banco(caminho):
    global _BANCO
    z = np.load(caminho)
    _BANCO = {k: z[k] for k in z.files}


def _componentes(crop):
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    comps = sorted((tuple(int(v) for v in st[i][:4]) for i in range(1, n) if st[i][4] > 6),
                   key=lambda s: s[0])
    return m, comps


def _classificar(m, caixa):
    x, y, w, h = caixa
    gl = cv2.resize(m[y:y + h, x:x + w], (12, 22), interpolation=cv2.INTER_NEAREST).astype(int)
    melhor = (10 ** 9, '?')
    for ch, ts in _BANCO.items():
        for t in ts:
            dist = int(np.abs(gl - t.astype(int)).sum()) // 255
            if dist < melhor[0]:
                melhor = (dist, ch)
    return melhor


def _digitos(m, comps):
    out = ''
    for c in comps:
        if not (20 <= c[3] <= 24 and c[2] <= 13):
            continue
        dist, ch = _classificar(m, c)
        if dist > 70:       # glifo desconhecido: não arrisca
            return None
        out += ch
    return out or None


def ler_numero(crop):
    m, comps = _componentes(crop)
    s = _digitos(m, comps)
    return int(s) if s else None


def ler_nivel(crop):
    """Lê 'a/b' (opcionalmente precedido de 'Lv'). Retorna (a, b) ou None."""
    m, comps = _componentes(crop)
    for i, c in enumerate(comps):                       # descarta 'L' e 'v'
        if 14 <= c[3] <= 18 and c[2] >= 12:
            comps = comps[i + 1:]
            break
    barra = next((i for i, c in enumerate(comps) if c[3] >= 25), None)
    if barra is None:
        return None
    a, b = _digitos(m, comps[:barra]), _digitos(m, comps[barra + 1:])
    if a is None or b is None:
        return None
    return int(a), int(b)


# ----------------------------------------------------------------------------
# Modelo da luta (validado contra os stats do painel do jogador)
# ----------------------------------------------------------------------------
import config as _config


def boss_da_onda(onda):
    """Snow King na onda `onda`. Medido nas ondas 5 (264 de vida, ataque 9) e 10 (444, ataque 17):
    a vida cresce 36 por onda e o ataque 1,6 por onda. Valores para ondas > 10 são EXTRAPOLAÇÃO."""
    return dict(hp=264 + 36 * (onda - 5), atk=round(9 + 1.6 * (onda - 5)), armor=1, acc=10, dodge=5,
                crit=0.10, cdmg=2.5, atime=1.20)


BOSS = boss_da_onda(getattr(_config, 'ONDA_BOSS_ALVO', 10))


def stats(niv, boons):
    return dict(
        hp=90 + 80 + 4 * niv['vit'] + 15 * niv['gem_hp'] + 4 * niv['bola_hp'],   # +80: Juggernaut
        atk=8 + niv['str'] + 5 * niv['gem_atk'] + niv['bola_atk'] + 2 * niv['cookie_atk'] + boons.get('atk', 0),
        armor=2 + niv['tou'] + boons.get('armor', 0),
        atime=2.0 - 0.02 * niv['swi'] - boons.get('atime', 0.3),
        crit=0.10 + 0.01 * niv['pre'] + 0.01 * niv['cookie_crit'] + boons.get('crit', 0.03),
        cdmg=2.0 + 0.05 * niv['fero'],
        dodge=5 + niv['foot'],
        acc=niv['keen'],
        ls_ch=0.003 * niv['blood'] + 0.003 * niv['gem_ls'],
        ls_amt=0.10,
        regen=0.2 * niv.get('rec', 0),                  # Recovery: +0,2 de vida/s por nível
        # O chefe foi medido com Weary Enemies e Armor Shred no nível 5: acima disso, o chefe fica
        # mais fraco (-1 de ataque / -1 de armadura por nível, armadura nunca abaixo de 0).
        inim_atk=niv.get('weary', 5) - 5,
        inim_armor=niv.get('shred', 5) - 5,
    )


def _acerto(acc, dodge):
    return min(1.0, max(0.0, 1 - max(0, dodge - acc) / 100))


def dano_esperado(P, B=BOSS):
    armor_b = max(0, B['armor'] - P.get('inim_armor', 0))
    atk_b = B['atk'] - P.get('inim_atk', 0)
    dp = max(1, P['atk'] - armor_b)
    mp = dp * (1 + P['crit'] * (P['cdmg'] - 1))
    dps = mp * _acerto(P['acc'], B['dodge']) / P['atime']
    t = B['hp'] / dps
    db = max(1, atk_b - P['armor'])
    mb = db * (1 + B['crit'] * (B['cdmg'] - 1))
    ataques = t / B['atime'] * _acerto(B['acc'], P['dodge'])
    cura = (t / P['atime']) * P['ls_ch'] * P['ls_amt'] * mp + P.get('regen', 0) * t
    return ataques * mb - cura


def ganho_efetivo(niv, chave, boons):
    """Vida efetiva ganha ao subir 1 nível de `chave` (dano evitado + vida extra)."""
    p0 = stats(niv, boons)
    n2 = dict(niv)
    n2[chave] += 1
    p1 = stats(n2, boons)
    return (dano_esperado(p0) - dano_esperado(p1)) + (p1['hp'] - p0['hp'])


# ----------------------------------------------------------------------------
# Telas
# ----------------------------------------------------------------------------
ABA_Y = 1675
ABAS = {'fight': 140, 'refinery': 340, 'training': 540, 'snowflakes': 740, 'rewards': 940}

# Training: chave -> (x da coluna do nó, nível máximo esperado). Os nós são achados por ÍCONE
# (config.IMG_TREINO), porque a posição muda com o banner de boon pendente e com a rolagem.
# Toughness (maximizada), Footwork, Bloodlust, Keen Eye e Recovery têm valor baixo no modelo e
# ficam de fora (Recovery foi comprado à mão até o nível 5).
TREINO = {
    'vit': (540, 30), 'str': (340, 20), 'swi': (740, 20), 'pre': (840, 25),
    'shred': (640, 10), 'fero': (840, 25), 'weary': (840, 15),
}
N_VISTAS_TREINO = 5       # topo + até 4 deslizes lentos de 300 px (~350 px de rolagem cada)
DESLIZE_TREINO = "input swipe 60 1250 60 950 600"   # x=60: fora das colunas dos nós
# Refinery: chave -> (modelo/pool de barra, nível máximo esperado)
REFINERY = {
    'gem_atk': ('gem', 10), 'gem_hp': ('gem', 10),
    'bola_atk': ('bola', 15), 'bola_hp': ('bola', 15),
    'cookie_atk': ('cookie', 10), 'cookie_crit': ('cookie', 15),
}


def _log(msg, q=None):
    linha = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(linha)
    try:
        with open('auto_upgrades_log.txt', 'a', encoding='utf-8') as f:
            f.write(linha + '\n')
    except OSError:
        pass
    if q is not None:
        q.put(msg)


def _tap(x, y, ms=100):
    S.toque_longo(x, y, ms=ms)


def _img_estavel(tentativas=6):
    """Screenshot só depois que a tela parou de se mover (evita ler durante rolagem/animação)."""
    ant = S.screenshot_array()
    for _ in range(tentativas):
        time.sleep(0.3)
        img = S.screenshot_array()
        if ant is not None and img is not None and np.abs(img[200:1620].astype(int) - ant[200:1620].astype(int)).mean() < 1.0:
            return img
        ant = img
    return ant


def _botao_vivo(img, x0, x1, y0, y1):
    """Fração de pixels vermelho-vivo do botão de custo (~0,79 se dá para pagar; 0 se não)."""
    reg = img[y0:y1, x0:x1].astype(int)
    b, g, r = reg[..., 0], reg[..., 1], reg[..., 2]
    return float(((r > 140) & (g < 80) & (b < 90)).mean())


def _botao_laranja(img, x0, x1, y0, y1):
    """Fração laranja do botão: o jogo pede 'confirmar' em compras de gema (segundo toque)."""
    reg = img[y0:y1, x0:x1].astype(int)
    b, g, r = reg[..., 0], reg[..., 1], reg[..., 2]
    return float(((r > 200) & (g > 100) & (g < 180) & (b < 90)).mean())


def _ir_para_aba(nome):
    _tap(ABAS[nome], ABA_Y)
    time.sleep(1.6)


def _rolar_ao_topo(x, y0, y1, vezes=5):
    for _ in range(vezes):
        S.executar_adb(f"input swipe {x} {y0} {x} {y1} 300")
        time.sleep(0.45)
    time.sleep(0.6)


def _garantir_evento(cfg, q, stop):
    """Garante que a interface do evento (abas Fight/Refinery/...) está aberta."""
    for _ in range(12):      # sobra espaço para fechar os popups de abertura (Offline Gains: Confirm + Close)
        if stop.is_set():
            return False
        img = S.screenshot_array()
        if img is None:
            time.sleep(2)
            continue
        if (S.achar_template(img, cfg['tab_snowflakes'], 0.85, y0=1700, y1=1780)
                or S.achar_template(img, cfg['tab_rewards'], 0.85, y0=1700, y1=1780)):
            return True
        botao = S.achar_botao_evento(img, cfg)
        if botao:
            _log("Abrindo o evento...", q)
            _tap(*botao)
            time.sleep(3)
        elif S.fechar_popup_de_abertura(img, cfg):
            q.put("Fechando popup de abertura do jogo (Offline Gains)...")
        else:
            q.put("Aguardando o mapa principal ou o evento...")
            time.sleep(2)
    return False


# ----------------------------------------------------------------------------
# Training
# ----------------------------------------------------------------------------
def _ler_no_training(img=None):
    """Lê (nível, custo, fração viva do botão) do painel do nó selecionado, com retentativas."""
    for _ in range(3):
        im = img if img is not None else _img_estavel()
        nivel = ler_nivel(im[1371:1409, 560:712])
        vivo = _botao_vivo(im, 750, 985, 1450, 1520)
        # x0=845: custos de 5 dígitos (>= 10000) começam mais à esquerda e eram lidos errado/None
        custo = ler_numero(im[1453:1511, 845:1000]) if vivo >= 0.3 else 0   # sem botão aceso, custo é irrelevante
        if nivel is not None and custo is not None:
            break
        img = None
        time.sleep(0.5)
    return nivel, custo, vivo


def _achar_no_training(img, cfg, chave):
    """Centro (x, y) do nó `chave` na tela, ou None. Só aceita nós totalmente visíveis (fora do
    cabeçalho e do painel de baixo) e na coluna esperada (ícones parecidos ficam em colunas diferentes)."""
    x0, _ = TREINO[chave]
    t = S._template(cfg['treino_' + chave])
    r = cv2.matchTemplate(img[200:1340], t, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(r >= 0.97)
    melhor = None
    for y, x in zip(ys, xs):
        cx, cy = int(x + t.shape[1] // 2), int(y + 200 + t.shape[0] // 2)
        if abs(cx - x0) <= 45 and 260 <= cy <= 1250 and (melhor is None or r[y, x] > melhor[2]):
            melhor = (cx, cy, float(r[y, x]))
    return (melhor[0], melhor[1]) if melhor else None


def _vista_training(k):
    """Rola o Training ao topo e desce k deslizes lentos. Retorna a imagem estável."""
    _rolar_ao_topo(60, 500, 1100)
    for _ in range(k):
        S.executar_adb(DESLIZE_TREINO)
        time.sleep(1.5)
    return _img_estavel()


def _passada_training(cfg, niv, boons, estado, q, stop):
    """Compra a melhor melhoria do Training que der para pagar. Retorna True se comprou."""
    if estado['compras'] >= cfg['max_compras']:
        return False
    _ir_para_aba('training')
    # 1) Lê todos os nós, vista a vista (rolando um pouco a cada vez). Só decide depois de ler tudo,
    #    para o ganho de cada nó usar os níveis já atualizados dos outros.
    leituras = {}                                   # chave -> (vista, nível, nmax, custo, vivo)
    _rolar_ao_topo(60, 500, 1100)
    for k in range(N_VISTAS_TREINO):
        if stop.is_set():
            return False
        if k:
            S.executar_adb(DESLIZE_TREINO)
            time.sleep(1.5)
        img = _img_estavel()
        for chave, (_, nmax) in TREINO.items():
            if chave in leituras or chave in estado['bloqueados']:
                continue
            pos = _achar_no_training(img, cfg, chave)
            if pos is None:
                continue
            _tap(*pos)
            time.sleep(0.9)
            nivel, custo, vivo = _ler_no_training()
            if nivel is None or custo is None or nivel[1] != nmax:
                _log(f"Training {chave}: leitura inesperada (nível={nivel}, custo={custo}); ignorado.")
                leituras[chave] = None
                continue
            niv[chave] = nivel[0]
            leituras[chave] = (k, nivel[0], nmax, custo, vivo)
    candidatos = []
    for chave, lei in leituras.items():
        if lei is None:
            continue
        k, nv, nmax, custo, vivo = lei
        if nv >= nmax or vivo < 0.3 or not custo:
            continue
        g = ganho_efetivo(niv, chave, boons)
        candidatos.append((g / custo, chave, k, custo, nv, g, nmax))
    if not candidatos:
        return False
    candidatos.sort(reverse=True)
    razao, chave, kv, custo, nv, g, nmax = candidatos[0]
    # 2) Volta à vista do vencedor, o acha de novo e SÓ segue se o painel for mesmo dele: nível,
    #    nível máximo e custo iguais aos lidos antes (bug antigo: o toque falhava e a compra caía em outro nó).
    selecionado = False
    nivel = custo2 = None
    for _ in range(3):
        img = _vista_training(kv)
        pos = _achar_no_training(img, cfg, chave)
        if pos is None:
            continue
        _tap(*pos)
        time.sleep(1.0)
        nivel, custo2, vivo = _ler_no_training()
        if (nivel is not None and nivel[1] == nmax and nivel[0] == nv
                and custo2 == custo and vivo >= 0.3):
            selecionado = True
            break
    if not selecionado:
        _log(f"Training {chave}: não consegui reselecionar o nó (painel mostra nível={nivel}, custo={custo2}); "
             f"abortando esta rodada sem comprar.", q)
        estado['bloqueados'].add(chave)
        return False
    if cfg.get('simulacao'):
        _log(f"SIMULAÇÃO Training {chave}: compraria nível {nv} -> {nv + 1} por {custo} moedas "
             f"(+{g:.1f} vida efetiva, {razao * 1000:.1f}/1000 moedas)", q)
        niv[chave] = nv + 1
        estado['compras'] += 1
        estado['bloqueados'].add(chave)
        return True
    _tap(865, 1485)                         # botão de custo
    time.sleep(1.0)
    novo, _, _ = _ler_no_training()
    if novo is not None and novo[1] == nmax and novo[0] == nv + 1:
        niv[chave] = nv + 1
        estado['compras'] += 1
        _log(f"COMPRA Training {chave}: nível {nv} -> {nv + 1} por {custo} moedas "
             f"(+{g:.1f} vida efetiva, {razao * 1000:.1f}/1000 moedas)", q)
        return True
    estado['bloqueados'].add(chave)
    _log(f"Training {chave}: a compra não foi confirmada (nível lido: {novo}); bloqueado nesta execução.", q)
    return False


# ----------------------------------------------------------------------------
# Refinery
# ----------------------------------------------------------------------------
def _ler_linha_refinery(img, y):
    nivel = ler_nivel(img[y - 52:y - 12, 665:805])
    vivo = _botao_vivo(img, 830, 960, y - 38, y + 38)
    # Só lê o custo se o botão estiver aceso: com os dígitos escurecidos o OCR falharia, e
    # uma linha que não dá para pagar é ignorada de qualquer forma.
    custo = ler_numero(img[y + 8:y + 54, 855:945]) if vivo >= 0.3 else 0
    return nivel, custo, vivo


# Cada pool de barras: linha-âncora (primeira da seção) e as linhas que o robô compra.
POOLS = {
    'gem':    ('gem_atk',    ['gem_atk', 'gem_hp']),
    'bola':   ('bola_atk',   ['bola_atk', 'bola_hp']),
    'cookie': ('cookie_atk', ['cookie_atk', 'cookie_crit']),
}


def _achar_linha(img, cfg, chave):
    pos = S.achar_template(img, cfg['refinery_' + chave], 0.985, y0=200, y1=1620)
    return pos[0][1] if pos else None


def _alinhar_pool(cfg, chaves, stop):
    """Rola a lista até TODAS as linhas do pool ficarem visíveis juntas (ou até o fim da lista).
    Assim a decisão de compra usa informação completa. Retorna a imagem ou None."""
    ancora = chaves[0]
    ultimo = None
    for _ in range(14):
        if stop.is_set():
            return None
        img = _img_estavel()
        if img is None:
            return None
        ys = {c: _achar_linha(img, cfg, c) for c in chaves}
        vis = [y for y in ys.values() if y is not None]
        if len(vis) == len(chaves) and all(250 <= y <= 1500 for y in vis):
            return img
        if ultimo is not None and np.abs(img[200:1620].astype(int) - ultimo.astype(int)).mean() < 1.0:
            return img if vis else None             # fim da lista: aceita o que estiver visível
        ultimo = img[200:1620].copy()
        ya = ys[ancora]
        if ya is not None:
            delta = ya - 440
            dist = int(max(80, min(abs(delta) / 0.9, 700)))
            if delta > 0:
                S.executar_adb(f"input swipe 450 1300 450 {1300 - dist} 450")
            else:
                S.executar_adb(f"input swipe 450 500 450 {500 + dist} 450")
        else:
            S.executar_adb("input swipe 450 1350 450 650 450")      # desce uma página
        time.sleep(1.0)
    return None


def _passada_refinery(cfg, niv, boons, estado, q, stop):
    """Para cada pool (de cima para baixo): alinha a lista e compra, pela melhor razão
    ganho/custo, enquanto houver algo acessível. Retorna True se comprou algo."""
    _ir_para_aba('refinery')
    _rolar_ao_topo(450, 500, 1300)
    comprou_algo = False
    for pool, (ancora, chaves) in POOLS.items():
        if stop.is_set() or estado['compras'] >= cfg['max_compras']:
            break
        if pool == 'gem' and not cfg['usar_gema']:
            continue
        if _alinhar_pool(cfg, chaves, stop) is None:
            _log(f"Refinery: não achei a seção '{pool}'; pulando.", q)
            continue
        while not stop.is_set() and estado['compras'] < cfg['max_compras']:
            img = _img_estavel()
            achadas = []
            for chave in chaves:
                if chave in estado['bloqueados']:
                    continue
                y = _achar_linha(img, cfg, chave)
                if y is None:
                    continue
                nivel, custo, vivo = _ler_linha_refinery(img, y)
                if nivel is None or custo is None or nivel[1] != REFINERY[chave][1]:
                    _log(f"Refinery {chave}: leitura inesperada (nível={nivel}, custo={custo}); ignorado.")
                    continue
                niv[chave] = nivel[0]
                if nivel[0] >= nivel[1] or vivo < 0.3:
                    continue
                g = ganho_efetivo(niv, chave, boons)
                achadas.append((g / custo, chave, y, custo, nivel[0], g))
            if not achadas:
                break
            achadas.sort(reverse=True)
            razao, chave, y, custo, nv, g = achadas[0]
            if cfg.get('simulacao'):
                _log(f"SIMULAÇÃO Refinery {chave}: compraria nível {nv} -> {nv + 1} por {custo} barras de {pool} "
                     f"(+{g:.1f} vida efetiva, {razao:.2f}/barra)", q)
                niv[chave] = nv + 1
                estado['compras'] += 1
                estado['bloqueados'].add(chave)
                comprou_algo = True
                continue
            _tap(895, y)
            time.sleep(0.7)
            img = _img_estavel()
            if _botao_laranja(img, 830, 960, y - 38, y + 38) > 0.3:      # pediu confirmação
                _tap(895, y)
                time.sleep(1.0)
                img = _img_estavel()
            y2 = _achar_linha(img, cfg, chave)
            novo = _ler_linha_refinery(img, y2)[0] if y2 is not None else None
            if novo is not None and novo[0] == nv + 1:
                niv[chave] = nv + 1
                estado['compras'] += 1
                comprou_algo = True
                _log(f"COMPRA Refinery {chave}: nível {nv} -> {nv + 1} por {custo} barras de {pool} "
                     f"(+{g:.1f} vida efetiva, {razao:.2f}/barra)", q)
            else:
                estado['bloqueados'].add(chave)
                _log(f"Refinery {chave}: a compra não foi confirmada (nível lido: {novo}); "
                     f"bloqueado nesta execução.", q)
    return comprou_algo


def _enfileirar_barras(cfg, q, stop):
    """Gingerbread e Sleigh Bell não refinam sozinhas (o "Auto" de cada uma é uma melhoria cara):
    enfileira o máximo que o minério paga ("Max"). Nunca toca na máquina de gemas.
    Retorna True se enfileirou alguma."""
    if not cfg.get('usar_fila_barras'):
        return False
    _ir_para_aba('refinery')
    _rolar_ao_topo(450, 500, 1300)
    fez = False
    for chave in ('pao', 'sino'):
        if stop.is_set():
            break
        img = _img_estavel()
        if img is None:
            break
        pos = S.achar_template(img, cfg['maq_' + chave], 0.97, y0=300, y1=1450)
        if not pos:
            _log(f"Fila de barras: não achei a máquina '{chave}'; pulando.", q)
            continue
        ymax = pos[0][1] + 37                      # botão "Max" fica 37 px abaixo do centro do ícone
        if _botao_vivo(img, 830, 960, ymax - 38, ymax + 38) < 0.3:
            continue                               # sem minério para uma barra (ou fila cheia)
        if cfg.get('simulacao'):
            _log(f"SIMULAÇÃO Fila de barras: enfileiraria '{chave}' (Max)", q)
            continue
        _tap(898, ymax)
        time.sleep(1.2)
        _log(f"Fila de barras: '{chave}' enfileirado (Max).", q)
        fez = True
    return fez


# ----------------------------------------------------------------------------
# Snowflakes (melhorias que aumentam a renda de flocos)
# ----------------------------------------------------------------------------
FLOCOS = {'auto': 25, 'taxa': 20, 'dourado': 15, 'mult_dourado': 10, 'arcoiris': 10}


def renda_flocos(n, manual):
    """Flocos por unidade de tempo (relativo): taxa de queda x valor médio por floco x fração pega.
    Dourado: chance 2%/nível, vale (5+nível)x. Arco-íris: chance 1%/nível, vale 30x.
    Captura automática: 4%/nível; o resto é pego pelo robô com probabilidade `manual`."""
    taxa = 1 + 0.05 * n['taxa']
    ev = 1 + 0.02 * n['dourado'] * (4 + n['mult_dourado']) + 0.01 * n['arcoiris'] * 29
    auto = min(1.0, 0.04 * n['auto'])
    pega = auto + (1 - auto) * manual
    return taxa * ev * pega


def _passada_flocos(cfg, niv_f, custos, estado, q, stop):
    """Compra a melhoria de renda de flocos com melhor retorno (ganho de renda por floco gasto).
    Se a melhor ainda não está acessível, espera juntar (não gasta nas piores). True se comprou."""
    if estado['compras'] >= cfg['max_compras']:
        return False
    _ir_para_aba('snowflakes')
    _rolar_ao_topo(450, 500, 1300)
    img = _img_estavel()
    if img is None:
        return False
    linhas = {}
    for chave, nmax in FLOCOS.items():
        y = _achar_linha_flocos(img, cfg, chave)
        if y is None:
            continue
        nivel, custo, vivo = _ler_linha_refinery(img, y)
        if nivel is None or nivel[1] != nmax or (vivo >= 0.3 and custo is None):
            _log(f"Flocos {chave}: leitura inesperada (nível={nivel}, custo={custo}); ignorado.")
            continue
        niv_f[chave] = nivel[0]
        if vivo >= 0.3:
            custos[chave] = custo
        linhas[chave] = (y, vivo >= 0.3, nivel[0] >= nmax)
    base = renda_flocos(niv_f, cfg['flocos_manual'])
    opcoes = []
    for chave, (y, vivo, maximo) in linhas.items():
        if maximo or chave in estado['bloqueados'] or chave not in custos:
            continue
        n2 = dict(niv_f)
        n2[chave] += 1
        ganho = renda_flocos(n2, cfg['flocos_manual']) / base - 1
        opcoes.append((ganho / custos[chave], chave, y, vivo, custos[chave], ganho))
    if not opcoes:
        return False
    opcoes.sort(reverse=True)
    roi, chave, y, vivo, custo, ganho = opcoes[0]
    if not vivo:
        _log(f"Flocos: melhor opção é '{chave}' (+{ganho:.1%} de renda por {custo} flocos), "
             f"ainda não acessível; juntando flocos.", q)
        return False
    if cfg.get('simulacao'):
        _log(f"SIMULAÇÃO Flocos {chave}: compraria nível {niv_f[chave]} -> {niv_f[chave] + 1} por {custo} flocos "
             f"(+{ganho:.1%} de renda)", q)
        niv_f[chave] += 1
        estado['compras'] += 1
        estado['bloqueados'].add(chave)
        return True
    nv = niv_f[chave]
    _tap(895, y)
    time.sleep(1.0)
    img = _img_estavel()
    y2 = _achar_linha_flocos(img, cfg, chave)
    novo = _ler_linha_refinery(img, y2)[0] if y2 is not None else None
    if novo is not None and novo[0] == nv + 1:
        niv_f[chave] = nv + 1
        estado['compras'] += 1
        _log(f"COMPRA Flocos {chave}: nível {nv} -> {nv + 1} por {custo} flocos "
             f"(+{ganho:.1%} de renda de flocos)", q)
        return True
    estado['bloqueados'].add(chave)
    _log(f"Flocos {chave}: a compra não foi confirmada (nível lido: {novo}); bloqueado nesta execução.", q)
    return False


def _achar_linha_flocos(img, cfg, chave):
    pos = S.achar_template(img, cfg['flocos_' + chave], 0.985, y0=200, y1=1620)
    return pos[0][1] if pos else None


# ----------------------------------------------------------------------------
# Principal
# ----------------------------------------------------------------------------
def melhorias_automaticas(app_instance):
    q = app_instance.status_queue
    try:
        _executar(app_instance)
    except Exception as e:
        print(f"ERRO em melhorias_automaticas: {e}")
        traceback.print_exc()
        q.put(f"ERRO: {e}")
    finally:
        q.put("DONE")


def _fase(app, alvo, segundos):
    """Roda `alvo` (um loop que não envia DONE) numa thread própria, com stop_event próprio, por até
    `segundos` ou até o usuário clicar em Parar (app.stop_event)."""
    proxy = types.SimpleNamespace(status_queue=app.status_queue, count_queue=app.count_queue,
                                  stop_event=threading.Event(), get_configs=app.get_configs,
                                  check_var_fixa=getattr(app, 'check_var_fixa', None),
                                  vigia=getattr(app, 'vigia', None))

    def roda():
        try:
            alvo(proxy)
        except Exception as e:
            traceback.print_exc()
            app.status_queue.put(f"ERRO: {e}")

    th = threading.Thread(target=roda, daemon=True)
    th.start()
    t0 = time.time()
    while th.is_alive() and time.time() - t0 < segundos and not app.stop_event.is_set():
        time.sleep(1)
    proxy.stop_event.set()
    th.join(timeout=90)


def natal_com_melhorias(app, minutos_farm=20):
    """Evento de Natal com compras: alterna farm (`minutos_farm` min) e uma passada de compras de melhorias,
    tudo numa automação só (assim não é preciso parar o farm para comprar)."""
    q = app.status_queue
    cfg = app.get_configs()
    app.vigia = S.Vigia(cfg['vigia_segundos'], cfg['vigia_reaberturas'])   # um só para todas as fases
    try:
        while not app.stop_event.is_set():
            q.put(f"Farm do evento por {minutos_farm} min...")
            _fase(app, S._evento_natal_loop, minutos_farm * 60)
            if app.stop_event.is_set() or app.vigia.desistiu:
                break
            q.put("Comprando melhorias...")
            _fase(app, _executar, 25 * 60)
    except Exception as e:
        print(f"ERRO em natal_com_melhorias: {e}")
        traceback.print_exc()
        q.put(f"ERRO: {e}")
    finally:
        q.put("DONE")


def _executar(app):
    q, stop = app.status_queue, app.stop_event
    cfg = app.get_configs()
    carregar_banco(cfg['caminho_digitos'])
    niv = dict(cfg['niveis_iniciais'])
    boons = cfg['boons']
    estado = {'compras': 0, 'bloqueados': set()}
    niv_f = dict(auto=9, taxa=10, dourado=1, mult_dourado=1, arcoiris=0)      # lidos da tela a cada passada
    custos_f = dict(cfg.get('custos_flocos', {}))

    q.put("Iniciando ambiente...")
    if not S.abrir_bluestacks(cfg['caminho_bluestacks']):
        q.put("ERRO: Falha ao iniciar o BlueStacks.")
        return
    S.abrir_jogo(cfg['pacote_obelisk'])
    if not _garantir_evento(cfg, q, stop):
        q.put("Não consegui abrir a interface do evento.")
        return

    img = _img_estavel()
    import corrompido                               # aqui dentro: corrompido.py importa este módulo
    if img is not None and corrompido.evento_corrompido(img):
        corrompido.comprar(cfg, q, stop)
        return

    _enfileirar_barras(cfg, q, stop)                # transforma o minério acumulado no farm em barras
    limite_dano = cfg['margem_dano']
    while not stop.is_set() and estado['compras'] < cfg['max_compras']:
        if S.cancelar_compra_se_aberta(cfg, q):
            continue
        comprou = _passada_refinery(cfg, niv, boons, estado, q, stop)
        if stop.is_set():
            break
        comprou |= _passada_training(cfg, niv, boons, estado, q, stop)
        if cfg.get('usar_flocos') and not stop.is_set():
            while _passada_flocos(cfg, niv_f, custos_f, estado, q, stop) and not stop.is_set():
                comprou = True
        P = stats(niv, boons)
        d = dano_esperado(P)
        q.put(f"Dano esperado no chefe: {d:.0f} de {P['hp']:.0f} de vida | compras: {estado['compras']}")
        if d <= limite_dano * P['hp']:
            _log(f"Meta atingida: dano esperado {d:.0f} <= {limite_dano:.0%} da vida ({P['hp']:.0f}). Parando.", q)
            break
        if not comprou:
            _log("Nada acessível para comprar agora. Encerrando.", q)
            break
    _log(f"Fim. Compras nesta execução: {estado['compras']}", q)
    _ir_para_aba('fight')
