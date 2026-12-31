# corrompido.py
# Evento sazonal do Obelisk Miner no CORRUPTED MODE (depois da onda 100): farm de minérios e comprador.
# O modo normal (1ª corrida) continua em script.py / auto_upgrades.py; quem chama decide pela tela.
#
# Diferenças do modo normal:
#  - os minérios ficam parados numa grade fixa (2 colunas), então basta ver quais vagas estão ocupadas;
#  - os flocos são pegos sozinhos (captura automática em 100%), o robô não toca neles;
#  - o custo NÃO é lido da tela: vem da tabela da wiki (o jogo abrevia "166k"). Só o nível é lido;
#  - as linhas da Refinery/Snowflakes são achadas pelo título da seção + ordem, não por template de cada uma.
# Fonte das tabelas: https://shminer.miraheze.org/wiki/Events/Corrupted_Mode

import math
import os
import time
from datetime import datetime

import cv2
import numpy as np

import auto_upgrades as A
import config
import script as S

ABA_FIGHT = (140, 1675)


# ----------------------------------------------------------------------------
# Reconhecimento da tela
# ----------------------------------------------------------------------------
def tpl(cfg, nome):
    return os.path.join(cfg['pasta_corrompido'], nome + '.png')


def botao_evento(img, cfg):
    """Botão roxo do evento no mapa principal: (x, y) ou None."""
    p = S.achar_template(img, tpl(cfg, 'botao_evento'), 0.9, y0=300, y1=1600)
    return p[0] if p else None


def abas_visiveis(img, cfg):
    return bool(S.achar_template(img, cfg['tab_snowflakes'], 0.85, y0=1700, y1=1780)
                or S.achar_template(img, cfg['tab_rewards'], 0.85, y0=1700, y1=1780))


def evento_corrompido(img):
    """O ícone da aba Snowflakes é roxo no Corrupted Mode e ciano no normal. Só vale com as abas visíveis."""
    hsv = cv2.cvtColor(img[1650:1700, 715:765], cv2.COLOR_BGR2HSV)
    forte = hsv[..., 1] > 50
    roxo = forte & (hsv[..., 0] >= 130) & (hsv[..., 0] <= 165)
    ciano = forte & (hsv[..., 0] >= 80) & (hsv[..., 0] <= 115)
    return int(roxo.sum()) > 300 and int(roxo.sum()) > 2 * int(ciano.sum())


def na_luta(img, cfg):
    """A aba ativa fica com o ícone escurecido."""
    return bool(S.achar_template(img, tpl(cfg, 'luta_ativa'), 0.9, y0=1630, y1=1720)) and \
        float(img[1650:1700, 115:165].mean()) < 75


# ----------------------------------------------------------------------------
# Farm
# ----------------------------------------------------------------------------
COLUNAS_MINERIO = (300, 780)
LINHAS_MINERIO = tuple(498 + 96 * i for i in range(11))     # 498 ... 1458


def vagas_ocupadas(img):
    """Vagas da grade com algum minério (ou presente). O chão é todo roxo/lilás: conta o que NÃO é roxo,
    então serve para qualquer tipo de item, inclusive dourados e tipos novos."""
    ocup = []
    for x in COLUNAS_MINERIO:
        for y in LINHAS_MINERIO:
            hsv = cv2.cvtColor(img[y - 26:y + 26, x - 26:x + 26], cv2.COLOR_BGR2HSV)
            chao = (hsv[..., 0] >= 125) & (hsv[..., 0] <= 170)
            claro = hsv[..., 1] < 45                            # neve/nuvens do chão
            if float((~chao & ~claro).mean()) > 0.22:
                ocup.append((x, y))
    return ocup


def tocar_varios(pontos, repeticoes=2, ms=60):
    """Vários toques num comando só (muito mais rápido que um comando ADB por toque)."""
    S.executar_adb(' ; '.join(f"input swipe {x} {y} {x} {y} {ms}" for x, y in pontos for _ in range(repeticoes)))


def coletar(img, cfg):
    """Toca em todos os minérios da tela. Retorna quantas vagas estavam ocupadas."""
    vagas = vagas_ocupadas(img)
    if vagas:
        desvio = cfg['corr_offset']
        tocar_varios([(x, min(y + desvio, 1550)) for x, y in vagas], cfg['corr_toques'])
    return len(vagas)


# ----------------------------------------------------------------------------
# Tabelas (custo do nível n+1 = base * razão**n, ou base + soma*n quando há `soma`)
# ----------------------------------------------------------------------------
# Efeitos (somados ao painel do jogador/inimigo):
#   atk, hp: valor fixo, multiplicado pelos bônus percentuais | atk_x, hp_x: parcela do multiplicador próprio
#   armor, crit, cdmg, dodge, acc, regen, ls, ls_amt, atime | i_atk, i_cdmg, i_atime: no inimigo
#   moeda: bônus somado ao "Coin Bonus" | moeda_x: multiplicador | mult_*: melhorias de flocos
# compra=False: a linha existe (conta na ordem da seção), mas o robô não compra.
def _l(chave, nmax, base, razao=1.4, compra=True, soma=None, **ef):
    return dict(chave=chave, nmax=nmax, base=base, razao=razao, compra=compra, soma=soma, ef=ef)


SECOES_REFINERY = {
    # Escolher um boon é decisão permanente: "Unlock a Boon" fica de fora.
    'gem': [_l('gem_boon', 10, 10, compra=False), _l('gem_atk', 15, 2, atk=5), _l('gem_hp', 15, 3, hp=15),
            _l('gem_moeda', 10, 3, moeda=.20), _l('gem_ls', 10, 5, ls=.003), _l('gem_spawn', 10, 7, compra=False),
            _l('gem_auto', 1, 10, compra=False), _l('gem_hpx', 5, 50, soma=100, hp_x=.10),
            _l('gem_moedax', 10, 100, compra=False)],
    'bola': [_l('bola_tap', 10, 2, compra=False), _l('bola_auto', 18, 4, compra=False), _l('bola_atk', 20, 3, atk=1),
             _l('bola_hp', 20, 2, hp=4), _l('bola_refino', 1, 10, compra=False), _l('bola_arm', 15, 10, armor=1)],
    'cookie': [_l('cookie_atk', 15, 2, atk=2), _l('cookie_vel', 10, 3, compra=False), _l('cookie_crit', 15, 3, crit=.01),
               _l('cookie_moeda', 15, 5, moeda=.07), _l('cookie_refino', 1, 10, compra=False),
               _l('cookie_hp', 8, 12, hp=6)],
    'pao': [_l('pao_campo', 6, 3, compra=False), _l('pao_ouro', 10, 3, compra=False), _l('pao_cdmg', 20, 4, cdmg=.05),
            _l('pao_tempo', 5, 7, compra=False), _l('pao_refino', 1, 10, compra=False), _l('pao_fraco', 10, 15, i_atk=-1)],
    'sino': [_l('sino_moeda', 10, 3, moeda=.10), _l('sino_arm', 15, 4, armor=1), _l('sino_regen', 15, 8, regen=.4),
             _l('sino_atime', 8, 6, atime=-.02), _l('sino_refino', 1, 10, compra=False),
             _l('sino_esq', 15, 8, dodge=.5)],
    'azevinho': [_l('az_atk', 15, 5, atk=3), _l('az_hp', 12, 6, hp=8), _l('az_tap', 10, 4, compra=False),
                 _l('az_moedax', 10, 10, moeda_x=.05), _l('az_hpx', 5, 15, hp_x=.05),
                 _l('az_refino', 1, 10, compra=False)],
}

SECOES_FLOCOS = {
    'passivos': [_l('fl_auto', 25, 10, mult_auto=1), _l('fl_taxa', 20, 10, 1.25, mult_taxa=1),
                 _l('fl_dourado', 25, 100, mult_dourado=1), _l('fl_mult_d', 20, 250, mult_mdourado=1),
                 _l('fl_arco', 20, 500, mult_arco=1), _l('fl_mult_a', 20, 1000, mult_marco=1)],
    'ativos': [_l('fl_bola', 1, 100, compra=False), _l('fl_nevasca', 1, 2500, compra=False)],
    'melhorias': [_l('fl_atk', 30, 600, atk=2), _l('fl_tap', 30, 100, compra=False), _l('fl_hp', 35, 150, hp=6),
                  _l('fl_cdmg', 20, 800, cdmg=.02), _l('fl_hpx', 15, 5000, hp_x=.02), _l('fl_atkx', 15, 8000, atk_x=.02),
                  _l('fl_ouro', 10, 7000, compra=False), _l('fl_moedax', 10, 6000, moeda_x=.03)],
}

# Training: (coluna, ícone, nível máximo) identifica cada nó. Só os que não chegam ao máximo cedo;
# Vitality (99 níveis) é a primeira do alto da árvore.
# Os de baixo nível já vêm no máximo quando o Corrupted Mode avança (o robô não compra os que faltarem).
NOS = [
    dict(_l('vit', 99, 40, 1.15, hp=4), x=540, icone='no_vida'),
    dict(_l('passo', 20, 11000, 1.2, dodge=.5, acc=.5), x=240, icone='no_bota'),
    dict(_l('familia', 20, 9000, 1.2, compra=False), x=440, icone='no_refino'),
    dict(_l('corpo', 20, 35000, 1.2, hp=8), x=240, icone='no_vida'),
    dict(_l('punhos', 20, 40000, 1.2, compra=False), x=440, icone='no_tap'),
    dict(_l('dreno', 20, 44000, 1.2, i_atk=-1, i_cdmg=-.02), x=640, icone='no_escudo'),
    dict(_l('sanguessuga', 20, 48000, 1.2, ls_amt=.005, i_atime=.02), x=840, icone='no_fraco'),
    dict(_l('krampus', 15, 150000, 1.2, hp_x=.05, armor=2), x=240, icone='no_escudo'),
    dict(_l('ferramentas', 15, 120000, 1.2, moeda_x=.03), x=440, icone='no_tap'),
    dict(_l('melodia', 20, 160000, 1.2, atk=4, i_atk=-2), x=640, icone='no_bota'),
    dict(_l('yule', 20, 140000, 1.2, atk_x=.03, regen=.5), x=840, icone='no_ataque'),
    dict(_l('chapeu', 10, 600000, 1.2, hp_x=.10, dodge=.5), x=240, icone='no_vida'),
    dict(_l('carvao', 15, 575000, 1.2, atk=5, cdmg=.1), x=640, icone='no_tap'),
    dict(_l('biscoitos', 20, 525000, 1.2, regen=1, ls=.001), x=840, icone='no_bolsa'),
]


def custo(item, nivel):
    if item['soma']:
        return item['base'] + item['soma'] * nivel
    return item['base'] * item['razao'] ** nivel


# ----------------------------------------------------------------------------
# Modelo da luta
# ----------------------------------------------------------------------------
TEMPO_ATAQUE_MIN = 0.40          # teto de velocidade do jogo: abaixo disso não melhora
CAMPOS_JOGADOR = ('atk', 'armor', 'acc', 'dodge', 'crit', 'cdmg', 'ls', 'ls_amt', 'regen', 'atime')
Y_CAMPOS = tuple(328 + 44 * i for i in range(10))
Y_BONUS_MOEDA = 1076


def ler_decimal(crop):
    """Número alinhado à direita, com ponto e sufixo (%, x, s, /s): '47.50%' -> 47.5. None se não der."""
    m, comps = A._componentes(crop)
    grupo = []
    for c in reversed(comps):                    # só o último grupo: antes dele vem o nome do atributo
        if grupo and grupo[-1][0] - (c[0] + c[2]) > 22:
            break
        grupo.append(c)
    txt = ''
    for c in reversed(grupo):
        x, y, w, h = c
        if 20 <= h <= 24 and w <= 13:
            dist, ch = A._classificar(m, c)
            if dist > 70:
                return None
            txt += ch
        elif w <= 5 and h <= 5 and y > crop.shape[0] * 0.55 and txt and '.' not in txt:
            txt += '.'
        elif txt and txt[-1] != '.':
            break                                # chegou no sufixo
    try:
        return float(txt)
    except ValueError:
        return None


def ler_painel_jogador(img):
    """Atributos do painel do jogador ABERTO. Percentuais de crítico/lifesteal viram fração. None se falhar."""
    P = {k: ler_decimal(img[y - 18:y + 20, 370:521]) for k, y in zip(CAMPOS_JOGADOR, Y_CAMPOS)}
    vida = A.ler_nivel(img[258:294, 320:492])
    moeda = ler_decimal(img[Y_BONUS_MOEDA - 18:Y_BONUS_MOEDA + 20, 400:521])
    if None in P.values() or vida is None or moeda is None:
        return None
    for k in ('crit', 'ls', 'ls_amt'):
        P[k] /= 100
    P['hp'] = vida[1]
    P['moeda'] = moeda / 100
    plausivel = (1 <= P['cdmg'] <= 30 and 0.3 <= P['atime'] <= 2.5 and P['crit'] <= 2 and P['dodge'] <= 100
                 and P['atk'] >= 1 and P['hp'] >= 50)
    return P if plausivel else None


def _trocas(P, vida, dano, critico, erro, cadencia):
    """Luta contra um inimigo, em média até ele cair: (golpes que ele dá, soma do seu dano, soma do dano²).
    Enumera os golpes críticos, normais e errados. O dano além da vida do inimigo não conta (não cura)."""
    c, n = P['crit'] * (1 - erro), (1 - P['crit']) * (1 - erro)
    c = min(c, 1 - erro)
    n = 1 - erro - c
    vivos, golpes, util, util2, antes = {0.0: 1.0}, 0.0, 0.0, 0.0, 0.0
    atime = max(TEMPO_ATAQUE_MIN, P['atime'])
    for i in range(1, 40):
        p = sum(vivos.values())
        if p < 1e-3:
            break
        # O primeiro golpe dele sai em algum momento de 0 a PRIMEIRO_GOLPE s; os outros, a cada `cadencia`.
        t = i * atime
        ate_t = sum(min(1.0, max(0.0, (t - k * cadencia) / PRIMEIRO_GOLPE)) for k in range(int(t / cadencia) + 1))
        golpes += p * (ate_t - antes)
        antes = ate_t
        novo = {}
        for feito, prob in vivos.items():
            for d, q in ((dano * critico, c), (dano, n), (0.0, erro)):
                util += prob * q * min(d, vida - feito)
                util2 += prob * q * min(d, vida - feito) ** 2
                if q > 0 and feito + d < vida:
                    novo[feito + d] = novo.get(feito + d, 0) + prob * q
        vivos = novo
    return golpes, util, util2


def _saldo_na_onda(P, E, w):
    """(média, variância) da vida que você ganha ou perde ao passar pela onda `w`."""
    media, var = P['regen'] * VELOCIDADE_EVENTO * SEGUNDOS_POR_ONDA, 0.0
    for i, (por_onda, a, a0, r, r0, esq, prec, crit, cdmg, cadencia) in enumerate(INIMIGOS):
        vezes = 1 / 5 if i == 0 else INIMIGOS_POR_ONDA / (len(INIMIGOS) - 1)
        dano = max(1.0, P['atk'] - max(0, r * w + r0))
        golpes, util, util2 = _trocas(P, por_onda * (w + 1), dano, P['cdmg'], max(0, esq - P['acc']) / 100, cadencia)
        golpe, k = max(1.0, a * w + a0 + E['atk'] - P['armor']), max(1, cdmg + E['cdmg'])
        acerta = min(1, max(0.05, 1 - max(0, P['dodge'] - prec) / 100))
        sofre, cura = golpes * acerta * golpe * (1 + crit * (k - 1)), util * P['ls'] * P['ls_amt']
        media += vezes * (cura - sofre)
        var += vezes * (golpes * acerta * golpe ** 2 * (1 + crit * (k * k - 1)) + util2 * P['ls'] * P['ls_amt'] ** 2)
    return media, var


# Medido no painel do inimigo em 30/12/2026, ondas 51 a 385 (retas com erro < 1), já com as reduções da época
# (Power Sap 16 e Songbird 15): vida por onda, ataque, armadura, esquiva, precisão, crítico, dano crítico, cadência.
INIMIGOS = (
    (60, 2.4, -68, .4, -13, 5, 10, .10, 1.68, 1.6),        # Snow King (chefe a cada 5 ondas)
    (6, .667, -71, .4, -17, 12, 10, .05, 1.18, 0.7),       # Elf
    (8, 1.2, -71, .4, -17, 35, 0, .05, 1.18, 1.0),         # Pudding
    (15, 1.2, -71, .4, -16, 0, 0, .03, 1.18, 1.4),         # Tree
    (25, 1.05, -71, .4, -12, 0, 0, .02, 1.18, 1.8),        # Snowman
    (12, 1.5, -71, .4, -15, 5, 0, .05, 1.18, 1.2),         # Nutcracker
    (5, 3.0, -67, .4, -18, 0, 0, .20, 1.68, 1.3),          # Mimic
)
# Níveis lidos em 30/12: valem até a leitura de cada aba (os que já estão no máximo o robô não relê no Training).
NIVEIS_MEDIDOS = dict(yule=17, krampus=15, chapeu=10, az_hpx=5, gem_hpx=1, fl_atkx=12, fl_hpx=13)
REDUCOES_MEDIDAS = {'dreno': 16, 'melodia': 15}            # níveis que já estão nas retas acima
INIMIGOS_POR_ONDA, SEGUNDOS_POR_ONDA, VELOCIDADE_EVENTO = 3, 4.7, 1.3
PRIMEIRO_GOLPE = 0.65            # calibrado pelos golpes sofridos na corrida que caiu na onda 385


def reducoes(niveis):
    """Quanto o inimigo mudou desde a medição, pelos níveis de Power Sap e Songbird's Melody."""
    d = {k: niveis.get(k, n) - n for k, n in REDUCOES_MEDIDAS.items()}
    return dict(atk=-d['dreno'] - 2 * d['melodia'], cdmg=-.02 * d['dreno'], atime=0.0)


def forca(P, E):
    """Onda em que você cai, em média: +1 = uma onda mais longe. Acompanha a distribuição da sua vida onda a onda:
    ela não passa do máximo, e quem chega a zero sai da conta."""
    n, passo = 150, 10
    vida = (np.arange(n) + 0.5) * P['hp'] / n
    prob = np.zeros(n)
    prob[-1] = 1.0
    limites = np.arange(1, n) * P['hp'] / n
    cdf = np.vectorize(lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2))))
    zs = np.linspace(-8, 8, 3201)
    tabela = cdf(zs)
    onda = 100.0
    for w in range(100, 2000, passo):
        media, var = _saldo_na_onda(P, E, w + passo / 2)
        desvio = math.sqrt(max(var, 1.0))
        # T[i, j]: chance de ir da faixa i para a j; abaixo de zero sai, acima do máximo fica na última.
        z = (np.concatenate(([0.0], limites))[None, :] - vida[:, None] - media) / desvio
        acum = np.concatenate((np.interp(z, zs, tabela), np.ones((n, 1))), axis=1)
        T = np.diff(acum, axis=1)
        for _ in range(passo):
            prob = prob @ T
            onda += prob.sum()
        if prob.sum() < 1e-3:
            break
    return onda


# Quais melhorias alimentam cada multiplicador próprio: chave -> passo por nível
MULT = {'atk_x': {'fl_atkx': .02, 'yule': .03},
        'hp_x': {'fl_hpx': .02, 'krampus': .05, 'chapeu': .10, 'az_hpx': .05, 'gem_hpx': .10},
        'moeda_x': {'fl_moedax': .03, 'ferramentas': .03, 'az_moedax': .05}}


def _mult(niveis, tipo):
    return math.prod(1 + p * niveis.get(c, 0) for c, p in MULT[tipo].items())


def valor(item, P, E, niveis, peso_moeda):
    """Ondas a mais ao comprar 1 nível. `peso_moeda`: quantas ondas vale dobrar (em log) a renda de moedas."""
    ef, n = item['ef'], niveis.get(item['chave'], 0)
    P2, E2 = dict(P), dict(E)
    P2['atk'] += ef.get('atk', 0) * _mult(niveis, 'atk_x')
    P2['hp'] += ef.get('hp', 0) * _mult(niveis, 'hp_x')
    for tipo, campo in (('atk_x', 'atk'), ('hp_x', 'hp')):
        if tipo in ef:
            P2[campo] *= (1 + ef[tipo] * (n + 1)) / (1 + ef[tipo] * n)
    for k in ('armor', 'crit', 'cdmg', 'dodge', 'acc', 'regen', 'ls', 'ls_amt', 'atime'):
        P2[k] += ef.get(k, 0)
    for k in ('atk', 'cdmg', 'atime'):
        E2[k] += ef.get('i_' + k, 0)
    g = forca(P2, E2) - forca(P, E)
    if 'moeda' in ef:
        g += peso_moeda * math.log((1 + P['moeda'] + ef['moeda']) / (1 + P['moeda']))
    if 'moeda_x' in ef:
        g += peso_moeda * math.log((1 + ef['moeda_x'] * (n + 1)) / (1 + ef['moeda_x'] * n))
    return g


def aplicar(item, P, E, niveis):
    """Atualiza os atributos depois de uma compra (evita reabrir o painel a cada nível)."""
    ef, n = item['ef'], niveis.get(item['chave'], 0)
    P['atk'] += ef.get('atk', 0) * _mult(niveis, 'atk_x')
    P['hp'] += ef.get('hp', 0) * _mult(niveis, 'hp_x')
    for tipo, campo in (('atk_x', 'atk'), ('hp_x', 'hp')):
        if tipo in ef:
            P[campo] *= (1 + ef[tipo] * (n + 1)) / (1 + ef[tipo] * n)
    for k in ('armor', 'crit', 'cdmg', 'dodge', 'acc', 'regen', 'ls', 'ls_amt', 'atime', 'moeda'):
        P[k] += ef.get(k, 0)
    for k in ('atk', 'cdmg', 'atime'):
        E[k] += ef.get('i_' + k, 0)
    niveis[item['chave']] = n + 1


def renda_flocos_hora(n):
    """Flocos/hora com a captura automática. O arco-íris sai da fatia dos dourados e multiplica o dourado
    (dourado 21x e arco-íris 15x = 315x), conferido com o painel do jogo."""
    d = min(1, .02 * n.get('fl_dourado', 0))
    a = min(1, .01 * n.get('fl_arco', 0))
    md, ma = 5 + n.get('fl_mult_d', 0), 5 + n.get('fl_mult_a', 0)
    medio = (1 - d) + d * (1 - a) * md + d * a * md * ma
    por_hora = 450 * (1 + .05 * n.get('fl_taxa', 0)) / 2           # 450/h com a taxa no máximo (+100%)
    return por_hora * medio * min(1, .04 * n.get('fl_auto', 0))


def horas_restantes(cfg):
    fim = datetime.strptime(cfg['corr_fim_evento'], '%Y-%m-%d %H:%M')
    return max(0.0, (fim - datetime.now()).total_seconds() / 3600)


# ----------------------------------------------------------------------------
# Leitura das listas (Refinery e Snowflakes)
# ----------------------------------------------------------------------------
PASSO_LINHA, TITULO_LINHA, ENTRE_SECOES = 160, 105, 252
Y_VISIVEL = (255, 1585)          # centro de uma linha inteira na tela


def titulos(img, cfg, secoes):
    """{seção: y do centro da 1ª linha}, a partir dos títulos visíveis."""
    ini = {}
    for s in secoes:
        if s == 'azevinho':                       # título ainda não capturado
            continue
        # Todo título começa no mesmo x: sem isso "Upgrades" casaria dentro de "Active Upgrades".
        caminho = tpl(cfg, 'sec_' + s)
        x = 130 + S._template(caminho).shape[1] // 2
        pos = [p for p in S.achar_template(img, caminho, 0.93, y0=196, y1=1630) if abs(p[0] - x) <= 4]
        if pos:
            ini[s] = pos[0][1] + TITULO_LINHA
    # Seções sem template: a posição sai da vizinha (o espaçamento entre seções é fixo).
    if 'azevinho' in secoes and 'sino' in ini:
        ini['azevinho'] = ini['sino'] + 5 * PASSO_LINHA + ENTRE_SECOES
    if 'passivos' in secoes and 'passivos' not in ini and 'ativos' in ini:
        ini['passivos'] = ini['ativos'] - ENTRE_SECOES - 5 * PASSO_LINHA
    return ini


def deslocamento(antes, depois):
    """Quantos px a lista andou entre duas imagens (negativo = subiu). None se não der para casar.
    Usa várias faixas porque um floco pode cobrir uma delas."""
    votos = []
    for y in range(400, 1401, 125):
        faixa = antes[y:y + 150, 200:800]
        r = cv2.matchTemplate(depois[196:1630, 200:800], faixa, cv2.TM_CCOEFF_NORMED)
        _, nota, _, pos = cv2.minMaxLoc(r)
        if nota >= 0.9:
            votos.append(pos[1] + 196 - y)
    for v in votos:
        if sum(abs(v - o) <= 3 for o in votos) >= 2:
            return v
    return None


class Lista:
    """Lê as linhas de uma aba enquanto rola. Lembra onde cada seção está mesmo com o título fora da tela
    (há seções mais altas que a tela)."""

    def __init__(self, cfg, secoes):
        self.cfg, self.secoes, self.ini, self.ant = cfg, secoes, {}, None

    def ler(self, img):
        """{chave: (y, nível, dá para pagar)} das linhas inteiras. Confere o nível máximo de cada uma."""
        if self.ant is not None and self.ini:
            d = deslocamento(self.ant, img)
            self.ini = {k: y + d for k, y in self.ini.items()} if d is not None else {}
        self.ini.update(titulos(img, self.cfg, self.secoes))      # título visível corrige a conta
        self.ant = img
        self.faltou = set()                       # linhas na tela que não deu para ler
        out = {}
        for s, y0 in self.ini.items():
            for i, item in enumerate(self.secoes[s]):
                y = y0 + i * PASSO_LINHA
                if not Y_VISIVEL[0] <= y <= Y_VISIVEL[1]:
                    continue
                nivel = A.ler_nivel(img[y - 52:y - 12, 665:805])
                if nivel is None or nivel[1] != item['nmax'] or nivel[0] > nivel[1]:
                    self.faltou.add(item['chave'])
                    continue                      # bloqueada, coberta por um floco ou tela inesperada
                out[item['chave']] = (y, nivel[0], A._botao_vivo(img, 830, 960, y - 38, y + 38) >= 0.3)
        return out


def _igual(a, b):
    return a is not None and b is not None and \
        np.abs(a[200:1620].astype(int) - b[200:1620].astype(int)).mean() < 1.0


def _ao_limite(x, de, ate):
    """Rola na direção de->ate até a tela parar de mudar (começo ou fim da lista)."""
    ant = None
    for _ in range(8):
        S.executar_adb(" ; ".join([f"input swipe {x} {de} {x} {ate} 250"] * 3))
        img = A._img_estavel()
        if _igual(ant, img):
            return
        ant = img


def _varrer(cfg, secoes, stop):
    """Lê a lista inteira, do topo ao fim. Retorna {chave: (nível, dá para pagar)}."""
    _ao_limite(450, 500, 1400)
    lista, tudo, desistidas, ant = Lista(cfg, secoes), {}, set(), None
    for _ in range(24):
        if stop.is_set():
            break
        img = A._img_estavel()
        if img is None or _igual(ant, img):
            break
        for _ in range(4):
            for k, (_, nv, vivo) in lista.ler(img).items():
                tudo[k] = (nv, vivo)
            if not lista.faltou - set(tudo) - desistidas or stop.is_set():
                break
            time.sleep(0.6)                       # um floco caindo pode estar cobrindo a linha: relê
            img = A._img_estavel()
        desistidas |= lista.faltou - set(tudo)    # bloqueada de verdade: não insiste nas próximas telas
        ant = img
        S.executar_adb("input swipe 450 1200 450 750 600")
        time.sleep(0.8)
    return tudo


def _achar_linha(cfg, secoes, chave, stop, lista=None):
    """Rola até a linha aparecer inteira. Retorna (lista, (y, nível, vivo)) ou (lista, None)."""
    for tentativa in range(2):
        if tentativa or lista is None:
            _ao_limite(450, 500, 1400)
            lista = Lista(cfg, secoes)
        ant = None
        for _ in range(24):
            if stop.is_set():
                return lista, None
            img = A._img_estavel()
            if img is None:
                return lista, None
            lin = lista.ler(img).get(chave)
            if lin:
                return lista, lin
            if _igual(ant, img):
                break
            ant = img
            S.executar_adb("input swipe 450 1200 450 750 600")
            time.sleep(0.8)
    return lista, None


def escolher(opcoes, folga=0.5):
    """opcoes: [(valor/custo, dá para pagar, item)]. Compra a melhor acessível, mas espera juntar se ela
    render menos que `folga` da melhor de todas."""
    opcoes = sorted((o for o in opcoes if o[0] > 0), key=lambda o: -o[0])
    if not opcoes:
        return None, None
    melhor = opcoes[0]
    pagavel = next((o for o in opcoes if o[1]), None)
    if pagavel and pagavel[0] >= folga * melhor[0]:
        return pagavel, melhor
    return None, melhor


def _comprar_linha(cfg, secoes, item, estado, q, stop, moeda, detalhe):
    """Compra 1 nível e confirma pela mudança do nível na tela."""
    chave, nv = item['chave'], estado['niveis'][item['chave']]
    texto = f"{chave}: nível {nv} -> {nv + 1} por ~{custo(item, nv):,.0f} {moeda} ({detalhe})"
    if cfg.get('simulacao'):
        A._log("SIMULAÇÃO " + texto, q)
        return True
    lista, lin = _achar_linha(cfg, secoes, chave, stop, estado.get('lista'))
    estado['lista'] = lista
    if lin is None or lin[1] != nv or not lin[2] or stop.is_set():
        A._log(f"{chave}: não consegui conferir a linha antes de comprar ({lin}); pulando.", q)
        estado['bloqueados'].add(chave)
        return False
    A._tap(895, lin[0])
    time.sleep(0.8)
    img = A._img_estavel()
    if A._botao_laranja(img, 830, 960, lin[0] - 38, lin[0] + 38) > 0.3:
        A._tap(895, lin[0])                       # segundo toque das compras com barra de gema
        time.sleep(0.8)
    for _ in range(3):
        estado['visiveis'] = lista.ler(A._img_estavel())
        novo = estado['visiveis'].get(chave)
        if novo and novo[1] == nv + 1:
            A._log("COMPRA " + texto, q)
            return True
        time.sleep(0.5)
    A._log(f"{chave}: compra não confirmada (lido: {novo}); bloqueado nesta execução.", q)
    estado['bloqueados'].add(chave)
    return False


def _pode(cfg, estado, stop):
    return not stop.is_set() and estado['compras'] < cfg['max_compras']


def passada_refinery(cfg, estado, q, stop):
    A._ir_para_aba('refinery')
    estado['lista'] = None
    lidos = _varrer(cfg, SECOES_REFINERY, stop)
    estado['niveis'].update({k: v[0] for k, v in lidos.items()})
    vivos = {k for k, v in lidos.items() if v[1]}
    A._log(f"Refinery: {len(lidos)} de {sum(map(len, SECOES_REFINERY.values()))} linhas lidas.", q)
    for secao, itens in SECOES_REFINERY.items():
        if secao == 'gem' and not cfg['usar_gema']:
            continue
        while _pode(cfg, estado, stop):
            ops = []
            for it in itens:
                n = estado['niveis'].get(it['chave'])
                if not it['compra'] or it['chave'] not in lidos or n >= it['nmax'] or it['chave'] in estado['bloqueados']:
                    continue
                g = valor(it, estado['P'], estado['E'], estado['niveis'], cfg['corr_peso_moeda'])
                ops.append((g / custo(it, n), it['chave'] in vivos, it))
            op, _ = escolher(ops)
            if op is None:
                break
            it = op[2]
            g = op[0] * custo(it, estado['niveis'][it['chave']])
            if not _comprar_linha(cfg, SECOES_REFINERY, it, estado, q, stop, f'barras ({secao})', f'+{g:.2f} ondas'):
                continue
            _registrar(it, estado)
            if cfg.get('simulacao'):
                break
            # As barras da seção diminuíram: relê o que ainda dá para pagar.
            for k, (_, _, vivo) in estado['visiveis'].items():
                (vivos.add if vivo else vivos.discard)(k)


def _registrar(item, estado):
    aplicar(item, estado['P'], estado['E'], estado['niveis'])
    estado['compras'] += 1


def opcoes_flocos(cfg, niveis, vivos, P, E, bloqueados=()):
    """Renda primeiro: enquanto uma melhoria de flocos se paga em menos de `corr_payback` do tempo que falta,
    ela vale mais que atributos. Depois disso, só atributos."""
    horas = horas_restantes(cfg)
    base = renda_flocos_hora(niveis)
    renda = []
    for it in SECOES_FLOCOS['passivos']:
        k = it['chave']
        if k not in niveis or niveis[k] >= it['nmax'] or k in bloqueados:
            continue
        ganho = renda_flocos_hora({**niveis, k: niveis[k] + 1}) - base
        c = custo(it, niveis[k])
        if ganho > 0 and c / ganho < cfg['corr_payback'] * horas:
            renda.append((ganho / c, k in vivos, it, f'se paga em {c / ganho:.0f} h'))
    if renda:
        return renda
    attr = []
    for it in SECOES_FLOCOS['melhorias']:
        k = it['chave']
        if not it['compra'] or k not in niveis or niveis[k] >= it['nmax'] or k in bloqueados:
            continue
        g = valor(it, P, E, niveis, cfg['corr_peso_moeda'])
        attr.append((g / custo(it, niveis[k]), k in vivos, it, f'+{g:.2f} ondas'))
    return attr


def passada_flocos(cfg, estado, q, stop):
    A._ir_para_aba('snowflakes')
    while _pode(cfg, estado, stop):
        estado['lista'] = None                    # a varredura rola a lista
        lidos = _varrer(cfg, SECOES_FLOCOS, stop)
        if not lidos:
            A._log("Flocos: não consegui ler a lista.", q)
            return
        estado['niveis'].update({k: v[0] for k, v in lidos.items()})
        niveis = {k: v for k, v in estado['niveis'].items() if k in lidos or not k.startswith('fl_')}
        faltam = [i['chave'] for i in SECOES_FLOCOS['passivos'] if i['chave'] not in lidos]
        if faltam:                               # sem todos os níveis a conta da renda sai errada
            A._log(f"Flocos: linhas não lidas {faltam}; sem compras nesta passada.", q)
            return
        vivos = {k for k, v in lidos.items() if v[1]}
        ops = opcoes_flocos(cfg, niveis, vivos, estado['P'], estado['E'], estado['bloqueados'])
        op, melhor = escolher(ops)
        if op is None:
            if melhor:
                it = melhor[2]
                A._log(f"Flocos: juntando para {it['chave']} (~{custo(it, niveis[it['chave']]):,.0f}, {melhor[3]}).", q)
            return
        if _comprar_linha(cfg, SECOES_FLOCOS, op[2], estado, q, stop, 'flocos', op[3]):
            _registrar(op[2], estado)
            if cfg.get('simulacao'):
                return


# ----------------------------------------------------------------------------
# Training
# ----------------------------------------------------------------------------
def icones_visiveis(img, cfg):
    """[(ícone, x, y)] dos nós com fundo lilás (os no máximo são verdes e os bloqueados, pretos)."""
    out = []
    for icone in sorted({n['icone'] for n in NOS}):
        out += [(icone, cx, cy) for cx, cy in S.achar_template(img, tpl(cfg, icone), 0.95, y0=200, y1=1330)]
    return out


def _candidatos(icone, cx):
    return [n for n in NOS if n['compra'] and n['icone'] == icone and abs(n['x'] - cx) < 30]


def _selecionar(cx, cy):
    """Toca no nó (só seleciona) e lê o nível no painel de baixo: (imagem, (nível, máximo) ou None)."""
    A._tap(cx, cy)
    time.sleep(0.4)
    img = ant = None
    for _ in range(5):                            # vale quando duas leituras seguidas concordam
        img = S.screenshot_array()
        nivel = A.ler_nivel(img[1371:1409, 560:712]) if img is not None else None
        if nivel and nivel == ant:
            return img, nivel
        ant = nivel
    return img, None


SOBE_TREINO = "input swipe 60 900 60 1250 600"          # x=60: fora das colunas dos nós


def _vistas_training(cfg, stop):
    """Gera as imagens do Training de baixo para cima: os nós que ainda compram ficam no fim da árvore,
    e o fim da lista é um ponto fixo (a inércia da rolagem varia uns 35 px por passo)."""
    _ao_limite(60, 1200, 500)
    ant = None
    for _ in range(10):                           # até o alto da árvore (Vitality)
        if stop.is_set():
            return
        img = A._img_estavel()
        if img is None or _igual(ant, img):
            return
        yield img
        ant = A._img_estavel()                    # o painel pode ter mudado com as seleções
        S.executar_adb(SOBE_TREINO)
        time.sleep(1.0)


def _ler_nos(cfg, stop):
    """Lê os nós pelo painel: ({chave: nível}, {chave: (rolagens desde o fim, x, y)})."""
    lidos, onde = {}, {}
    comprar = {n['chave'] for n in NOS if n['compra']}
    for i, vista in enumerate(_vistas_training(cfg, stop)):
        for icone, cx, cy in icones_visiveis(vista, cfg):
            cands = _candidatos(icone, cx)
            if stop.is_set() or all(c['chave'] in lidos for c in cands):   # nada novo a ler aqui
                continue
            _, nivel = _selecionar(cx, cy)
            for c in cands:
                if nivel and nivel[1] == c['nmax'] and nivel[0] <= nivel[1]:
                    lidos[c['chave']], onde[c['chave']] = nivel[0], (i, cx, cy)
        if comprar <= set(lidos):
            break
    return lidos, onde


def _reabrir_no(cfg, no, lugar, stop):
    """Volta ao nó pela posição guardada. Retorna (imagem, (nível, máximo)) ou (None, None)."""
    rolagens, x, y = lugar
    _ao_limite(60, 1200, 500)
    for _ in range(rolagens):
        S.executar_adb(SOBE_TREINO)
        time.sleep(0.8)
    img = A._img_estavel()
    if img is None or stop.is_set():
        return None, None
    # As linhas ficam a 240 px: até 110 px de diferença ainda é a mesma. Quem confirma é o painel.
    perto = sorted((abs(cy - y), cx, cy) for ic, cx, cy in icones_visiveis(img, cfg)
                   if ic == no['icone'] and abs(cx - x) < 30 and abs(cy - y) < 110)
    return _selecionar(*perto[0][1:]) if perto else (None, None)


def passada_training(cfg, estado, q, stop):
    A._ir_para_aba('training')
    lidos, onde = _ler_nos(cfg, stop)
    estado['niveis'].update(lidos)
    estado['E'] = reducoes(lidos)
    A._log(f"Training: nós lidos {lidos}", q)
    por_chave = {n['chave']: n for n in NOS}
    sem_saldo = float('inf')                      # menor custo que já apareceu apagado
    while _pode(cfg, estado, stop):
        ops = []
        for k in lidos:
            it, n = por_chave[k], estado['niveis'][k]
            if not it['compra'] or n >= it['nmax'] or k in estado['bloqueados']:
                continue
            g = valor(it, estado['P'], estado['E'], estado['niveis'], cfg['corr_peso_moeda'])
            c = custo(it, n)
            ops.append((g / c, c < sem_saldo * 0.999, it, g, c))
        op, melhor = escolher(ops)
        if op is None:
            if melhor:
                A._log(f"Training: juntando para {melhor[2]['chave']} (~{melhor[4]:,.0f} moedas, "
                       f"+{melhor[3]:.2f} ondas).", q)
            return
        it, g, c = op[2], op[3], op[4]
        k, nv = it['chave'], estado['niveis'][it['chave']]
        img, painel = _reabrir_no(cfg, it, onde[k], stop)
        if painel != (nv, it['nmax']):
            A._log(f"Training {k}: o painel mostra {painel}, esperado {(nv, it['nmax'])}; pulando.", q)
            estado['bloqueados'].add(k)
            continue
        if A._botao_vivo(img, 750, 985, 1450, 1520) < 0.3:
            sem_saldo = min(sem_saldo, c)
            continue
        texto = f"Training {k}: nível {nv} -> {nv + 1} por ~{c:,.0f} moedas (+{g:.2f} ondas)"
        if cfg.get('simulacao'):
            A._log("SIMULAÇÃO " + texto, q)
            estado['compras'] += 1
            return
        A._tap(865, 1485)
        time.sleep(1.0)
        novo = A.ler_nivel(A._img_estavel()[1371:1409, 560:712])
        if novo != (nv + 1, it['nmax']):
            A._log(f"Training {k}: compra não confirmada (painel: {novo}); bloqueado nesta execução.", q)
            estado['bloqueados'].add(k)
            continue
        A._log("COMPRA " + texto, q)
        _registrar(it, estado)


# ----------------------------------------------------------------------------
# Principal
# ----------------------------------------------------------------------------
def ler_jogador(cfg, stop):
    """Abre o painel do jogador na aba Fight, lê os atributos e fecha."""
    S.executar_adb(f"input swipe {ABA_FIGHT[0]} {ABA_FIGHT[1]} {ABA_FIGHT[0]} {ABA_FIGHT[1]} 100")
    time.sleep(1.6)
    for _ in range(3):
        if stop.is_set():
            return None
        A._tap(495, 231)
        time.sleep(0.8)
        leituras = []
        for _ in range(4):
            img = S.screenshot_array()
            P = ler_painel_jogador(img) if img is not None else None
            if P:
                leituras.append(P)
            if len(leituras) >= 2 and leituras[-1] == leituras[-2]:
                break
            time.sleep(0.3)
        if leituras:
            A._tap(495, 231)                      # estava aberto: fecha
            time.sleep(0.5)
            return leituras[-1]
    return None


def comprar(cfg, q, stop):
    """Uma passada completa de compras no Corrupted Mode (chamada por auto_upgrades._executar)."""
    P = ler_jogador(cfg, stop)
    if P is None:
        A._log("Corrupted: não consegui ler o painel do jogador; sem compras nesta passada.", q)
        return
    A._log(f"Corrupted: atributos lidos {P}", q)
    estado = dict(P=P, E=reducoes({}), niveis=dict(NIVEIS_MEDIDOS), bloqueados=set(), compras=0)
    for passada in (passada_flocos, passada_refinery, passada_training):
        if not _pode(cfg, estado, stop):
            break
        if S.cancelar_compra_se_aberta(cfg, q):
            break
        passada(cfg, estado, q, stop)
    A._log(f"Fim (Corrupted). Compras nesta execução: {estado['compras']}", q)
    A._ir_para_aba('fight')
