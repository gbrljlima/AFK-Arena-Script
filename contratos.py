"""Farm de contratos do Idle Obelisk Miner (menu Contracts).

Cada contrato pede barras de um minério e dá pontos; com o "Auto Complete" do jogo ligado, ele fecha sozinho quando
há barras. O que falta, e o robô faz aqui a cada passada:
  1) fabrica as barras de todos os minérios guardados (Craft > Craft All);
  2) espera os contratos fecharem em sequência;
  3) gasta os pontos nas melhorias que mais rendem por ponto (tudo zera no Prestige);
  4) manda o jogo para o andar do minério que o contrato atual pede (botão com a seta e o número do andar).
Nunca toca em "Skip" (custa gemas) nem em "Respec" (reembolso limitado por Prestige).
"""
import time

import cv2
import numpy as np

import auto_upgrades as A
import script as S

BOTAO_CRAFT = (120, 1815)
BOTAO_CONTRATOS = (360, 1815)
BOTAO_CRAFT_ALL = (760, 1718)
BOTAO_FECHAR = (660, 1815)
BOTAO_ANDAR = (216, 435)
CAIXA_AUTO = (178, 278)
BUY_1 = (240, 1718)
X_PRECO = 930
LISTA = (590, 1610)                       # faixa em que a linha inteira está visível (centro da linha)

# Ganho aproximado de um nível, em % do progresso. Só a comparação entre eles importa: compra o maior ganho por ponto.
PESOS = {
    'prestige': 9.0,         # pontos de prestige: ficam para sempre
    'bomba_contrato': 30.0,  # +1% de dano de bomba por contrato feito: enorme com centenas de contratos
    'super_crit': 2.0, 'crit_dano': 1.5, 'ultra_crit': 1.5,
    'venda': 4.0, 'veio': 2.5, 'andar_dourado': 2.0, 'veio_dourado': 1.0, 'velocidade': 3.0, 'arco_iris': 2.0,
    'super_estrela': 1.0, 'supernova': 0.5,
}
# Linhas sem imagem conhecida (as que você já tinha no máximo quando isto foi feito, ou de mundos novos).
PESO_MUNDO_1, PESO_OUTRAS = 6.0, 1.5
AUMENTO = 1.3                              # cada nível custa ~1,3x o anterior (tabelas da wiki)


def _tpl(cfg, nome):
    import os
    return os.path.join(cfg['pasta_contratos'], nome + '.png')


def _tocar(x, y):
    S.executar_adb(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} 60")


def _rolar(y0, y1, ms, espera):
    S.executar_adb(f"input swipe 40 {y0} 40 {y1} {ms}")      # x=40: fora dos botões
    time.sleep(espera)


def _abrir(cfg, botao, titulo, stop, tentativas=2):
    """Abre um menu do rodapé e confere pelo texto dele. Retorna a imagem ou None."""
    for _ in range(tentativas):
        _tocar(*botao)
        for _ in range(6):
            time.sleep(0.4)
            img = S.screenshot_array()
            if stop.is_set():
                return None
            if img is not None and na_tela(img, cfg, titulo):
                return img
    return None


def na_tela(img, cfg, titulo):
    y0, y1 = (1690, 1750) if titulo == 'craft_all' else (195, 245)
    return bool(S.achar_template(img, _tpl(cfg, titulo), 0.9, y0=y0, y1=y1))


def ler_contrato(img):
    """(número do contrato, pontos, andar do minério ou None)."""
    return A.ler_numero(img[140:180, 590:670]), A.ler_numero(img[140:180, 790:940]), A.ler_numero(img[418:452, 210:252])


def _esperar_contratos(cfg, stop, limite=20):
    """Espera o Auto Complete parar de fechar contratos. Retorna a última imagem e a leitura dela."""
    fim, ultimo, igual, img = time.time() + limite, None, 0, None
    while time.time() < fim and not stop.is_set():
        img = S.screenshot_array()
        if img is None or not na_tela(img, cfg, 'auto_complete'):
            return None, None
        lido = ler_contrato(img)
        igual = igual + 1 if lido == ultimo else 0
        ultimo = lido
        if igual >= 3:
            break
        time.sleep(0.5)
    return img, ultimo


def _auto_complete_ligado(img):
    x, y = CAIXA_AUTO
    return float((img[y - 22:y + 22, x - 24:x + 24].min(2) > 225).mean()) > 0.12


# ----------------------------------------------------------------------------
# Melhorias
# ----------------------------------------------------------------------------
def linhas(img, cfg):
    """Melhorias visíveis: dicts com y (centro), icone, preco, nivel, maximo, ativo e peso."""
    out = []
    for x, y in S.achar_template(img[:, 880:980], _tpl(cfg, 'pergaminho'), 0.85, y0=LISTA[0] - 40, y1=LISTA[1]):
        cy = y + 27
        if not LISTA[0] <= cy <= LISTA[1]:
            continue
        preco, nivel = A.ler_numero(img[cy - 2:cy + 38, 868:994]), A.ler_nivel(img[cy - 46:cy - 8, 716:842])
        if not preco or not nivel or nivel[0] >= nivel[1]:
            continue
        icone = img[cy - 36:cy + 40, 78:154].copy()
        quadro = img[cy - 50:cy + 54, 66:166]
        nota, nome = max((float(cv2.matchTemplate(quadro, S._template(_tpl(cfg, n)), cv2.TM_CCOEFF_NORMED).max()), n)
                         for n in PESOS)                      # a maior semelhança: alguns ícones se parecem
        nome = nome if nota > 0.9 else None
        b, g, r = img[cy + 48, 700].astype(int)                      # moldura: cinza no mundo 1, colorida nos outros
        peso = PESOS[nome] if nome else PESO_MUNDO_1 if max(b, g, r) - min(b, g, r) < 50 else PESO_OUTRAS
        out.append(dict(y=cy, icone=icone, preco=preco, nivel=nivel[0], maximo=nivel[1], peso=peso,
                        nome=nome or 'melhoria sem nome'))
    return sorted(out, key=lambda l: l['y'])


def _mesma(a, b):
    return float(cv2.matchTemplate(a, b[4:-4, 4:-4], cv2.TM_CCOEFF_NORMED).max()) > 0.93


def _barra_de_rolagem(img):
    """Linha onde começa a parte clara da barra de rolagem, à direita."""
    # Ela é translúcida: compara com o fundo logo ao lado, e só vale um trecho contínuo.
    claro = (img[500:1670, 1066:1078].astype(int).mean((1, 2)) - img[500:1670, 1040:1056].astype(int).mean((1, 2))) > 25
    cheio = np.convolve(claro, np.ones(60), 'valid') > 50
    return int(np.argmax(cheio)) // 6 if cheio.any() else None


def _paginas(cfg, stop):
    """Percorre a lista de cima a baixo, entregando a imagem de cada parada."""
    y = None
    for _ in range(12):                                      # o jogo reabre a lista onde ela estava
        _rolar(700, 1600, 200, 0.7)
        img = S.screenshot_array()
        if img is None or stop.is_set():
            return
        antes, y = y, _barra_de_rolagem(img)
        if y is not None and y == antes:
            break
    antes = None
    for _ in range(8):
        img = S.screenshot_array()
        if img is None or stop.is_set() or not na_tela(img, cfg, 'auto_complete'):
            return
        y = _barra_de_rolagem(img)
        if y == antes or S.achar_template(img, _tpl(cfg, 'unlock_world'), 0.9, y0=500, y1=1000):
            return                                           # fim da lista ou das melhorias liberadas
        antes = y
        yield img
        _rolar(1500, 900, 900, 1.0)


def planejar(lista, pontos):
    """Quantos níveis comprar de cada linha: sempre o maior ganho por ponto; se ele não cabe, guarda para ele.
    Retorna ({índice: níveis}, preço que está faltando juntar ou None)."""
    plano, preco, nivel = {}, [l['preco'] for l in lista], [l['nivel'] for l in lista]
    while True:
        ops = [i for i, l in enumerate(lista) if nivel[i] < l['maximo']]
        if not ops:
            return plano, None
        i = max(ops, key=lambda i: lista[i]['peso'] / preco[i])
        if preco[i] > pontos:
            return plano, preco[i]
        pontos -= preco[i]
        plano[i] = plano.get(i, 0) + 1
        nivel[i] += 1
        preco[i] = int(round(preco[i] * AUMENTO))


def _comprar_linha(cfg, linha, quantos, q, stop):
    """Compra até `quantos` níveis da linha visível. Confere o preço antes e os pontos depois de cada toque."""
    feitas, esperado = 0, linha['preco']
    while feitas < quantos and not stop.is_set():
        img = S.screenshot_array()
        if img is None or not na_tela(img, cfg, 'auto_complete'):
            break
        l = next((l for l in linhas(img, cfg) if abs(l['y'] - linha['y']) < 12 and _mesma(l['icone'], linha['icone'])), None)
        pontos = ler_contrato(img)[1]
        if not l or not pontos or l['preco'] > pontos or l['preco'] > esperado * 1.1 + 2:
            break
        _tocar(X_PRECO, l['y'])
        for _ in range(5):
            time.sleep(0.35)
            img = S.screenshot_array()
            depois = ler_contrato(img)[1] if img is not None else None
            if depois is not None and depois < pontos:
                break
        else:
            q.put(f"Contratos: não confirmei a compra de {l['nome']}")
            break
        feitas += 1
        esperado = l['preco'] * AUMENTO
        A._log(f"Contratos: {l['nome']} nível {l['nivel']} -> {l['nivel'] + 1} por {l['preco']} pontos", q)
    return feitas


def ler_plano(cfg, pontos, stop):
    """Lê a lista e decide as compras. Retorna ([(linha, níveis)], preço da próxima melhoria desejada)."""
    lista = []
    for img in _paginas(cfg, stop):
        for l in linhas(img, cfg):
            if not any(_mesma(l['icone'], o['icone']) for o in lista):
                lista.append(l)
    if stop.is_set() or not lista:
        return [], 0
    plano, falta = planejar(lista, pontos)
    return [(lista[i], n) for i, n in plano.items()], falta or 10 ** 9


def comprar_plano(cfg, plano, q, stop):
    """Percorre a lista uma vez e compra o que foi planejado."""
    img = S.screenshot_array()
    if img is None:
        return
    if img[BUY_1[1] - 20, BUY_1[0] - 60][1] < 130:           # "Buy 1" precisa estar selecionado (verde)
        _tocar(*BUY_1)
        time.sleep(0.6)
        img = S.screenshot_array()
        if img is None or img[BUY_1[1] - 20, BUY_1[0] - 60][1] < 130:
            return
    falta = list(plano)
    for img in _paginas(cfg, stop):
        while img is not None and falta and not stop.is_set():
            achado = next(((l, p) for l in linhas(img, cfg) for p in falta if _mesma(l['icone'], p[0]['icone'])), None)
            if not achado:
                break
            falta = [p for p in falta if p is not achado[1]]
            _comprar_linha(cfg, achado[0], achado[1][1], q, stop)
            time.sleep(0.4)
            img = S.screenshot_array()                       # a linha que chega ao máximo some e as outras sobem
        if not falta:
            break


def _craft_all_laranja(img):
    x, y = BOTAO_CRAFT_ALL
    b, g, r = img[y - 22, x - 70].astype(int)
    return r > 180 and 80 < g < 170 and b < 90


def fabricar_tudo(stop):
    """O primeiro toque deixa o botão laranja, pedindo confirmação; o segundo fabrica."""
    _tocar(*BOTAO_CRAFT_ALL)
    for _ in range(5):
        time.sleep(0.25)
        img = S.screenshot_array()
        if img is None or stop.is_set():
            return False
        if _craft_all_laranja(img):
            _tocar(*BOTAO_CRAFT_ALL)
            time.sleep(1.0)
            return True
    return False


# ----------------------------------------------------------------------------
# Passada completa
# ----------------------------------------------------------------------------
def passada(cfg, estado, q, stop):
    """Uma passada, a partir do mapa. `estado` guarda o contrato, o andar e o alvo de pontos entre as passadas.
    Retorna True se conseguiu ler os contratos. Quem chama fecha o menu (voltar ao mapa)."""
    plano = estado.pop('plano', None)                        # compras decididas na passada anterior
    if not plano:
        if _abrir(cfg, BOTAO_CRAFT, 'craft_all', stop) is None:
            return False
        if not fabricar_tudo(stop):
            q.put("Contratos: o Craft All não confirmou desta vez.")
    img = _abrir(cfg, BOTAO_CONTRATOS, 'auto_complete', stop)
    if img is None:
        return False
    if not _auto_complete_ligado(img):
        _tocar(*CAIXA_AUTO)
        time.sleep(0.8)
    img, lido = _esperar_contratos(cfg, stop)
    if not lido or lido[0] is None:
        return False
    if plano:
        comprar_plano(cfg, plano, q, stop)
    elif cfg['base_contratos_gastar'] and lido[1] and lido[1] >= estado.get('alvo', 0):
        estado['plano'], estado['alvo'] = ler_plano(cfg, lido[1], stop)
    if stop.is_set():
        return False
    if plano:
        img, lido = _esperar_contratos(cfg, stop, 8)
        if not lido or lido[0] is None:
            return False
    contrato, pontos, andar = lido
    estado.setdefault('inicio', contrato)
    if contrato < estado['inicio']:                          # Prestige: a contagem recomeçou
        estado.update(inicio=contrato, alvo=0)
    estado['mudou'] = contrato != estado.get('contrato')
    estado['contrato'] = contrato
    x, y = BOTAO_ANDAR
    aceso = float(img[y - 26:y + 26, x - 40:x + 40, 2].mean()) > 110
    if andar and aceso and not stop.is_set():
        _tocar(x, y)
        time.sleep(0.8)
    q.put(f"Contrato {contrato} ({contrato - estado['inicio']} feitos) | pontos: {pontos}"
          + (f" | andar {andar}" if andar and aceso else " | andar da barra bloqueado"))
    return True
