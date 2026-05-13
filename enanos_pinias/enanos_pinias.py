"""
=========================================================
  ENANOS SALTARINES — Platformer infinito
=========================================================
El enano salta solo. Vos lo movés con las flechas (←/→ o A/D).
Aterrizá sobre las piñas para seguir subiendo. Si caés, perdés.
Las piñas DORADAS te dan un mega-rebote y +50 puntos.

Controles:
  ← / → ó A / D     mover
  ↑                 disparar la pistola comprada
  ↓                 activar el jetpack comprado
  M                 usar un doble salto comprado
  ESPACIO           seleccionar skin / reiniciar
  CLICK IZQ.        activar jetpack o disparar pistola (en sus íconos del HUD)
  T                 abrir tienda (en el menú)
  ESC               salir

Requiere: pygame
    pip install pygame
=========================================================
"""
import os
import sys
import json
import random
import math
import time
import pygame

# -------------------- Config --------------------
ANCHO, ALTO = 800, 600
FPS = 60

GRAVEDAD = 0.55
FUERZA_SALTO = -14
FUERZA_SALTO_DORADA = -22
# Triple distancia que la dorada (apex dorada ≈ 440px → triple ≈ 1320px)
# vy = sqrt(2*g*1320) ≈ 38.1
FUERZA_SALTO_MULTICOLOR = -38
FUERZA_SALTO_RESORTE = -30
# 100 metros = 1000 px (la altura mostrada en HUD usa 1m = 10px)
# vy = sqrt(2*g*1000) ≈ 33.17, redondeado a 34 da apex ≈ 105m
FUERZA_JETPACK = -34
VEL_LATERAL = 6
MAX_VEL_X = 8

# Cuánto puede desplazarse el enano horizontalmente entre dos saltos consecutivos.
# (Tiempo de vuelo * VEL_LATERAL, redondeado hacia abajo para ser conservadores.)
ALCANCE_HORIZONTAL = 230
# Justo después de una piña con espinas, la piña siguiente se ancla en la
# buddy normal de la misma línea. Usamos un alcance más chico para garantizar
# que sea claramente alcanzable (el jugador ya tuvo que esquivar la espinas).
ALCANCE_TRAS_ESPINAS = 150
MARGEN_BORDE = 60

# Enemigos: aparecen a partir de 1000m (en píxeles, eso es y = -10000 con 1m = 10px),
# uno cada 200m (= 2000px).
ALTURA_PRIMER_ENEMIGO = -10000
GAP_ENTRE_ENEMIGOS = 2000
INTERVALO_DISPARO_MS = 3000
VELOCIDAD_BALA = 5.0

# Lucky blocks: cubo amarillo "?" que aparece cada 100m (= 1000px). Solo se
# activa al tocarlo y da random: super salto o +10 monedas.
ALTURA_PRIMER_LUCKY = -1000
GAP_ENTRE_LUCKY = 1000
LUCKY_MONEDAS = 10
FUERZA_LUCKY_SALTO = -28        # entre dorada (-22) y resorte (-30)

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ARCHIVO_SAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")

# Economía / tienda
METROS_POR_MONEDA = 50          # 1 moneda cada 50 m alcanzados
PRECIO_JETPACK = 10             # costo del jetpack en la tienda
PRECIO_CARTEL = 100             # costo del cartel "toca pasto porfavor" (permanente)

# Mensajes disponibles para el cartel de muerte. El usuario elige a qué causa
# de muerte se asigna cada uno desde el apartado "Carteles" del menú.
CARTELES_DISPONIBLES = [
    "toca pasto porfavor",
    "skill issue",
    "GIT GUD enano",
    "no era tan dificil",
    "se te murio otra vez",
]

# Causas de muerte sobre las que se puede asignar un cartel
CAUSAS_MUERTE = ["espinas", "caido", "muerto"]
CAUSAS_LABELS = {
    "espinas": "Pinchazo",
    "caido":   "Caida",
    "muerto":  "Bala",
}
PRECIO_PISTOLA = 100            # costo de la pistola (te da PISTOLA_BALAS_INICIAL balas)
PISTOLA_BALAS_INICIAL = 2       # balas que vienen con cada compra de pistola
VELOCIDAD_BALA_JUGADOR = 14.0   # velocidad de las balas que dispara el jugador
PRECIO_DOBLE_SALTO = 100        # costo de un doble salto
DOBLE_SALTOS_POR_COMPRA = 1     # cuántos doble-saltos te da cada compra (acumulables)
PRECIO_ESCUDO = 50              # costo del escudo (te da 1 carga)
ESCUDO_DURACION_MS = 10000      # cuánto dura el escudo activo en ms
X2_DURACION_MS = 20000          # duración del buff x2 (lucky block, 10%)
X2_PROB = 0.10                  # probabilidad de x2 en lucky block

# Fondos por altitud
ALTURA_NUBES = 500              # m donde empieza el cielo de nubes
ALTURA_ESTRELLAS = 2500         # m donde empieza el cielo estrellado
FADE_METROS_FONDO = 150         # ancho del crossfade en cada transición

# Cooldown para el nivel "plataformas" (segundos)
COOLDOWN_PLATAFORMAS_S = 5 * 60

# Boss fight
COOLDOWN_BOSS_S = 10 * 60          # 10 minutos
BOSS_HP = 3                        # se mata de 3 disparos
BOSS_RECARGA_MS = 5000             # cada 5s te dan más balas
BOSS_BALAS_POR_RECARGA = 2         # +2 balas por recarga
BOSS_BALAS_INICIALES = 2           # arrancás con 2 balas
BOSS_BALAS_MAX = 12                # tope para que no se acumule infinito
BOSS_DISPARO_MS = 2200             # cada cuánto dispara el boss
BOSS_INVULN_MS = 350               # iframes del boss tras un golpe
BOSS_RECOMPENSA_MONEDAS = 100      # monedas si ya tenés la skin


# -------------------- Helpers --------------------
def cargar_imagen(nombre, alpha=True):
    ruta = os.path.join(ASSETS, nombre)
    img = pygame.image.load(ruta)
    return img.convert_alpha() if alpha else img.convert()


def _save_default():
    return {
        "highscore": 0,
        "coins": 0,
        "nivel_plataformas_last_played": 0.0,
        "boss_last_played": 0.0,
        "boss_skin_unlocked": False,
        # Para cada causa de muerte, qué cartel se muestra (idx en CARTELES_DISPONIBLES o None).
        # Por default solo "espinas" tiene asignado el cartel base (idx 0).
        "cartel_por_causa": {"espinas": 0, "caido": None, "muerto": None},
        "items": {
            "jetpack": False,
            "cartel_muerte": False,
            "carteles_extra": [],  # idx adicionales (1..N) desbloqueados (idx=0 viene con cartel_muerte)
            "pistola_balas": 0,    # int: balas restantes (no booleano)
            "doble_saltos": 0,     # int: doble-saltos restantes (no booleano)
            "escudos": 0,          # int: cargas de escudo restantes (cada una dura 10s)
        },
    }


def cargar_save():
    """Devuelve el save persistido (highscore, monedas, items). Tolera el
    formato viejo que solo tenía 'highscore'."""
    save = _save_default()
    try:
        with open(ARCHIVO_SAVE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            save["highscore"] = int(data.get("highscore", 0))
            save["coins"] = int(data.get("coins", 0))
            save["nivel_plataformas_last_played"] = float(
                data.get("nivel_plataformas_last_played", 0.0)
            )
            save["boss_last_played"] = float(data.get("boss_last_played", 0.0))
            save["boss_skin_unlocked"] = bool(data.get("boss_skin_unlocked", False))
            # cartel_por_causa: nuevo formato (dict). Si no existe, migrar desde
            # el viejo "cartel_idx" (idx que se aplicaba a "espinas" únicamente).
            cpc = data.get("cartel_por_causa")
            if isinstance(cpc, dict):
                for causa in CAUSAS_MUERTE:
                    val = cpc.get(causa)
                    if isinstance(val, (int, float)):
                        v = int(val)
                        if 0 <= v < len(CARTELES_DISPONIBLES):
                            save["cartel_por_causa"][causa] = v
                        else:
                            save["cartel_por_causa"][causa] = None
                    else:
                        save["cartel_por_causa"][causa] = None
            elif "cartel_idx" in data:
                # Save viejo: el idx aplicaba sólo a espinas
                old_idx = int(data.get("cartel_idx", 0))
                old_idx = old_idx % len(CARTELES_DISPONIBLES)
                save["cartel_por_causa"]["espinas"] = old_idx
            items = data.get("items", {})
            if isinstance(items, dict):
                save["items"]["jetpack"] = bool(items.get("jetpack", False))
                save["items"]["cartel_muerte"] = bool(items.get("cartel_muerte", False))
                save["items"]["pistola_balas"] = max(0, int(items.get("pistola_balas", 0)))
                save["items"]["doble_saltos"] = max(0, int(items.get("doble_saltos", 0)))
                save["items"]["escudos"] = max(0, int(items.get("escudos", 0)))
                extras = items.get("carteles_extra", [])
                if isinstance(extras, list):
                    save["items"]["carteles_extra"] = sorted({
                        int(i) for i in extras
                        if isinstance(i, (int, float))
                        and 1 <= int(i) < len(CARTELES_DISPONIBLES)
                    })
    except (FileNotFoundError, json.JSONDecodeError, ValueError, OSError, TypeError):
        pass
    return save


def guardar_save(save):
    """Persiste el save completo (highscore + monedas + items)."""
    try:
        with open(ARCHIVO_SAVE, "w", encoding="utf-8") as f:
            json.dump(save, f)
    except OSError:
        pass  # si no se puede escribir, no rompemos el juego


def fondo_capas(altura_m, fondos):
    """Devuelve (base, overlay_o_None, overlay_alpha) para crossfadear entre fondos.
    base se dibuja siempre opaco; overlay encima con alpha si hay transición."""
    forest = fondos["forest"]
    nubes = fondos["nubes"]
    estrellas = fondos["estrellas"]
    fade = FADE_METROS_FONDO

    if altura_m < ALTURA_NUBES - fade:
        return forest, None, 0
    if altura_m < ALTURA_NUBES + fade:
        t = (altura_m - (ALTURA_NUBES - fade)) / (2 * fade)
        return forest, nubes, int(255 * max(0.0, min(1.0, t)))
    if altura_m < ALTURA_ESTRELLAS - fade:
        return nubes, None, 0
    if altura_m < ALTURA_ESTRELLAS + fade:
        t = (altura_m - (ALTURA_ESTRELLAS - fade)) / (2 * fade)
        return nubes, estrellas, int(255 * max(0.0, min(1.0, t)))
    return estrellas, None, 0


def crear_sprite_cartel(ancho, alto, fuente, texto="toca pasto porfavor",
                        color_texto=(255, 240, 200)):
    """Cartel de madera con un poste y texto. Usado en la tienda y al morir."""
    s = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    panel_h = max(20, alto - alto // 3)
    poste_h = alto - panel_h

    madera = (140, 90, 50)
    madera_borde = (80, 50, 25)
    madera_oscura = (105, 65, 35)

    # Panel principal
    panel_rect = pygame.Rect(0, 0, ancho, panel_h)
    pygame.draw.rect(s, madera, panel_rect, border_radius=8)
    pygame.draw.rect(s, madera_borde, panel_rect, width=4, border_radius=8)
    # Vetas (líneas horizontales)
    espaciado = max(8, panel_h // 6)
    for y in range(espaciado, panel_h - 4, espaciado):
        pygame.draw.line(s, madera_oscura, (10, y), (ancho - 10, y), 1)

    # Poste central
    poste_w = max(10, ancho // 18)
    poste_rect = pygame.Rect(
        (ancho - poste_w) // 2, panel_h - 4,
        poste_w, poste_h
    )
    pygame.draw.rect(s, madera_oscura, poste_rect)
    pygame.draw.rect(s, madera_borde, poste_rect, width=2)

    # Texto centrado en el panel
    txt = fuente.render(texto, True, color_texto)
    s.blit(txt, txt.get_rect(center=(ancho // 2, panel_h // 2)))
    return s


def crear_sprite_doble_salto(ancho=80, alto=100):
    """Ícono del doble salto: dos flechitas verdes apiladas hacia arriba."""
    s = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    cx = ancho // 2
    verde = (90, 210, 110)
    verde_oscuro = (30, 110, 45)
    verde_claro = (170, 235, 150)

    def flecha_arriba(y_punta):
        w_tri = ancho // 3
        h_tri = 20
        h_tronco = 14
        # Triángulo (la "punta")
        puntos = [
            (cx, y_punta),
            (cx - w_tri, y_punta + h_tri),
            (cx + w_tri, y_punta + h_tri),
        ]
        pygame.draw.polygon(s, verde, puntos)
        pygame.draw.polygon(s, verde_oscuro, puntos, width=2)
        # Tronco
        rec = pygame.Rect(cx - w_tri // 2, y_punta + h_tri - 1,
                          w_tri, h_tronco)
        pygame.draw.rect(s, verde, rec)
        pygame.draw.rect(s, verde_oscuro, rec, width=2)
        # Highlight izquierdo en el triángulo
        pygame.draw.line(s, verde_claro,
                         (cx, y_punta + 3),
                         (cx - w_tri + 6, y_punta + h_tri - 2), 2)

    flecha_arriba(4)
    flecha_arriba(alto // 2)
    return s


def crear_sprite_escudo(ancho=80, alto=100):
    """Ícono del escudo: forma de heater con cruz blanca y borde dorado."""
    s = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    azul = (60, 130, 220)
    azul_oscuro = (25, 60, 130)
    azul_claro = (140, 200, 255)
    dorado = (255, 210, 90)
    blanco = (245, 245, 250)

    pad = 6
    top = pad
    side_top = pad
    bottom = alto - pad
    cx = ancho // 2

    # Forma de heater: rectángulo arriba + curva (triángulo) abajo
    puntos = [
        (pad, side_top),
        (ancho - pad, side_top),
        (ancho - pad, top + (alto - 2 * pad) // 2),
        (cx, bottom),
        (pad, top + (alto - 2 * pad) // 2),
    ]
    pygame.draw.polygon(s, azul, puntos)
    pygame.draw.polygon(s, azul_oscuro, puntos, width=3)
    # Highlight superior izquierdo
    highlight = [
        (pad + 4, side_top + 4),
        (ancho // 2 - 4, side_top + 4),
        (pad + 4, top + (alto - 2 * pad) // 2 - 4),
    ]
    pygame.draw.polygon(s, azul_claro, highlight)

    # Cruz blanca centrada
    grosor = max(6, ancho // 8)
    largo_v = (alto - 2 * pad) - 18
    largo_h = (ancho - 2 * pad) - 18
    cruz_v = pygame.Rect(cx - grosor // 2, top + 12, grosor, largo_v - 4)
    cruz_h = pygame.Rect(cx - largo_h // 2, top + (alto - 2 * pad) // 2 - grosor // 2,
                         largo_h, grosor)
    pygame.draw.rect(s, blanco, cruz_v)
    pygame.draw.rect(s, blanco, cruz_h)
    pygame.draw.rect(s, dorado, cruz_v, width=2)
    pygame.draw.rect(s, dorado, cruz_h, width=2)
    return s


def grisar_sprite(surface):
    """Devuelve una copia de la surface en escala de grises, preservando alpha.
    Una vuelta lenta por píxel pero corre una sola vez al lanzar el nivel."""
    s = surface.convert_alpha()
    w, h = s.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = s.get_at((x, y))
            if a == 0:
                continue
            gr = int(r * 0.3 + g * 0.59 + b * 0.11)
            s.set_at((x, y), (gr, gr, gr, a))
    return s


def crear_sprite_enano_boss(scale=6):
    """Skin secreta 'Enano Boss' generada en runtime (no necesita PNG).
    Mismo layout 16x20 que las demás skins, con corona dorada y túnica violeta."""
    W, H = 16, 20
    s = scale
    surf = pygame.Surface((W * s, H * s), pygame.SRCALPHA)

    GOLD       = (240, 200, 60)
    GOLD_DARK  = (180, 130, 30)
    GEM        = (220, 60, 80)
    GEM_BRIGHT = (255, 130, 150)
    SKIN       = (200, 150, 110)
    SKIN_DARK  = (160, 110, 75)
    TUNIC      = (90, 40, 130)
    TUNIC_DARK = (60, 25, 95)
    BEARD      = (250, 245, 235)
    BEARD_SHA  = (200, 200, 195)
    BLACK      = (30, 25, 25)
    BELT       = (60, 40, 25)

    def rect(x1, y1, x2, y2, color):
        pygame.draw.rect(surf, color,
                         (x1 * s, y1 * s, (x2 - x1 + 1) * s, (y2 - y1 + 1) * s))

    def px(x, y, color):
        pygame.draw.rect(surf, color, (x * s, y * s, s, s))

    # Corona: 3 puntas en row 0, base en rows 1-2
    px(4, 0, GOLD); px(7, 0, GOLD); px(8, 0, GOLD); px(11, 0, GOLD)
    rect(4, 1, 11, 1, GOLD)
    rect(4, 2, 11, 2, GOLD_DARK)
    # Gema central
    px(7, 1, GEM); px(8, 1, GEM_BRIGHT)

    # Banda dorada bajo la corona + banda blanca clásica
    rect(4, 3, 11, 3, GOLD_DARK)
    rect(4, 4, 11, 4, BEARD)

    # Cara
    rect(4, 5, 11, 7, SKIN)
    px(4, 5, SKIN_DARK); px(11, 5, SKIN_DARK)
    # Ojos
    px(6, 6, BLACK); px(9, 6, BLACK)
    # Nariz
    px(7, 7, SKIN_DARK); px(8, 7, SKIN_DARK)

    # Bigote / barba
    rect(5, 8, 10, 8, BEARD_SHA)
    rect(4, 9, 11, 12, BEARD)
    # Punta de barba que sobresale
    px(7, 13, BEARD); px(8, 13, BEARD)

    # Túnica
    rect(4, 13, 11, 18, TUNIC)
    rect(4, 13, 4, 18, TUNIC_DARK)
    rect(11, 13, 11, 18, TUNIC_DARK)

    # Brazos colgando
    rect(2, 13, 3, 17, SKIN)
    rect(12, 13, 13, 17, SKIN)
    rect(2, 17, 3, 17, SKIN_DARK)
    rect(12, 17, 13, 17, SKIN_DARK)

    # Cinturón con hebilla dorada
    rect(4, 16, 11, 16, BELT)
    px(7, 16, GOLD); px(8, 16, GOLD)

    # Botas con detalle dorado
    rect(4, 19, 6, 19, BLACK)
    rect(9, 19, 11, 19, BLACK)
    px(4, 19, GOLD); px(11, 19, GOLD)

    return surf


def crear_sprite_moneda(radio=12):
    """Sprite circular dorado, dibujado en runtime para no depender de un asset."""
    s = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (90, 60, 0), (radio, radio), radio)
    pygame.draw.circle(s, (255, 200, 30), (radio, radio), radio - 2)
    pygame.draw.circle(s, (255, 235, 120), (radio, radio), radio - 5)
    # brillo
    pygame.draw.circle(s, (255, 250, 200),
                       (radio - radio // 3, radio - radio // 3),
                       max(1, radio // 4))
    return s


# -------------------- Clases --------------------
class Enano:
    def __init__(self, sprite, x, y):
        self.sprite_orig = sprite
        self.sprite_orig_flip = pygame.transform.flip(sprite, True, False)
        # Variante con brazos arriba (animación de salto)
        self.sprite_brazos_up = self._crear_brazos_arriba(sprite)
        self.sprite_brazos_up_flip = pygame.transform.flip(self.sprite_brazos_up, True, False)
        self.sprite = sprite
        self.rect = sprite.get_rect(center=(x, y))
        self.vx = 0.0
        self.vy = 0.0
        self.mirando_der = True
        self.en_juego = True

    @staticmethod
    def _crear_brazos_arriba(sprite_orig):
        """Genera una copia del sprite con los brazos levantados.
        Asume el layout pixel-art de generar_assets.generar_enano (16x20 base)."""
        w, h = sprite_orig.get_size()
        # Detectar la escala asumiendo base 16x20
        s = w // 16
        if s <= 0 or w != 16 * s or h != 20 * s:
            return sprite_orig.copy()
        spr = sprite_orig.copy()
        # Muestrear colores del propio sprite. Importante: la barba tapa la
        # túnica en la zona central (cols 4-11, filas 11-15), así que para el
        # color de la remera sampleamos el brazo original (cols 2-3, fila 14),
        # que siempre está pintado con el color real de la túnica.
        tunica_color = spr.get_at((2 * s + s // 2, 14 * s + s // 2))
        piel_color = spr.get_at((2 * s + s // 2, 16 * s + s // 2))
        # Borrar brazos colgando (cols 2-3 y 12-13, filas 13-17)
        transparente = (0, 0, 0, 0)
        spr.fill(transparente, pygame.Rect(2 * s, 13 * s, 2 * s, 5 * s))
        spr.fill(transparente, pygame.Rect(12 * s, 13 * s, 2 * s, 5 * s))
        # Dibujar brazos hacia arriba: shaft (túnica) + manos (piel) en la punta
        for arm_x in (2 * s, 12 * s):
            # Brazo: del hombro (y=13) subiendo hasta y=8
            pygame.draw.rect(spr, tunica_color,
                             (arm_x, 8 * s, 2 * s, 5 * s))
            # Mano arriba (y=7)
            pygame.draw.rect(spr, piel_color,
                             (arm_x, 7 * s, 2 * s, s))
        return spr

    def _sprite_actual(self):
        """Elige el sprite a renderizar según dirección y si va subiendo."""
        subiendo = self.vy < -1.0
        if subiendo:
            return self.sprite_brazos_up if self.mirando_der else self.sprite_brazos_up_flip
        return self.sprite_orig if self.mirando_der else self.sprite_orig_flip

    def update(self, teclas, vel_mult=1.0):
        # Movimiento lateral
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            self.vx = -VEL_LATERAL * vel_mult
            self.mirando_der = False
        elif teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            self.vx = VEL_LATERAL * vel_mult
            self.mirando_der = True
        else:
            self.vx *= 0.85  # rozamiento aéreo

        # Gravedad
        self.vy += GRAVEDAD
        self.vy = min(self.vy, 18)  # velocidad terminal

        # Aplicar
        self.rect.x += int(self.vx)
        self.rect.y += int(self.vy)

        # Wrap horizontal (Doodle Jump style)
        if self.rect.right < 0:
            self.rect.left = ANCHO
        elif self.rect.left > ANCHO:
            self.rect.right = 0

        # Mantener self.sprite sincronizado para código que pueda leerlo
        self.sprite = self._sprite_actual()

    def saltar(self, fuerza=FUERZA_SALTO):
        self.vy = fuerza

    def draw(self, screen, cam_y):
        screen.blit(self._sprite_actual(), (self.rect.x, self.rect.y - cam_y))

    def pies_y(self):
        return self.rect.bottom


class Pinia:
    """
    Tipos:
      - "normal":     rebote estándar.
      - "dorada":     mega-rebote (-22) y +50 puntos. Después se convierte en normal.
                      No se puede combinar con otros modificadores.
      - "fragil":     rebote normal. Si es móvil aguanta DOS pisotones; si es
                      estática se rompe al primer pisotón. Tras el primer hit
                      queda semi-transparente para avisar.
      - "espinas":    ¡mata al enano si la pisa!
      - "resorte":    super-mega-rebote (-30) y +100 puntos. Reutilizable.
      - "multicolor": ¡ULTRA-rebote (-38, triple que la dorada) y +200 puntos!
                      Ultra rara. Se convierte en normal después de usarla.
    Cualquier tipo (excepto espinas/resorte/multicolor) puede ser móvil.
    """

    def __init__(self, sprites, x, y, tipo="normal", movil=False):
        self.tipo = tipo
        self.sprites = sprites
        self.sprite = sprites[tipo]
        self.rect = self.sprite.get_rect(midtop=(x, y))
        # Solo normal y fragil pueden ser móviles
        self.movil = movil and tipo in ("normal", "fragil")
        self.vx = random.choice([-2, 2]) if self.movil else 0
        self.activa = True
        # Frágiles MÓVILES aguantan 2 pisotones; las frágiles estáticas y todas
        # las demás se gastan al primer hit (cuando aplica).
        self.max_vidas = 2 if (tipo == "fragil" and self.movil) else 1
        self.vidas = self.max_vidas
        self._sprite_dañado = None  # cache lazy del sprite semi-transparente

    def update(self):
        if self.movil:
            self.rect.x += self.vx
            # Flippeamos vx solo si la piña realmente se está yendo del borde.
            # Antes (left<=0 OR right>=ANCHO) hacía oscilar 2 px a las piñas
            # que spawneaban tocando el borde de pantalla.
            if (self.rect.left <= 0 and self.vx < 0) or \
               (self.rect.right >= ANCHO and self.vx > 0):
                self.vx *= -1

    def draw(self, screen, cam_y):
        if not self.activa:
            return
        # Frágil dañada (perdió alguna vida): semi-transparente como aviso visual.
        if self.tipo == "fragil" and self.vidas < self.max_vidas:
            if self._sprite_dañado is None:
                self._sprite_dañado = self.sprite.copy()
                self._sprite_dañado.set_alpha(140)
            screen.blit(self._sprite_dañado, (self.rect.x, self.rect.y - cam_y))
        else:
            screen.blit(self.sprite, (self.rect.x, self.rect.y - cam_y))


def x_alcanzable(x_prev, ancho=ANCHO, alcance=ALCANCE_HORIZONTAL, margen=MARGEN_BORDE):
    """
    Devuelve un x aleatorio alcanzable desde x_prev considerando el wrap horizontal.
    Garantiza que la distancia mínima (con o sin wrap) esté dentro del rango de salto
    Y que el resultado quede dentro de los márgenes de pantalla.
    """
    # El clampear directamente al margen rompía la garantía de alcance cuando el wrap
    # caía en una zona de margen. Reintentamos hasta encontrar uno válido.
    for _ in range(8):
        delta = random.randint(-alcance, alcance)
        x = (x_prev + delta) % ancho
        if margen <= x <= ancho - margen:
            return x
    # Fallback: misma columna (alcance 0 garantizado)
    return max(margen, min(ancho - margen, x_prev))


def evitar_patron_movil(tipo, movil, anterior, antes_de_anterior):
    """
    Evita la secuencia: [piña normal móvil] → [frágil estática] → [piña móvil].
    Esa cadena es muy injusta porque la móvil del medio te empuja hacia una frágil
    fija y de ahí necesitás otra móvil bien colocada. Si se está formando, la
    nueva piña se fuerza a estática.

    Cada parámetro 'anterior' / 'antes_de_anterior' es (tipo, movil) o None.
    """
    if not movil:
        return movil
    if (antes_de_anterior == ("normal", True)
            and anterior == ("fragil", False)):
        return False
    return movil


def elegir_tipo_pinia(habilitar_peligros=True, tipo_anterior=None,
                      ultimo_fue_espinas=False):
    """
    Decide qué tipo spawnea. Si habilitar_peligros=False (primeras pantallas del juego),
    no spawnean espinas ni resortes ni multicolores para no abrumar al inicio.
    Nunca devuelve "fragil" si la piña anterior también fue "fragil", ni "espinas"
    si el último nivel también fue una espinas (sería injusto: pisotón forzado a
    pisotón forzado).
    """
    r = random.random()
    if habilitar_peligros and r < 0.015:
        return "multicolor"
    if habilitar_peligros and r < 0.035:
        return "resorte"
    if r < 0.085:
        return "dorada"
    if habilitar_peligros and r < 0.145:
        # No permitir dos espinas consecutivas
        if ultimo_fue_espinas:
            return "normal"
        return "espinas"
    if r < 0.285:
        # No permitir dos frágiles consecutivas
        if tipo_anterior == "fragil":
            return "normal"
        return "fragil"
    return "normal"


class Jetpack:
    """
    Power-up que se acopla a una piña normal NO-móvil.
    Al tocar al enano: lo lanza con FUERZA_JETPACK (sube ~50m) y se desactiva.
    """

    def __init__(self, sprite, pinia):
        self.sprite = sprite
        self.pinia = pinia
        self.rect = sprite.get_rect()
        self.activo = True
        self._actualizar_pos()

    def _actualizar_pos(self):
        # Anclado arriba de la piña, levemente clavado
        self.rect.midbottom = (self.pinia.rect.centerx, self.pinia.rect.top + 4)

    def update(self):
        if self.activo:
            self._actualizar_pos()

    def draw(self, screen, cam_y):
        if self.activo:
            screen.blit(self.sprite, (self.rect.x, self.rect.y - cam_y))


class LuckyBlock:
    """Cubo amarillo "?" estilo Mario. No anclado a piña: flota fijo en (x, y).
    Al tocarlo da una recompensa al azar (super salto o +10 monedas) y se gasta."""

    def __init__(self, sprite, x, y):
        self.sprite = sprite
        self.rect = sprite.get_rect(center=(x, y))
        self.activo = True
        self.bob_t = random.uniform(0, math.tau)

    def update(self):
        self.bob_t += 0.08

    def draw(self, screen, cam_y):
        if not self.activo:
            return
        bob = int(math.sin(self.bob_t) * 4)
        screen.blit(self.sprite, (self.rect.x, self.rect.y - cam_y + bob))


class EnanitoFondo:
    """Pequeño enanito decorativo cruzando la pantalla en el fondo.
    Se usa como pista visual de que algo viene cuando te acercás a 1000m.
    """

    def __init__(self, sprite_orig, x_inicial, y, direccion, escala=0.5, alpha=160):
        w = max(1, int(sprite_orig.get_width() * escala))
        h = max(1, int(sprite_orig.get_height() * escala))
        sp = pygame.transform.scale(sprite_orig, (w, h))
        if direccion < 0:
            sp = pygame.transform.flip(sp, True, False)
        sp = sp.copy()
        sp.set_alpha(alpha)
        self.sprite = sp
        self.x = float(x_inicial)
        self.y = float(y)
        self.vx = direccion * random.uniform(0.7, 1.4)
        self.t = random.uniform(0, math.tau)  # fase de bobbing
        self.activo = True

    def update(self):
        self.x += self.vx
        self.t += 0.15
        w = self.sprite.get_width()
        if self.vx > 0 and self.x > ANCHO + 50:
            self.activo = False
        elif self.vx < 0 and self.x < -w - 50:
            self.activo = False

    def draw(self, screen):
        # Fixed en screen-space (no usa cam_y; vive en el fondo)
        bob = int(math.sin(self.t) * 2)
        screen.blit(self.sprite, (int(self.x), int(self.y + bob)))


class Bala:
    """Proyectil disparado por un enemigo. Se mueve en línea recta hacia donde apuntó."""

    def __init__(self, x, y, vx, vy):
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.rect = pygame.Rect(int(x) - 5, int(y) - 5, 10, 10)
        self.activa = True

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (int(self.x), int(self.y))

    def draw(self, screen, cam_y):
        cx, cy = int(self.x), int(self.y - cam_y)
        pygame.draw.circle(screen, (255, 60, 60), (cx, cy), 6)
        pygame.draw.circle(screen, (255, 220, 220), (cx, cy), 3)


class BalaJugador:
    """Bala que dispara la pistola del jugador. Va en línea recta hacia el target
    (típicamente el enemigo más cercano) y mata enemigos al impactar."""

    def __init__(self, x, y, vx=0.0, vy=-VELOCIDAD_BALA_JUGADOR):
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.rect = pygame.Rect(int(x) - 5, int(y) - 5, 10, 10)
        self.activa = True

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (int(self.x), int(self.y))

    def draw(self, screen, cam_y):
        cx = int(self.x)
        cy = int(self.y - cam_y)
        # Estela en la dirección del movimiento
        tail_x = cx - int(self.vx * 0.9)
        tail_y = cy - int(self.vy * 0.9)
        pygame.draw.line(screen, (255, 200, 50),
                         (tail_x, tail_y), (cx, cy), 4)
        pygame.draw.circle(screen, (255, 255, 220), (cx, cy), 4)


class Enemigo:
    """Enano enemigo, fijo en una posición, dispara una bala cada N segundos al jugador."""

    def __init__(self, sprite, x, y):
        self.sprite = sprite
        self.rect = sprite.get_rect(midbottom=(x, y))
        # Inicializar el cooldown como "recién apareció": el primer disparo viene
        # tras INTERVALO_DISPARO_MS de hacerse visible.
        self.ultimo_disparo = pygame.time.get_ticks()
        self.fue_visible = False
        self.activo = True  # se pone en False si lo matás con la pistola

    def update(self, ms_actual, enano, balas, cam_y):
        if not self.activo:
            return
        visible = cam_y - 100 < self.rect.y < cam_y + ALTO + 100
        if not visible:
            # Si nunca fue visible o ya salió de pantalla, resetear el cooldown.
            # Eso evita que cuando aparezca, dispare instantáneamente.
            self.ultimo_disparo = ms_actual
            return
        if ms_actual - self.ultimo_disparo >= INTERVALO_DISPARO_MS:
            self.ultimo_disparo = ms_actual
            # Apuntar al centro del enano
            dx = enano.rect.centerx - self.rect.centerx
            dy = enano.rect.centery - self.rect.centery
            dist = max(1.0, math.hypot(dx, dy))
            vx = dx / dist * VELOCIDAD_BALA
            vy = dy / dist * VELOCIDAD_BALA
            balas.append(Bala(self.rect.centerx, self.rect.centery, vx, vy))

    def draw(self, screen, cam_y):
        screen.blit(self.sprite, (self.rect.x, self.rect.y - cam_y))


class BossEnano:
    """Boss flotante para el boss fight: se mueve en arco horizontal, dispara al
    jugador cada cierto tiempo y aguanta BOSS_HP golpes."""

    def __init__(self, sprite_base, x, y):
        # Boss más grande que un enemigo normal
        w, h = sprite_base.get_size()
        self.sprite = pygame.transform.scale(sprite_base, (int(w * 1.5), int(h * 1.5)))
        self.rect = self.sprite.get_rect(center=(x, y))
        self.x_base = float(x)
        self.y_base = float(y)
        self.t = 0.0
        self.hp = BOSS_HP
        self.ultimo_disparo = pygame.time.get_ticks()
        self.invuln_hasta = 0
        self.muerto = False

    def update(self, ms_actual, enano, balas):
        if self.muerto:
            return
        self.t += 0.025
        amplitud_x = 220
        amplitud_y = 30
        self.rect.centerx = int(self.x_base + math.sin(self.t) * amplitud_x)
        self.rect.centery = int(self.y_base + math.sin(self.t * 2.3) * amplitud_y)
        # Apunta al jugador y tira una bala cada BOSS_DISPARO_MS
        if ms_actual - self.ultimo_disparo >= BOSS_DISPARO_MS:
            self.ultimo_disparo = ms_actual
            dx = enano.rect.centerx - self.rect.centerx
            dy = enano.rect.centery - self.rect.centery
            dist = max(1.0, math.hypot(dx, dy))
            vx = dx / dist * VELOCIDAD_BALA
            vy = dy / dist * VELOCIDAD_BALA
            balas.append(Bala(self.rect.centerx, self.rect.centery, vx, vy))

    def hit(self, ms_actual):
        if self.muerto or ms_actual < self.invuln_hasta:
            return False
        self.hp -= 1
        self.invuln_hasta = ms_actual + BOSS_INVULN_MS
        if self.hp <= 0:
            self.muerto = True
        return True

    def draw(self, screen, cam_y):
        if self.muerto:
            return
        ms = pygame.time.get_ticks()
        # Parpadeo blanco durante iframes
        if ms < self.invuln_hasta and (ms // 60) % 2 == 0:
            tinted = self.sprite.copy()
            flash = pygame.Surface(tinted.get_size(), pygame.SRCALPHA)
            flash.fill((255, 255, 255, 160))
            tinted.blit(flash, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            screen.blit(tinted, (self.rect.x, self.rect.y - cam_y))
        else:
            screen.blit(self.sprite, (self.rect.x, self.rect.y - cam_y))


def maybe_spawn_jetpack(pinia, sprite_jetpack, jetpacks, prob=0.02):
    """Acopla un jetpack a la piña con cierta probabilidad si es elegible."""
    if pinia.tipo == "normal" and not pinia.movil and random.random() < prob:
        jetpacks.append(Jetpack(sprite_jetpack, pinia))


def spawnear_pinias(sprites_pinias, x_prev, y, tipo, movil,
                    alcance=ALCANCE_HORIZONTAL):
    """
    Devuelve (lista_de_pinias_nuevas, x_prev_para_la_siguiente).

    Garantía de fairness: si tipo == "espinas", se generan DOS piñas en el mismo nivel:
    la espinas y una "buddy" normal (alcanzable desde x_prev y separada de la espinas),
    para que el jugador siempre tenga una opción segura. El próximo eslabón de la cadena
    se ancla a la buddy.

    El parámetro `alcance` controla el rango horizontal permitido respecto de x_prev
    (útil para apretarlo justo después de una piña con espinas).
    """
    if tipo == "espinas":
        x_esp = x_alcanzable(x_prev, alcance=alcance)
        # Buddy: alcanzable desde la misma piña anterior y suficientemente lejos
        # de la espinas para que sean visualmente distinguibles y elegibles.
        SEP_MIN = 100
        x_buddy = x_alcanzable(x_prev, alcance=alcance)
        for _ in range(8):
            # Distancia con wrap entre buddy y espinas
            dx = abs(x_buddy - x_esp)
            dx_wrap = min(dx, ANCHO - dx)
            if dx_wrap >= SEP_MIN:
                break
            x_buddy = x_alcanzable(x_prev, alcance=alcance)
        nuevas = [
            Pinia(sprites_pinias, x_esp, y, tipo="espinas"),
            Pinia(sprites_pinias, x_buddy, y, tipo="normal"),
        ]
        return nuevas, x_buddy
    # Caso por defecto: una sola piña, ancla en su x.
    x = x_alcanzable(x_prev, alcance=alcance)
    return [Pinia(sprites_pinias, x, y, tipo=tipo, movil=movil)], x


class Particula:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-5, -1)
        self.vida = 30
        self.color = color
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.3
        self.vida -= 1

    def draw(self, screen, cam_y):
        if self.vida > 0:
            alpha = max(0, min(255, int(255 * self.vida / 30)))
            s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
            screen.blit(s, (self.x - self.size, self.y - cam_y - self.size))


# -------------------- Escenas --------------------
def menu_seleccion(screen, clock, sprites_enanos, save, sprite_moneda,
                   fondo, fuente_titulo, fuente):
    """Pantalla de selección de skin. Devuelve ('jugar', skin) o ('tienda', None)."""
    # La skin 'enano_boss' solo aparece si la desbloqueaste matando al boss.
    nombres = [n for n in sprites_enanos.keys()
               if n != "enano_boss" or save.get("boss_skin_unlocked", False)]
    idx = 0
    bob_t = 0
    highscore = save["highscore"]
    # Botones arriba a la derecha
    boton_tienda_rect = pygame.Rect(ANCHO - 200, 20, 180, 50)
    boton_niveles_rect = pygame.Rect(ANCHO // 2 - 90, 10, 180, 40)
    # Botón INFO arriba a la izquierda (con el contador de monedas debajo)
    boton_instrucciones_rect = pygame.Rect(20, 20, 220, 40)
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                if ev.key in (pygame.K_LEFT, pygame.K_a):
                    idx = (idx - 1) % len(nombres)
                if ev.key in (pygame.K_RIGHT, pygame.K_d):
                    idx = (idx + 1) % len(nombres)
                if ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                    return ("jugar", nombres[idx])
                if ev.key == pygame.K_t:
                    return ("tienda", None)
                if ev.key == pygame.K_i:
                    return ("instrucciones", None)
                if ev.key == pygame.K_n:
                    return ("niveles", nombres[idx])
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_tienda_rect.collidepoint(ev.pos):
                    return ("tienda", None)
                if boton_instrucciones_rect.collidepoint(ev.pos):
                    return ("instrucciones", None)
                if boton_niveles_rect.collidepoint(ev.pos):
                    return ("niveles", nombres[idx])

        bob_t += 0.08
        screen.blit(fondo, (0, 0))
        # Capa oscura
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 110))
        screen.blit(overlay, (0, 0))

        # Título
        titulo = fuente_titulo.render("ENANOS SALTARINES", True, (255, 230, 150))
        sombra = fuente_titulo.render("ENANOS SALTARINES", True, (60, 30, 20))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 64))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 60))

        sub = fuente.render("Elegí tu enanito", True, (240, 240, 240))
        screen.blit(sub, (ANCHO // 2 - sub.get_width() // 2, 140))

        # Mostrar 3 enanos: anterior, actual (grande), siguiente
        nombre_actual = nombres[idx]
        sprite_actual = sprites_enanos[nombre_actual]

        cy = 320 + int(math.sin(bob_t) * 8)
        # Actual (centro, más grande)
        big = pygame.transform.scale(
            sprite_actual,
            (sprite_actual.get_width() * 2, sprite_actual.get_height() * 2)
        )
        big_rect = big.get_rect(center=(ANCHO // 2, cy))
        # Halo
        halo = pygame.Surface((big_rect.width + 80, big_rect.height + 80), pygame.SRCALPHA)
        for r in range(40, 0, -4):
            pygame.draw.ellipse(
                halo, (255, 230, 150, 8),
                (40 - r, big_rect.height // 2 + 30 - r // 2, r * 2, r)
            )
        screen.blit(halo, (big_rect.x - 40, big_rect.y - 40))
        screen.blit(big, big_rect)

        # Anterior
        prev_sprite = sprites_enanos[nombres[(idx - 1) % len(nombres)]]
        screen.blit(prev_sprite, prev_sprite.get_rect(center=(ANCHO // 2 - 220, 320)))
        # Siguiente
        next_sprite = sprites_enanos[nombres[(idx + 1) % len(nombres)]]
        screen.blit(next_sprite, next_sprite.get_rect(center=(ANCHO // 2 + 220, 320)))

        # Flechas
        flecha_l = fuente.render("◄", True, (255, 230, 150))
        flecha_r = fuente.render("►", True, (255, 230, 150))
        screen.blit(flecha_l, (ANCHO // 2 - 320, 305))
        screen.blit(flecha_r, (ANCHO // 2 + 300, 305))

        # Nombre
        nombre_legible = nombre_actual.replace("enano_", "Enano ").replace("_", " ").title()
        texto_nombre = fuente.render(nombre_legible, True, (255, 255, 255))
        screen.blit(texto_nombre, (ANCHO // 2 - texto_nombre.get_width() // 2, 430))

        # Mejor puntaje
        if highscore > 0:
            hs_text = fuente.render(f"★ Mejor: {highscore} m", True, (255, 220, 120))
            hs_sombra = fuente.render(f"★ Mejor: {highscore} m", True, (60, 30, 20))
            screen.blit(hs_sombra, (ANCHO // 2 - hs_text.get_width() // 2 + 2, 467))
            screen.blit(hs_text, (ANCHO // 2 - hs_text.get_width() // 2, 465))

        # Instrucciones
        inst1 = fuente.render("← →  cambiar skin", True, (220, 220, 220))
        inst2 = fuente.render("ESPACIO  empezar", True, (220, 220, 220))
        screen.blit(inst1, (ANCHO // 2 - inst1.get_width() // 2, 500))
        screen.blit(inst2, (ANCHO // 2 - inst2.get_width() // 2, 535))

        # Contador de monedas (debajo del botón INFO)
        screen.blit(sprite_moneda, (20, 72))
        coins_txt = fuente.render(f"{save['coins']}", True, (255, 230, 120))
        coins_sombra = fuente.render(f"{save['coins']}", True, (60, 30, 0))
        screen.blit(coins_sombra, (52, 72))
        screen.blit(coins_txt, (50, 70))

        # Botón TIENDA (arriba a la derecha)
        hover = boton_tienda_rect.collidepoint(mouse_pos)
        color_btn = (110, 70, 30) if hover else (80, 50, 20)
        pygame.draw.rect(screen, color_btn, boton_tienda_rect, border_radius=10)
        pygame.draw.rect(screen, (255, 220, 130), boton_tienda_rect, width=2, border_radius=10)
        tienda_txt = fuente.render("TIENDA  (T)", True, (255, 240, 180))
        screen.blit(tienda_txt, tienda_txt.get_rect(center=boton_tienda_rect.center))

        # Botón NIVELES (debajo de TIENDA)
        hover_n = boton_niveles_rect.collidepoint(mouse_pos)
        color_n = (60, 40, 90) if hover_n else (45, 30, 70)
        pygame.draw.rect(screen, color_n, boton_niveles_rect, border_radius=10)
        pygame.draw.rect(screen, (200, 180, 255), boton_niveles_rect, width=2, border_radius=10)
        niveles_txt = fuente.render("NIVELES  (N)", True, (230, 220, 255))
        screen.blit(niveles_txt, niveles_txt.get_rect(center=boton_niveles_rect.center))

        # Botón INSTRUCCIONES (arriba a la izquierda, debajo del contador de monedas)
        hover_i = boton_instrucciones_rect.collidepoint(mouse_pos)
        color_i = (50, 90, 60) if hover_i else (30, 65, 45)
        pygame.draw.rect(screen, color_i, boton_instrucciones_rect, border_radius=10)
        pygame.draw.rect(screen, (180, 235, 200), boton_instrucciones_rect, width=2, border_radius=10)
        inst_txt = fuente.render("INFO  (I)", True, (220, 255, 230))
        screen.blit(inst_txt, inst_txt.get_rect(center=boton_instrucciones_rect.center))

        pygame.display.flip()
        clock.tick(FPS)


def tienda(screen, clock, save, sprite_moneda, sprite_jetpack, sprite_pistola,
           fondo, fuente_titulo, fuente):
    """Pantalla de tienda. Permite gastar monedas en items. Devuelve cuando ESC o BACK."""
    # Helper: escalar un sprite al cuadrado máximo (max_w, max_h) preservando aspecto
    def fit_icono(icono, max_w=125, max_h=125):
        w, h = icono.get_size()
        s = min(max_w / w, max_h / h, 1.0)
        if s < 1.0:
            return pygame.transform.smoothscale(icono,
                                                (int(w * s), int(h * s)))
        return icono

    # Sprites pre-renderizados de cada item (icono que se muestra en la card)
    jetpack_icono = fit_icono(pygame.transform.scale2x(sprite_jetpack),
                              max_w=70, max_h=70)
    fuente_cartel_mini = pygame.font.SysFont("arial", 12, bold=True)
    cartel_icono = crear_sprite_cartel(125, 70, fuente_cartel_mini,
                                       texto="toca pasto porfavor")
    pistola_icono = fit_icono(pygame.transform.scale2x(sprite_pistola))
    doble_salto_icono = fit_icono(crear_sprite_doble_salto(70, 110),
                                  max_w=55, max_h=70)
    escudo_icono = fit_icono(crear_sprite_escudo(80, 100),
                             max_w=55, max_h=70)
    fuente_desc = pygame.font.SysFont("arial", 16, bold=True)

    items = [
        {
            "key": "jetpack",
            "tipo": "bool",
            "nombre": "Jetpack",
            "descr": ["Un solo uso.",
                      "Click o flecha ↓."],
            "precio": PRECIO_JETPACK,
            "icono": jetpack_icono,
        },
        {
            "key": "cartel_muerte",
            "tipo": "bool",
            "nombre": "Cartel base",
            "descr": ["Sistema + cartel #1.",
                      '"toca pasto porfavor"'],
            "precio": PRECIO_CARTEL,
            "icono": cartel_icono,
        },
        {
            "key": "pistola_balas",
            "tipo": "balas",
            "cantidad": PISTOLA_BALAS_INICIAL,
            "nombre": "Pistola",
            "descr": [f"+{PISTOLA_BALAS_INICIAL} balas. Mata enemigos.",
                      "Click ícono o flecha ↑."],
            "precio": PRECIO_PISTOLA,
            "icono": pistola_icono,
        },
        {
            "key": "doble_saltos",
            "tipo": "balas",
            "cantidad": DOBLE_SALTOS_POR_COMPRA,
            "nombre": "Doble salto",
            "descr": [f"+{DOBLE_SALTOS_POR_COMPRA} salto extra.",
                      "Activá con ESPACIO."],
            "precio": PRECIO_DOBLE_SALTO,
            "icono": doble_salto_icono,
        },
        {
            "key": "escudos",
            "tipo": "balas",
            "cantidad": 1,
            "nombre": "Escudo",
            "descr": ["10s anti-balas y espinas.",
                      "Activá con tecla E."],
            "precio": PRECIO_ESCUDO,
            "icono": escudo_icono,
        },
    ]

    # Carteles extra (idx 1..N) como items individuales en la tienda
    fuente_cartel_card = pygame.font.SysFont("arial", 11, bold=True)
    for i in range(1, len(CARTELES_DISPONIBLES)):
        mensaje = CARTELES_DISPONIBLES[i]
        items.append({
            "key": "carteles_extra",
            "tipo": "cartel_idx",
            "idx_cartel": i,
            "nombre": f"Cartel #{i + 1}",
            "descr": [f'"{mensaje}"',
                      "Asignalo en Carteles."],
            "precio": PRECIO_CARTEL,
            "icono": crear_sprite_cartel(125, 60, fuente_cartel_card,
                                         texto=mensaje),
        })

    # Layout: hasta 5 cards por fila, 2 filas
    card_w, card_h = 145, 215
    items_per_row = 5
    gap = 8
    n_rows = (len(items) + items_per_row - 1) // items_per_row
    row_y = [110 + r * (card_h + 12) for r in range(n_rows)]
    total_w = card_w * items_per_row + gap * (items_per_row - 1)
    margen = (ANCHO - total_w) // 2
    btn_w = card_w - 18
    for i, item in enumerate(items):
        row = i // items_per_row
        col = i % items_per_row
        cx = margen + col * (card_w + gap)
        cy = row_y[row]
        item["card_rect"] = pygame.Rect(cx, cy, card_w, card_h)
        item["btn_rect"] = pygame.Rect(
            cx + (card_w - btn_w) // 2, cy + card_h - 50, btn_w, 40,
        )

    # Pre-render textos auto-escalados: cada línea de descripción y el nombre
    # se renderizan con el tamaño más grande que entra en el ancho de la card.
    def fit_text(texto, max_w, color, max_size=15, min_size=9):
        for size in range(max_size, min_size - 1, -1):
            f = pygame.font.SysFont("arial", size, bold=True)
            if f.size(texto)[0] <= max_w:
                return f.render(texto, True, color)
        return pygame.font.SysFont("arial", min_size, bold=True).render(texto, True, color)

    desc_max_w = card_w - 12
    for item in items:
        item["descr_surfs"] = [
            fit_text(linea, desc_max_w, (220, 220, 220))
            for linea in item["descr"]
        ]
        item["nombre_surf"] = fit_text(
            item["nombre"], desc_max_w, (255, 240, 200), max_size=16, min_size=11,
        )

    boton_volver_rect = pygame.Rect(20, ALTO - 60, 140, 45)
    boton_carteles_rect = pygame.Rect(20, 20, 160, 45)
    msg_flash = ""
    msg_flash_t = 0

    while True:
        mouse_pos = pygame.mouse.get_pos()
        carteles_unlocked = bool(save["items"]["cartel_muerte"])
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return
                if ev.key == pygame.K_c and carteles_unlocked:
                    cambiar_carteles(screen, clock, save, sprite_moneda,
                                     fondo, fuente_titulo, fuente)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver_rect.collidepoint(ev.pos):
                    return
                if carteles_unlocked and boton_carteles_rect.collidepoint(ev.pos):
                    cambiar_carteles(screen, clock, save, sprite_moneda,
                                     fondo, fuente_titulo, fuente)
                    break
                for item in items:
                    if not item["btn_rect"].collidepoint(ev.pos):
                        continue
                    # Owned check según tipo
                    if item["tipo"] == "bool":
                        ya_lo_tiene = bool(save["items"][item["key"]])
                    elif item["tipo"] == "cartel_idx":
                        ya_lo_tiene = item["idx_cartel"] in save["items"]["carteles_extra"]
                    else:  # "balas" siempre se puede comprar
                        ya_lo_tiene = False

                    if ya_lo_tiene:
                        msg_flash = "Ya lo tenés"
                        msg_flash_t = 90
                    elif save["coins"] < item["precio"]:
                        msg_flash = "Te faltan monedas"
                        msg_flash_t = 90
                    else:
                        save["coins"] -= item["precio"]
                        if item["tipo"] == "balas":
                            save["items"][item["key"]] += item["cantidad"]
                        elif item["tipo"] == "cartel_idx":
                            save["items"]["carteles_extra"] = sorted(
                                set(save["items"]["carteles_extra"])
                                | {item["idx_cartel"]}
                            )
                            # Auto-instalar el sistema si no estaba
                            save["items"]["cartel_muerte"] = True
                        else:  # "bool"
                            save["items"][item["key"]] = True
                        guardar_save(save)
                        msg_flash = "¡Comprado!"
                        msg_flash_t = 120
                    break

        # ---------- Render ----------
        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))

        # Título
        titulo = fuente_titulo.render("TIENDA", True, (255, 230, 150))
        sombra = fuente_titulo.render("TIENDA", True, (60, 30, 20))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 24))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 20))

        # Contador de monedas (arriba derecha)
        coins_txt = fuente.render(f"{save['coins']}", True, (255, 230, 120))
        coins_w = coins_txt.get_width() + sprite_moneda.get_width() + 12
        screen.blit(sprite_moneda, (ANCHO - 20 - coins_w, 22))
        screen.blit(coins_txt, (ANCHO - 20 - coins_w + sprite_moneda.get_width() + 6, 20))

        # Cards de los items (layout compacto 2 filas)
        for item in items:
            cr = item["card_rect"]
            pygame.draw.rect(screen, (40, 25, 15), cr, border_radius=12)
            pygame.draw.rect(screen, (255, 220, 130), cr, width=2, border_radius=12)

            # Icono centrado en la franja superior (más chico)
            icono = item["icono"]
            icono_rect = icono.get_rect(center=(cr.centerx, cr.top + 38))
            screen.blit(icono, icono_rect)

            # Nombre (auto-escalado al ancho de la card)
            nombre_txt = item["nombre_surf"]
            screen.blit(nombre_txt, (cr.centerx - nombre_txt.get_width() // 2,
                                     cr.top + 78))

            # Descripción (2 líneas, cada una auto-escalada al ancho de la card)
            for j, surf in enumerate(item["descr_surfs"]):
                screen.blit(surf, (cr.centerx - surf.get_width() // 2,
                                   cr.top + 100 + j * 18))

            # Precio
            precio_txt = fuente_desc.render(f"{item['precio']}", True, (255, 230, 120))
            precio_w = precio_txt.get_width() + sprite_moneda.get_width() + 6
            px_left = cr.centerx - precio_w // 2
            screen.blit(sprite_moneda, (px_left, cr.top + 142))
            screen.blit(precio_txt,
                        (px_left + sprite_moneda.get_width() + 6, cr.top + 144))

            # Botón comprar
            br = item["btn_rect"]
            hover = br.collidepoint(mouse_pos)
            sin_plata = save["coins"] < item["precio"]
            if item["tipo"] == "bool":
                ya_lo_tiene = bool(save["items"][item["key"]])
            elif item["tipo"] == "cartel_idx":
                ya_lo_tiene = item["idx_cartel"] in save["items"]["carteles_extra"]
            else:
                ya_lo_tiene = False

            if ya_lo_tiene:
                color_btn = (60, 100, 60)
                label = "COMPRADO"
            elif sin_plata:
                color_btn = (90, 60, 60)
                label = "SIN MONEDAS"
            else:
                color_btn = (120, 80, 30) if hover else (90, 60, 20)
                if item["tipo"] == "balas":
                    label = f"COMPRAR (+{item['cantidad']})"
                else:
                    label = f"COMPRAR ({item['precio']})"
            pygame.draw.rect(screen, color_btn, br, border_radius=8)
            pygame.draw.rect(screen, (255, 220, 130), br, width=2, border_radius=8)
            btn_txt = fuente_desc.render(label, True, (255, 240, 200))
            screen.blit(btn_txt, btn_txt.get_rect(center=br.center))

        # Botón volver
        hover_back = boton_volver_rect.collidepoint(mouse_pos)
        color_back = (90, 90, 90) if hover_back else (60, 60, 60)
        pygame.draw.rect(screen, color_back, boton_volver_rect, border_radius=10)
        pygame.draw.rect(screen, (220, 220, 220), boton_volver_rect,
                         width=2, border_radius=10)
        back_txt = fuente.render("◄ Volver", True, (240, 240, 240))
        screen.blit(back_txt, back_txt.get_rect(center=boton_volver_rect.center))

        # Botón CARTELES (solo si compraste el cartel base)
        if carteles_unlocked:
            hover_c = boton_carteles_rect.collidepoint(mouse_pos)
            color_c = (70, 50, 100) if hover_c else (50, 35, 75)
            pygame.draw.rect(screen, color_c, boton_carteles_rect, border_radius=10)
            pygame.draw.rect(screen, (200, 180, 255), boton_carteles_rect,
                             width=2, border_radius=10)
            carteles_txt = fuente.render("CARTELES", True, (230, 220, 255))
            screen.blit(carteles_txt, carteles_txt.get_rect(center=boton_carteles_rect.center))

        # Mensaje flash (entre los botones de comprar y volver)
        if msg_flash_t > 0:
            msg_flash_t -= 1
            alpha = min(255, msg_flash_t * 4)
            flash_surf = fuente.render(msg_flash, True, (255, 255, 255))
            flash_surf.set_alpha(alpha)
            screen.blit(flash_surf,
                        (ANCHO // 2 - flash_surf.get_width() // 2,
                         ALTO - 105))

        pygame.display.flip()
        clock.tick(FPS)


def cambiar_carteles(screen, clock, save, sprite_moneda,
                     fondo, fuente_titulo, fuente):
    """Apartado para asignar carteles a causas de muerte.
    Tabs arriba (3, una por causa) + lista de carteles abajo. Click en uno
    asigna ese cartel a la tab activa. Click de nuevo lo desasigna.
    Click en un bloqueado → comprarlo."""
    fuente_preview = pygame.font.SysFont("arial", 18, bold=True)

    # Tabs (una por causa de muerte)
    tab_w = 180
    tab_h = 50
    tabs_total_w = tab_w * len(CAUSAS_MUERTE) + 12 * (len(CAUSAS_MUERTE) - 1)
    tabs_x0 = (ANCHO - tabs_total_w) // 2
    tab_y = 100
    tab_rects = {}
    for i, causa in enumerate(CAUSAS_MUERTE):
        tab_rects[causa] = pygame.Rect(
            tabs_x0 + i * (tab_w + 12), tab_y, tab_w, tab_h
        )
    causa_activa = "espinas"

    # Cards de carteles (una por mensaje)
    card_w = 540
    card_h = 56
    cards_y_start = 175
    gap = 8
    margen_x = (ANCHO - card_w) // 2
    cards = []
    for i, mensaje in enumerate(CARTELES_DISPONIBLES):
        rect = pygame.Rect(margen_x, cards_y_start + i * (card_h + gap),
                           card_w, card_h)
        sprite = crear_sprite_cartel(card_w - 180, card_h - 10,
                                     fuente_preview, texto=mensaje)
        cards.append({"rect": rect, "sprite": sprite, "idx": i})

    boton_volver_rect = pygame.Rect(20, ALTO - 55, 130, 40)
    msg_flash = ""
    msg_flash_t = 0

    def cartel_owned(idx):
        if idx == 0:
            return bool(save["items"]["cartel_muerte"])
        return idx in save["items"]["carteles_extra"]

    while True:
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver_rect.collidepoint(ev.pos):
                    return
                # Click en una tab
                for causa, rect in tab_rects.items():
                    if rect.collidepoint(ev.pos):
                        causa_activa = causa
                        break
                # Click en un cartel
                for card in cards:
                    if not card["rect"].collidepoint(ev.pos):
                        continue
                    if cartel_owned(card["idx"]):
                        # Toggle: si ya está asignado a esta causa, desasignar
                        if save["cartel_por_causa"][causa_activa] == card["idx"]:
                            save["cartel_por_causa"][causa_activa] = None
                        else:
                            save["cartel_por_causa"][causa_activa] = card["idx"]
                        guardar_save(save)
                    else:
                        # Bloqueado → comprar
                        if save["coins"] < PRECIO_CARTEL:
                            msg_flash = "Te faltan monedas"
                            msg_flash_t = 90
                        else:
                            save["coins"] -= PRECIO_CARTEL
                            save["items"]["carteles_extra"] = sorted(
                                set(save["items"]["carteles_extra"]) | {card["idx"]}
                            )
                            save["items"]["cartel_muerte"] = True
                            # Auto-asignar a la causa activa
                            save["cartel_por_causa"][causa_activa] = card["idx"]
                            guardar_save(save)
                            msg_flash = "¡Comprado!"
                            msg_flash_t = 120
                    break

        # ---------- Render ----------
        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))

        # Título
        titulo = fuente_titulo.render("CARTELES", True, (230, 200, 255))
        sombra = fuente_titulo.render("CARTELES", True, (40, 25, 60))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 24))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 20))

        # Contador de monedas (arriba derecha)
        coins_txt = fuente.render(f"{save['coins']}", True, (255, 230, 120))
        coins_w = coins_txt.get_width() + sprite_moneda.get_width() + 12
        screen.blit(sprite_moneda, (ANCHO - 20 - coins_w, 22))
        screen.blit(coins_txt,
                    (ANCHO - 20 - coins_w + sprite_moneda.get_width() + 6, 20))

        # Tabs
        for causa, rect in tab_rects.items():
            activa = (causa == causa_activa)
            hover = rect.collidepoint(mouse_pos)
            if activa:
                pygame.draw.rect(screen, (90, 60, 110), rect, border_radius=10)
                pygame.draw.rect(screen, (255, 230, 130), rect, width=3, border_radius=10)
            else:
                color = (60, 45, 75) if hover else (40, 30, 50)
                pygame.draw.rect(screen, color, rect, border_radius=10)
                pygame.draw.rect(screen, (160, 140, 180), rect, width=2, border_radius=10)
            label = fuente.render(CAUSAS_LABELS[causa], True, (240, 230, 255))
            screen.blit(label, label.get_rect(center=rect.center))

        # Cards
        for card in cards:
            r = card["rect"]
            owned = cartel_owned(card["idx"])
            asignado_aqui = (save["cartel_por_causa"][causa_activa] == card["idx"]
                             and owned)
            hover = r.collidepoint(mouse_pos)

            if asignado_aqui:
                pygame.draw.rect(screen, (60, 90, 35), r, border_radius=10)
                pygame.draw.rect(screen, (255, 230, 100), r, width=3, border_radius=10)
            elif owned:
                color_bg = (55, 35, 25) if hover else (35, 22, 15)
                pygame.draw.rect(screen, color_bg, r, border_radius=10)
                pygame.draw.rect(screen, (140, 100, 60), r, width=2, border_radius=10)
            else:
                color_bg = (50, 30, 30) if hover else (30, 20, 20)
                pygame.draw.rect(screen, color_bg, r, border_radius=10)
                pygame.draw.rect(screen, (110, 70, 60), r, width=2, border_radius=10)

            sprite_render = card["sprite"]
            if not owned:
                sprite_render = sprite_render.copy()
                sprite_render.set_alpha(110)
            screen.blit(sprite_render, sprite_render.get_rect(center=r.center))

            if asignado_aqui:
                check = fuente.render("✓", True, (140, 255, 140))
                screen.blit(check, (r.left + 12,
                                    r.centery - check.get_height() // 2))
            elif owned:
                # Mostrar a qué OTRA(s) causa(s) está asignado
                otras = [CAUSAS_LABELS[c] for c in CAUSAS_MUERTE
                         if save["cartel_por_causa"][c] == card["idx"]]
                if otras:
                    txt = fuente_preview.render(
                        "→ " + ", ".join(otras), True, (180, 220, 255)
                    )
                    screen.blit(txt, (r.left + 12,
                                      r.centery - txt.get_height() // 2))
            if not owned:
                precio_txt = fuente.render(f"{PRECIO_CARTEL}", True, (255, 230, 120))
                px_w = precio_txt.get_width() + sprite_moneda.get_width() + 8
                px_left = r.right - px_w - 14
                screen.blit(sprite_moneda,
                            (px_left,
                             r.centery - sprite_moneda.get_height() // 2))
                screen.blit(precio_txt,
                            (px_left + sprite_moneda.get_width() + 8,
                             r.centery - precio_txt.get_height() // 2))

        # Botón volver
        hover_back = boton_volver_rect.collidepoint(mouse_pos)
        color_back = (90, 90, 90) if hover_back else (60, 60, 60)
        pygame.draw.rect(screen, color_back, boton_volver_rect, border_radius=10)
        pygame.draw.rect(screen, (220, 220, 220), boton_volver_rect,
                         width=2, border_radius=10)
        back_txt = fuente.render("◄ Volver", True, (240, 240, 240))
        screen.blit(back_txt, back_txt.get_rect(center=boton_volver_rect.center))

        # Mensaje flash
        if msg_flash_t > 0:
            msg_flash_t -= 1
            alpha = min(255, msg_flash_t * 4)
            flash_surf = fuente.render(msg_flash, True, (255, 255, 255))
            flash_surf.set_alpha(alpha)
            screen.blit(flash_surf,
                        (ANCHO // 2 - flash_surf.get_width() // 2,
                         ALTO - 100))

        pygame.display.flip()
        clock.tick(FPS)


def minijuego_derriba_enanos(screen, clock, fondo, fuente_titulo, fuente):
    """Minijuego estilo Angry Birds: con la honda, derribá a los enanos enemigos.

    Click + arrastrar sobre la piña para apuntar y soltar para disparar.
    """
    SUELO_Y = 540
    HONDA_BX, HONDA_TY = 130, SUELO_Y - 90  # base y punta de la honda
    PINIA_REST = (HONDA_BX, HONDA_TY)
    GRAV = 0.45
    DRAG_MAX = 130
    POTENCIA = 0.22
    AIRE = 0.999
    REBOTE_PISO = 0.62
    REBOTE_BLOQUE = 0.55
    PINIA_R = 17        # mitad del sprite de la piña
    ENANO_W, ENANO_H = 44, 56
    PINIAS_POR_NIVEL = 7

    sprite_pinia = pygame.transform.smoothscale(cargar_imagen("pinia.png"), (PINIA_R * 2, PINIA_R * 2))
    sprite_enano = pygame.transform.smoothscale(cargar_imagen("enano_enemigo.png"), (ENANO_W, ENANO_H))
    sprite_enano_caido = pygame.transform.rotate(sprite_enano, 90)

    boton_volver = pygame.Rect(20, 15, 130, 40)
    boton_reset = pygame.Rect(160, 15, 220, 40)
    fuente_btn = pygame.font.SysFont("arial", 20, bold=True)

    nivel = 1

    def mk_enano(x, y):
        return {"x": x, "y": y, "vx": 0.0, "vy": 0.0, "hp": 1, "alive": True}

    def stack(x, base_y, n):
        # Apila n enanos uno arriba del otro, el más bajo apoyado en base_y.
        return [mk_enano(x, base_y - ENANO_H // 2 - i * ENANO_H) for i in range(n)]

    def crear_escenario(n):
        enemigos = []
        bloques = []
        # Zona horizontal donde se reparten las pilas (a la derecha, lejos de la honda)
        x_min, x_max = 460, 780
        sep = 70  # separación mínima entre pilas para que no se monten

        def repartir(n_pilas, lo=x_min, hi=x_max):
            slots = list(range(lo, hi - sep + 1, sep))
            random.shuffle(slots)
            xs = sorted(slots[:n_pilas])
            return [x + random.randint(0, sep // 2) for x in xs]

        if n == 1:
            # Pilas sueltas en el piso, alturas aleatorias
            n_pilas = random.randint(3, 5)
            for x in repartir(n_pilas):
                enemigos += stack(x, SUELO_Y, random.randint(1, 4))
        elif n == 2:
            # Plataforma con dos columnas + pilas arriba y a los costados
            col_h = random.randint(80, 110)
            plat_w = random.randint(150, 210)
            plat_x = random.randint(540, max(541, x_max - plat_w - 20))
            bloques.append({"rect": pygame.Rect(plat_x, SUELO_Y - col_h, 28, col_h), "hp": 2, "alive": True})
            bloques.append({"rect": pygame.Rect(plat_x + plat_w - 28, SUELO_Y - col_h, 28, col_h), "hp": 2, "alive": True})
            bloques.append({"rect": pygame.Rect(plat_x, SUELO_Y - col_h - 20, plat_w, 20), "hp": 2, "alive": True})
            # Pilas arriba de la plataforma
            n_arriba = random.randint(2, 3)
            margen = 30
            for i in range(n_arriba):
                if n_arriba == 1:
                    sx = plat_x + plat_w // 2
                else:
                    sx = plat_x + margen + i * (plat_w - 2 * margen) // (n_arriba - 1)
                enemigos += stack(sx, SUELO_Y - col_h - 20, random.randint(1, 3))
            # Pila adentro de la bóveda (a veces)
            if random.random() < 0.6:
                enemigos += stack(plat_x + plat_w // 2, SUELO_Y, random.randint(1, 2))
            # Pilas sueltas en el piso a los costados
            if plat_x - x_min > sep:
                enemigos += stack(random.randint(x_min, plat_x - sep + 20), SUELO_Y, random.randint(1, 3))
            if x_max - (plat_x + plat_w) > sep:
                enemigos += stack(random.randint(plat_x + plat_w + 10, x_max), SUELO_Y, random.randint(1, 3))
        else:
            # Fortaleza con columnas, plataforma y pilas grandes encima
            cols = random.randint(3, 5)
            col_h = random.randint(60, 90)
            paso = 70
            plat_w = cols * paso
            plat_x = random.randint(480, max(481, x_max - plat_w))
            for i in range(cols):
                bx = plat_x + i * paso + (paso - 24) // 2
                bloques.append({"rect": pygame.Rect(bx, SUELO_Y - col_h, 24, col_h), "hp": 2, "alive": True})
            bloques.append({"rect": pygame.Rect(plat_x, SUELO_Y - col_h - 20, plat_w, 20), "hp": 2, "alive": True})
            # Pilas sobre la plataforma
            for i in range(cols):
                sx = plat_x + i * paso + paso // 2
                enemigos += stack(sx, SUELO_Y - col_h - 20, random.randint(1, 4))
            # Pilas chicas al pie de la fortaleza
            if plat_x - x_min > 30:
                enemigos += stack(max(x_min, plat_x - 40), SUELO_Y, random.randint(1, 3))
            if x_max - (plat_x + plat_w) > 30:
                enemigos += stack(min(x_max, plat_x + plat_w + 40), SUELO_Y, random.randint(1, 3))
        return enemigos, bloques

    enemigos, bloques = crear_escenario(nivel)
    pinias_restantes = PINIAS_POR_NIVEL
    px, py = PINIA_REST
    pvx, pvy = 0.0, 0.0
    estado = "esperando"          # esperando | apuntando | volando
    drag_pos = None
    estado_juego = "jugando"      # jugando | ganaste | perdiste
    quieto_frames = 0
    tiempo_vuelo = 0

    def reset_pinia():
        nonlocal px, py, pvx, pvy, estado, drag_pos, quieto_frames, tiempo_vuelo
        px, py = PINIA_REST
        pvx, pvy = 0.0, 0.0
        estado = "esperando"
        drag_pos = None
        quieto_frames = 0
        tiempo_vuelo = 0

    def reset_nivel():
        nonlocal enemigos, bloques, pinias_restantes, estado_juego
        enemigos, bloques = crear_escenario(nivel)
        pinias_restantes = PINIAS_POR_NIVEL
        estado_juego = "jugando"
        reset_pinia()

    def avanzar_nivel():
        nonlocal nivel
        nivel = nivel + 1 if nivel < 3 else 1
        reset_nivel()

    while True:
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return
                if ev.key == pygame.K_r:
                    reset_nivel()
                if ev.key == pygame.K_n and estado_juego == "ganaste":
                    avanzar_nivel()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver.collidepoint(ev.pos):
                    return
                if boton_reset.collidepoint(ev.pos):
                    reset_nivel()
                    continue
                if estado_juego == "jugando" and estado == "esperando":
                    dx = ev.pos[0] - PINIA_REST[0]
                    dy = ev.pos[1] - PINIA_REST[1]
                    if dx * dx + dy * dy < 90 * 90:
                        estado = "apuntando"
                        drag_pos = ev.pos
            if ev.type == pygame.MOUSEMOTION and estado == "apuntando":
                drag_pos = ev.pos
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                if estado == "apuntando" and drag_pos is not None:
                    dx = drag_pos[0] - PINIA_REST[0]
                    dy = drag_pos[1] - PINIA_REST[1]
                    dist = math.hypot(dx, dy)
                    if dist > DRAG_MAX:
                        f = DRAG_MAX / dist
                        dx *= f; dy *= f
                    if dist < 8:
                        # tirón demasiado chico: cancelar sin gastar piña
                        estado = "esperando"
                        drag_pos = None
                    else:
                        pvx = -dx * POTENCIA
                        pvy = -dy * POTENCIA
                        px = PINIA_REST[0] + dx
                        py = PINIA_REST[1] + dy
                        estado = "volando"
                        drag_pos = None
                        pinias_restantes -= 1
                        tiempo_vuelo = 0

        # ---- Update piña ----
        if estado == "volando":
            tiempo_vuelo += 1
            pvy += GRAV
            pvx *= AIRE
            px += pvx
            py += pvy

            on_ground = False
            if py >= SUELO_Y - PINIA_R:
                py = SUELO_Y - PINIA_R
                if abs(pvy) > 0.6:
                    pvy = -pvy * REBOTE_PISO
                else:
                    pvy = 0.0
                pvx *= 0.94
                on_ground = True

            # Si la piña sale por los costados (o se va volando para arriba),
            # se pierde y volvemos a cargar.
            if px < -PINIA_R or px > ANCHO + PINIA_R or py < -PINIA_R * 4:
                reset_pinia()
                continue

            pinia_rect = pygame.Rect(int(px - PINIA_R), int(py - PINIA_R), PINIA_R * 2, PINIA_R * 2)

            for b in bloques:
                if not b["alive"]:
                    continue
                if pinia_rect.colliderect(b["rect"]):
                    speed = math.hypot(pvx, pvy)
                    if speed > 4:
                        b["hp"] -= 1
                        if b["hp"] <= 0:
                            b["alive"] = False
                    ovl_x = min(pinia_rect.right - b["rect"].left, b["rect"].right - pinia_rect.left)
                    ovl_y = min(pinia_rect.bottom - b["rect"].top, b["rect"].bottom - pinia_rect.top)
                    if ovl_x < ovl_y:
                        if pinia_rect.centerx < b["rect"].centerx:
                            px -= ovl_x
                        else:
                            px += ovl_x
                        pvx = -pvx * REBOTE_BLOQUE
                    else:
                        if pinia_rect.centery < b["rect"].centery:
                            py -= ovl_y
                            # Apoyada arriba del bloque: la asentamos
                            # directamente. Antes rebotaba con umbral 0.6,
                            # haciendo varios minirebotes que reseteaban
                            # `quieto_frames` y dejaban la piña "pegada" 1-2 s
                            # sobre la plataforma rompible.
                            pvy = 0.0
                            pvx *= 0.85
                            on_ground = True
                        else:
                            py += ovl_y
                            pvy = -pvy * REBOTE_BLOQUE
                    pvx *= 0.9
                    pinia_rect = pygame.Rect(int(px - PINIA_R), int(py - PINIA_R), PINIA_R * 2, PINIA_R * 2)

            for en in enemigos:
                if not en["alive"]:
                    continue
                en_rect = pygame.Rect(int(en["x"] - ENANO_W // 2), int(en["y"] - ENANO_H // 2), ENANO_W, ENANO_H)
                if pinia_rect.colliderect(en_rect):
                    speed = math.hypot(pvx, pvy)
                    if speed > 2.5:
                        en["hp"] -= 1
                        en["vx"] = pvx * 0.5
                        en["vy"] = -abs(pvy) * 0.4 - 3
                        if en["hp"] <= 0:
                            en["alive"] = False
                    pvx *= 0.5; pvy *= 0.5

            if on_ground and abs(pvx) < 0.6 and abs(pvy) < 0.6:
                quieto_frames += 1
            else:
                quieto_frames = 0

            if quieto_frames > 18 or tiempo_vuelo > 60 * 4:
                reset_pinia()

        # ---- Update bloques (caen sin soporte) ----
        for b in bloques:
            if not b["alive"]:
                continue
            if b["rect"].bottom >= SUELO_Y:
                b["rect"].bottom = SUELO_Y
                continue
            soporte = False
            for b2 in bloques:
                if b2 is b or not b2["alive"]:
                    continue
                if (abs(b2["rect"].top - b["rect"].bottom) < 3 and
                        b2["rect"].left < b["rect"].right and
                        b2["rect"].right > b["rect"].left):
                    soporte = True
                    break
            if not soporte:
                b["rect"].y += 5
                if b["rect"].bottom > SUELO_Y:
                    b["rect"].bottom = SUELO_Y

        # ---- Update enemigos (gravedad + roce) ----
        # Procesamos de abajo hacia arriba para que los apilados encuentren
        # soporte en el de abajo recién asentado.
        enemigos.sort(key=lambda e: -e["y"])
        for en in enemigos:
            base_y = en["y"] + ENANO_H // 2
            soporte = False
            soporte_y = None
            if base_y >= SUELO_Y - 1:
                soporte = True
                soporte_y = SUELO_Y
            else:
                for b in bloques:
                    if not b["alive"]:
                        continue
                    if (abs(base_y - b["rect"].top) < 5 and
                            b["rect"].left < en["x"] + ENANO_W // 2 and
                            b["rect"].right > en["x"] - ENANO_W // 2):
                        soporte = True
                        soporte_y = b["rect"].top
                        break
                if not soporte:
                    for en2 in enemigos:
                        if en2 is en or not en2["alive"]:
                            continue
                        en2_top = en2["y"] - ENANO_H // 2
                        if (abs(base_y - en2_top) < 6 and
                                abs(en["x"] - en2["x"]) < ENANO_W * 0.7):
                            soporte = True
                            soporte_y = en2_top
                            break
            if soporte and en["vy"] >= 0:
                en["vy"] = 0.0
                en["y"] = soporte_y - ENANO_H // 2
            else:
                en["vy"] += GRAV * 0.8
            en["x"] += en["vx"]
            en["y"] += en["vy"]
            en["vx"] *= 0.92 if soporte else 0.99
            if en["x"] < ENANO_W // 2:
                en["x"] = ENANO_W // 2; en["vx"] = -en["vx"] * 0.4
            if en["x"] > ANCHO - ENANO_W // 2:
                en["x"] = ANCHO - ENANO_W // 2; en["vx"] = -en["vx"] * 0.4

        # ---- Estado del juego ----
        if estado_juego == "jugando":
            if not any(e["alive"] for e in enemigos):
                estado_juego = "ganaste"
            elif pinias_restantes <= 0 and estado == "esperando":
                estado_juego = "perdiste"

        # ---- Render ----
        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 90))
        screen.blit(overlay, (0, 0))

        # Suelo
        pygame.draw.rect(screen, (60, 95, 50), (0, SUELO_Y, ANCHO, ALTO - SUELO_Y))
        pygame.draw.rect(screen, (40, 70, 35), (0, SUELO_Y, ANCHO, 5))

        # Honda (palitos en Y)
        pygame.draw.line(screen, (90, 60, 30), (HONDA_BX - 14, SUELO_Y), (HONDA_BX - 6, HONDA_TY + 5), 8)
        pygame.draw.line(screen, (90, 60, 30), (HONDA_BX + 14, SUELO_Y), (HONDA_BX + 6, HONDA_TY + 5), 8)

        # Bloques
        for b in bloques:
            if not b["alive"]:
                continue
            color = (135, 95, 55) if b["hp"] >= 2 else (170, 115, 65)
            pygame.draw.rect(screen, color, b["rect"], border_radius=4)
            pygame.draw.rect(screen, (60, 40, 20), b["rect"], width=2, border_radius=4)

        # Enemigos (los derribados desaparecen)
        for en in enemigos:
            if en["alive"]:
                rect = sprite_enano.get_rect(center=(int(en["x"]), int(en["y"])))
                screen.blit(sprite_enano, rect)

        # Goma + piña + trayectoria
        if estado == "apuntando" and drag_pos is not None:
            dx = drag_pos[0] - PINIA_REST[0]
            dy = drag_pos[1] - PINIA_REST[1]
            dist = math.hypot(dx, dy)
            if dist > DRAG_MAX:
                f = DRAG_MAX / dist
                dx *= f; dy *= f
            ax, ay = PINIA_REST[0] + dx, PINIA_REST[1] + dy
            pygame.draw.line(screen, (40, 25, 15), (HONDA_BX - 6, HONDA_TY + 5), (ax, ay), 4)
            pygame.draw.line(screen, (40, 25, 15), (HONDA_BX + 6, HONDA_TY + 5), (ax, ay), 4)
            screen.blit(sprite_pinia, sprite_pinia.get_rect(center=(int(ax), int(ay))))
            sim_vx = -dx * POTENCIA
            sim_vy = -dy * POTENCIA
            sx, sy = ax, ay
            for i in range(28):
                sim_vy += GRAV
                sx += sim_vx
                sy += sim_vy
                if sy >= SUELO_Y - PINIA_R or sx <= 0 or sx >= ANCHO:
                    break
                if i % 2 == 0:
                    pygame.draw.circle(screen, (255, 255, 255), (int(sx), int(sy)), 2)
        elif estado == "volando":
            screen.blit(sprite_pinia, sprite_pinia.get_rect(center=(int(px), int(py))))
        else:
            screen.blit(sprite_pinia, sprite_pinia.get_rect(center=PINIA_REST))

        # Botones HUD
        for rect, base, borde, label in (
            (boton_volver, (40, 30, 60), (200, 180, 255), "VOLVER"),
            (boton_reset,  (40, 60, 40), (180, 230, 200), "REINICIAR  (R)"),
        ):
            hover = rect.collidepoint(mouse_pos)
            color = tuple(min(255, c + 20) for c in base) if hover else base
            pygame.draw.rect(screen, color, rect, border_radius=8)
            pygame.draw.rect(screen, borde, rect, width=2, border_radius=8)
            txt = fuente_btn.render(label, True, (240, 240, 250))
            screen.blit(txt, txt.get_rect(center=rect.center))

        vivos = sum(1 for e in enemigos if e["alive"])
        info = fuente.render(
            f"Nivel {nivel}   Pinias: {pinias_restantes}   Enanos: {vivos}",
            True, (255, 255, 255)
        )
        screen.blit(info, (ANCHO - info.get_width() - 20, 22))

        if estado_juego == "ganaste":
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            ov.fill((0, 60, 0, 130))
            screen.blit(ov, (0, 0))
            t = fuente_titulo.render("GANASTE!", True, (255, 255, 200))
            screen.blit(t, t.get_rect(center=(ANCHO // 2, ALTO // 2 - 30)))
            tip_txt = "N: siguiente nivel    R: reiniciar    ESC: volver" if nivel < 3 \
                else "Ultimo nivel limpio.  N: empezar de nuevo    ESC: volver"
            tip = fuente.render(tip_txt, True, (240, 240, 240))
            screen.blit(tip, tip.get_rect(center=(ANCHO // 2, ALTO // 2 + 25)))
        elif estado_juego == "perdiste":
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            ov.fill((60, 0, 0, 130))
            screen.blit(ov, (0, 0))
            t = fuente_titulo.render("SE TE ACABARON", True, (255, 220, 220))
            screen.blit(t, t.get_rect(center=(ANCHO // 2, ALTO // 2 - 35)))
            tip = fuente.render("R: reiniciar    ESC: volver", True, (240, 240, 240))
            screen.blit(tip, tip.get_rect(center=(ANCHO // 2, ALTO // 2 + 25)))

        pygame.display.flip()
        clock.tick(FPS)


def pantalla_minijuegos(screen, clock, fondo, fuente_titulo, fuente):
    """Sub-apartado MINIJUEGOS dentro de NIVELES."""
    boton_volver_rect = pygame.Rect(20, ALTO - 55, 130, 40)
    boton_derriba_rect = pygame.Rect(ANCHO // 2 - 220, ALTO // 2 - 130, 440, 130)
    fuente_chica = pygame.font.SysFont("arial", 20, bold=True)
    fuente_btn_titulo = pygame.font.SysFont("arialblack,arial", 32, bold=True)

    while True:
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_d):
                    minijuego_derriba_enanos(screen, clock, fondo, fuente_titulo, fuente)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver_rect.collidepoint(ev.pos):
                    return
                if boton_derriba_rect.collidepoint(ev.pos):
                    minijuego_derriba_enanos(screen, clock, fondo, fuente_titulo, fuente)

        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))

        titulo = fuente_titulo.render("MINIJUEGOS", True, (200, 230, 255))
        sombra = fuente_titulo.render("MINIJUEGOS", True, (30, 40, 70))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 24))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 20))

        # Botón "DERRIBA ENANOS" — todo el texto va adentro
        hover_d = boton_derriba_rect.collidepoint(mouse_pos)
        color_d = (90, 60, 50) if hover_d else (65, 45, 40)
        pygame.draw.rect(screen, color_d, boton_derriba_rect, border_radius=14)
        pygame.draw.rect(screen, (255, 200, 150), boton_derriba_rect, width=3, border_radius=14)
        nombre = fuente_btn_titulo.render("DERRIBA ENANOS", True, (255, 230, 200))
        screen.blit(nombre, nombre.get_rect(center=(boton_derriba_rect.centerx,
                                                    boton_derriba_rect.top + 35)))
        sub = fuente_chica.render("click + arrastrar para apuntar", True, (240, 220, 200))
        screen.blit(sub, sub.get_rect(center=(boton_derriba_rect.centerx,
                                              boton_derriba_rect.top + 75)))
        hint = fuente_chica.render("ENTER / ESPACIO / D para jugar", True, (220, 200, 180))
        screen.blit(hint, hint.get_rect(center=(boton_derriba_rect.centerx,
                                                boton_derriba_rect.top + 102)))

        hover_v = boton_volver_rect.collidepoint(mouse_pos)
        color_v = (60, 60, 80) if hover_v else (40, 40, 60)
        pygame.draw.rect(screen, color_v, boton_volver_rect, border_radius=10)
        pygame.draw.rect(screen, (200, 180, 255), boton_volver_rect, width=2, border_radius=10)
        volver_txt = fuente.render("VOLVER", True, (230, 220, 255))
        screen.blit(volver_txt, volver_txt.get_rect(center=boton_volver_rect.center))

        pygame.display.flip()
        clock.tick(FPS)


def boss_fight(screen, clock, enano_sprite, save, sprite_moneda,
               sprites_pinias, sprite_enemigo, fondo, fuente_titulo, fuente):
    """Boss fight con plataformeo en arena cerrada.

    - Cámara fija (no scroll). Plataformas estáticas (piñas).
    - Cada 5 s te dan +2 balas. Se apunta con el mouse (click izq.).
    - El boss aguanta 3 hits. El boss tira balas al jugador.
    - Al ganar: 1ra vez desbloqueás la skin 'enano_boss'; siguientes te dan +100 monedas.
    - Las balas son LOCALES: no tocan save['items']['pistola_balas'].
    """
    cam_y = 0  # Sin scroll
    enano = Enano(enano_sprite, ANCHO // 2, ALTO - 200)
    enano.vy = 0  # arranca quieto

    # Layout fijo de plataformas (piñas estáticas).
    # "Suelo" abajo: una hilera ancha de piñas para que rebotes siempre.
    pinias = []
    for x in range(40, ANCHO, 90):
        pinias.append(Pinia(sprites_pinias, x, ALTO - 50, tipo="normal"))
    # Plataformas medias y altas
    layout = [
        (160,         ALTO - 200, "normal"),
        (ANCHO - 160, ALTO - 200, "normal"),
        (ANCHO // 2,  ALTO - 320, "dorada"),
        (90,          ALTO - 360, "normal"),
        (ANCHO - 90,  ALTO - 360, "normal"),
        (ANCHO // 2 - 180, ALTO - 460, "normal"),
        (ANCHO // 2 + 180, ALTO - 460, "normal"),
    ]
    for x, y, tipo in layout:
        pinias.append(Pinia(sprites_pinias, x, y, tipo=tipo))

    boss = BossEnano(sprite_enemigo, ANCHO // 2, 160)

    balas_boss = []      # balas que dispara el boss al jugador
    balas_jugador = []   # balas que dispara el jugador (mouse aim)
    particulas = []

    boss_balas = BOSS_BALAS_INICIALES   # contador LOCAL (no toca el save)
    ultima_recarga = pygame.time.get_ticks()

    game_over = False
    victoria = False
    final_persistido = False
    skin_recompensada = False
    monedas_ganadas = 0
    flash_dorada = 0

    def disparar_hacia(mx, my):
        nonlocal boss_balas
        if boss_balas <= 0 or game_over or victoria:
            return
        ox = enano.rect.centerx
        oy = enano.rect.centery - 4
        dx = mx - ox
        dy = my - oy
        dist = max(1.0, math.hypot(dx, dy))
        vx = dx / dist * VELOCIDAD_BALA_JUGADOR
        vy = dy / dist * VELOCIDAD_BALA_JUGADOR
        balas_jugador.append(BalaJugador(ox, oy, vx, vy))
        boss_balas -= 1
        for _ in range(8):
            particulas.append(Particula(
                ox, oy,
                random.choice([(220, 220, 220), (180, 180, 180), (255, 240, 200)])
            ))

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    return "salir"
                if (game_over or victoria) and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                    return "menu"
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                disparar_hacia(*ev.pos)

        teclas = pygame.key.get_pressed()
        ms_actual = pygame.time.get_ticks()

        if not game_over and not victoria:
            # Recarga periódica de balas (solo da +2 si el contador no llegó al tope)
            if ms_actual - ultima_recarga >= BOSS_RECARGA_MS:
                ultima_recarga = ms_actual
                if boss_balas < BOSS_BALAS_MAX:
                    boss_balas = min(BOSS_BALAS_MAX, boss_balas + BOSS_BALAS_POR_RECARGA)
                    flash_dorada = max(flash_dorada, 14)
                    for _ in range(20):
                        particulas.append(Particula(
                            enano.rect.centerx, enano.rect.top,
                            random.choice([(255, 220, 80), (255, 240, 160)])
                        ))

            enano.update(teclas)
            boss.update(ms_actual, enano, balas_boss)

            # Rebote en piñas (solo si está cayendo)
            if enano.vy > 0:
                for p in pinias:
                    if not p.activa:
                        continue
                    pies = enano.rect.bottom
                    pies_prev = pies - int(enano.vy)
                    if (pies >= p.rect.top and pies_prev <= p.rect.top + 5 and
                            p.rect.left - 5 < enano.rect.centerx < p.rect.right + 5):
                        if p.tipo == "dorada":
                            enano.saltar(FUERZA_SALTO_DORADA)
                            p.tipo = "normal"
                            p.sprite = sprites_pinias["normal"]
                            for _ in range(20):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (255, 220, 80)
                                ))
                        else:
                            enano.saltar()
                            for _ in range(6):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (160, 110, 70)
                                ))
                        break

            # Balas del boss → jugador
            for b in balas_boss:
                b.update()
                if b.activa and b.rect.colliderect(enano.rect):
                    b.activa = False
                    for _ in range(25):
                        particulas.append(Particula(
                            enano.rect.centerx, enano.rect.centery, (255, 80, 80)
                        ))
                    game_over = True
            balas_boss = [b for b in balas_boss
                          if b.activa
                          and -200 < b.rect.x < ANCHO + 200
                          and -200 < b.rect.y < ALTO + 200]

            # Balas del jugador → boss
            for bj in balas_jugador:
                bj.update()
                if not bj.activa:
                    continue
                if not boss.muerto and bj.rect.colliderect(boss.rect):
                    if boss.hit(ms_actual):
                        bj.activa = False
                        flash_dorada = max(flash_dorada, 28)
                        for _ in range(40):
                            particulas.append(Particula(
                                boss.rect.centerx, boss.rect.centery,
                                random.choice([(255, 220, 80), (220, 40, 40),
                                               (255, 100, 100), (255, 240, 200)])
                            ))
            balas_jugador = [bj for bj in balas_jugador
                             if bj.activa
                             and -200 < bj.rect.x < ANCHO + 200
                             and -200 < bj.rect.y < ALTO + 200]

            if boss.muerto:
                victoria = True
                # Explosión del boss
                for _ in range(80):
                    particulas.append(Particula(
                        boss.rect.centerx, boss.rect.centery,
                        random.choice([(255, 220, 80), (255, 150, 0),
                                       (220, 40, 40), (255, 240, 200)])
                    ))
                flash_dorada = 50

            # Caída fuera de pantalla
            if enano.rect.y > ALTO + 50:
                game_over = True

        # Persistir resultado una sola vez al terminar
        if (victoria or game_over) and not final_persistido:
            final_persistido = True
            save["boss_last_played"] = time.time()
            if victoria:
                if not save.get("boss_skin_unlocked", False):
                    save["boss_skin_unlocked"] = True
                    skin_recompensada = True
                else:
                    monedas_ganadas = BOSS_RECOMPENSA_MONEDAS
                    save["coins"] += monedas_ganadas
            guardar_save(save)

        # Update partículas
        for p in particulas:
            p.update()
        particulas = [p for p in particulas if p.vida > 0]

        # ---------- Render ----------
        screen.blit(fondo, (0, 0))
        # Tinte rojizo para sentir la arena del boss
        tinte = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        tinte.fill((40, 0, 30, 110))
        screen.blit(tinte, (0, 0))

        if flash_dorada > 0:
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            ov.fill((255, 220, 80, min(255, flash_dorada * 4)))
            screen.blit(ov, (0, 0))
            flash_dorada -= 1

        for p in pinias:
            p.draw(screen, cam_y)
        boss.draw(screen, cam_y)
        for b in balas_boss:
            b.draw(screen, cam_y)
        for bj in balas_jugador:
            bj.draw(screen, cam_y)
        for part in particulas:
            part.draw(screen, cam_y)
        enano.draw(screen, cam_y)

        # HUD: barra de HP del boss
        bar_w, bar_h = 260, 20
        bar_x = ANCHO // 2 - bar_w // 2
        bar_y = 24
        label = fuente.render("BOSS", True, (255, 200, 200))
        sombra_label = fuente.render("BOSS", True, (0, 0, 0))
        screen.blit(sombra_label, (ANCHO // 2 - label.get_width() // 2 + 2, bar_y - 26 + 2))
        screen.blit(label, (ANCHO // 2 - label.get_width() // 2, bar_y - 26))
        pygame.draw.rect(screen, (40, 0, 0), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        if not boss.muerto and boss.hp > 0:
            fill_w = int(bar_w * boss.hp / BOSS_HP)
            pygame.draw.rect(screen, (220, 40, 40),
                             (bar_x, bar_y, fill_w, bar_h), border_radius=6)
        pygame.draw.rect(screen, (255, 200, 200),
                         (bar_x, bar_y, bar_w, bar_h), width=2, border_radius=6)
        # Tres marcadores (1 por HP) para que se vea cuántos golpes faltan
        for i in range(1, BOSS_HP):
            mx = bar_x + int(bar_w * i / BOSS_HP)
            pygame.draw.line(screen, (255, 200, 200),
                             (mx, bar_y + 2), (mx, bar_y + bar_h - 2), 1)

        # HUD: balas y recarga
        bal_str = f"Balas: {boss_balas}"
        bal_txt = fuente.render(bal_str, True, (255, 240, 180))
        bal_sombra = fuente.render(bal_str, True, (0, 0, 0))
        screen.blit(bal_sombra, (22, 22))
        screen.blit(bal_txt, (20, 20))
        ms_to_recarga = max(0, BOSS_RECARGA_MS - (ms_actual - ultima_recarga))
        rec_str = f"Recarga: {ms_to_recarga / 1000:.1f}s"
        rec_txt = fuente.render(rec_str, True, (220, 220, 240))
        rec_sombra = fuente.render(rec_str, True, (0, 0, 0))
        screen.blit(rec_sombra, (22, 52))
        screen.blit(rec_txt, (20, 50))

        hint_str = "click izq. para disparar — apuntás con el mouse"
        hint_font = pygame.font.SysFont("arial", 16, bold=True)
        hint_txt = hint_font.render(hint_str, True, (220, 220, 230))
        hint_sombra = hint_font.render(hint_str, True, (0, 0, 0))
        screen.blit(hint_sombra, (22, 84))
        screen.blit(hint_txt, (20, 82))

        # Aim reticle (mira que sigue al mouse) — solo durante el combate
        if not game_over and not victoria:
            mx, my = pygame.mouse.get_pos()
            color_reticle = (255, 100, 100) if boss_balas > 0 else (140, 140, 140)
            pygame.draw.circle(screen, color_reticle, (mx, my), 14, width=2)
            pygame.draw.line(screen, color_reticle, (mx - 8, my), (mx + 8, my), 1)
            pygame.draw.line(screen, color_reticle, (mx, my - 8), (mx, my + 8), 1)

        # Pantallas finales
        if game_over:
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 180))
            screen.blit(ov, (0, 0))
            t = fuente_titulo.render("¡TE MATÓ EL BOSS!", True, (255, 100, 100))
            screen.blit(t, (ANCHO // 2 - t.get_width() // 2, 200))
            cd_txt = fuente.render("Cooldown: 10 minutos", True, (220, 220, 240))
            screen.blit(cd_txt, (ANCHO // 2 - cd_txt.get_width() // 2, 290))
            r1 = fuente.render("ESPACIO para volver al menú", True, (220, 220, 220))
            screen.blit(r1, (ANCHO // 2 - r1.get_width() // 2, 360))
            r2 = fuente.render("ESC para salir", True, (220, 220, 220))
            screen.blit(r2, (ANCHO // 2 - r2.get_width() // 2, 395))
        elif victoria:
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            ov.fill((0, 30, 0, 170))
            screen.blit(ov, (0, 0))
            t = fuente_titulo.render("¡BOSS DERROTADO!", True, (255, 230, 130))
            sombra_t = fuente_titulo.render("¡BOSS DERROTADO!", True, (40, 25, 0))
            screen.blit(sombra_t, (ANCHO // 2 - t.get_width() // 2 + 3, 173))
            screen.blit(t, (ANCHO // 2 - t.get_width() // 2, 170))

            if skin_recompensada:
                msg = fuente.render("Desbloqueaste una skin nueva:",
                                    True, (255, 255, 255))
                screen.blit(msg, (ANCHO // 2 - msg.get_width() // 2, 270))
                skin_name = fuente_titulo.render("ENANO BOSS", True, (255, 220, 130))
                skin_sombra = fuente_titulo.render("ENANO BOSS", True, (40, 25, 0))
                screen.blit(skin_sombra, (ANCHO // 2 - skin_name.get_width() // 2 + 2, 312))
                screen.blit(skin_name, (ANCHO // 2 - skin_name.get_width() // 2, 310))
            else:
                msg_str = f"+{BOSS_RECOMPENSA_MONEDAS} monedas"
                msg = fuente.render(msg_str, True, (255, 230, 120))
                msg_sombra = fuente.render(msg_str, True, (0, 0, 0))
                cx = ANCHO // 2 - msg.get_width() // 2
                screen.blit(sprite_moneda, (cx - 32, 295))
                screen.blit(msg_sombra, (cx + 2, 295 + 2))
                screen.blit(msg, (cx, 295))

            cd_txt = fuente.render("Cooldown: 10 minutos antes del próximo intento",
                                   True, (220, 220, 240))
            screen.blit(cd_txt, (ANCHO // 2 - cd_txt.get_width() // 2, 365))
            r1 = fuente.render("ESPACIO para volver al menú", True, (220, 220, 220))
            screen.blit(r1, (ANCHO // 2 - r1.get_width() // 2, 415))

        pygame.display.flip()
        clock.tick(FPS)


def pantalla_niveles(screen, clock, save, fondo, fuente_titulo, fuente):
    """Apartado NIVELES. Devuelve None si volvés, o el nombre del nivel elegido
    (ej. 'plataformas', 'boss') para que el main loop lance el modo correcto.
    Bloquea el botón si el cooldown del nivel sigue activo."""
    boton_volver_rect = pygame.Rect(20, ALTO - 55, 130, 40)
    boton_minijuegos_rect = pygame.Rect(ANCHO - 300, ALTO - 75, 280, 60)
    boton_plataformas_rect = pygame.Rect(ANCHO // 2 - 220, 130, 440, 120)
    boton_boss_rect = pygame.Rect(ANCHO // 2 - 220, 270, 440, 120)
    fuente_chica = pygame.font.SysFont("arial", 20, bold=True)
    fuente_btn_titulo = pygame.font.SysFont("arialblack,arial", 32, bold=True)

    def cooldown_restante():
        ultimo = save.get("nivel_plataformas_last_played", 0.0)
        return max(0, COOLDOWN_PLATAFORMAS_S - (time.time() - ultimo))

    def cooldown_boss_restante():
        ultimo = save.get("boss_last_played", 0.0)
        return max(0, COOLDOWN_BOSS_S - (time.time() - ultimo))

    while True:
        cd = cooldown_restante()
        bloqueado = cd > 0
        cd_boss = cooldown_boss_restante()
        bloqueado_boss = cd_boss > 0
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return None
                if ev.key == pygame.K_m:
                    pantalla_minijuegos(screen, clock, fondo, fuente_titulo, fuente)
                if ev.key in (pygame.K_p, pygame.K_RETURN, pygame.K_SPACE) and not bloqueado:
                    return "plataformas"
                if ev.key == pygame.K_b and not bloqueado_boss:
                    return "boss"
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver_rect.collidepoint(ev.pos):
                    return None
                if boton_minijuegos_rect.collidepoint(ev.pos):
                    pantalla_minijuegos(screen, clock, fondo, fuente_titulo, fuente)
                if boton_plataformas_rect.collidepoint(ev.pos) and not bloqueado:
                    return "plataformas"
                if boton_boss_rect.collidepoint(ev.pos) and not bloqueado_boss:
                    return "boss"

        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))

        titulo = fuente_titulo.render("NIVELES", True, (220, 200, 255))
        sombra = fuente_titulo.render("NIVELES", True, (40, 25, 70))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 24))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 20))

        # Botón "PIÑAS FRÁGILES x2" (gris si está en cooldown)
        hover_p = boton_plataformas_rect.collidepoint(mouse_pos) and not bloqueado
        if bloqueado:
            color_p = (45, 45, 55)
            color_borde = (110, 110, 120)
            color_titulo = (160, 160, 175)
        else:
            color_p = (90, 90, 110) if hover_p else (65, 65, 85)
            color_borde = (200, 200, 220)
            color_titulo = (240, 240, 250)
        pygame.draw.rect(screen, color_p, boton_plataformas_rect, border_radius=14)
        pygame.draw.rect(screen, color_borde, boton_plataformas_rect, width=3, border_radius=14)
        nombre = fuente_btn_titulo.render("PIÑAS FRÁGILES  x2", True, color_titulo)
        screen.blit(nombre, nombre.get_rect(center=(boton_plataformas_rect.centerx,
                                                    boton_plataformas_rect.top + 35)))
        if bloqueado:
            mins = int(cd) // 60
            secs = int(cd) % 60
            sub_txt = f"en cooldown — esperá {mins:02d}:{secs:02d}"
            hint_txt = "doble monedas - enemigos desde 500m"
        else:
            sub_txt = "doble monedas - sin lucky blocks"
            hint_txt = "enemigos desde 500m - ENTER / P / click"
        sub = fuente_chica.render(sub_txt, True, (220, 220, 235) if not bloqueado else (200, 170, 170))
        screen.blit(sub, sub.get_rect(center=(boton_plataformas_rect.centerx,
                                              boton_plataformas_rect.top + 70)))
        hint = fuente_chica.render(hint_txt, True, (200, 200, 220))
        screen.blit(hint, hint.get_rect(center=(boton_plataformas_rect.centerx,
                                                boton_plataformas_rect.top + 95)))

        # Botón BOSS FIGHT
        hover_b = boton_boss_rect.collidepoint(mouse_pos) and not bloqueado_boss
        if bloqueado_boss:
            color_b = (45, 30, 35)
            color_borde_b = (110, 90, 95)
            color_titulo_b = (180, 140, 145)
        else:
            color_b = (130, 30, 50) if hover_b else (95, 20, 35)
            color_borde_b = (255, 200, 200)
            color_titulo_b = (255, 230, 200)
        pygame.draw.rect(screen, color_b, boton_boss_rect, border_radius=14)
        pygame.draw.rect(screen, color_borde_b, boton_boss_rect, width=3, border_radius=14)
        nombre_b = fuente_btn_titulo.render("BOSS FIGHT", True, color_titulo_b)
        screen.blit(nombre_b, nombre_b.get_rect(center=(boton_boss_rect.centerx,
                                                        boton_boss_rect.top + 35)))
        if bloqueado_boss:
            mins_b = int(cd_boss) // 60
            secs_b = int(cd_boss) % 60
            sub_b_txt = f"en cooldown — esperá {mins_b:02d}:{secs_b:02d}"
        else:
            sub_b_txt = "3 hits - cada 5s te dan +2 balas - apuntás con el mouse"
        sub_b = fuente_chica.render(sub_b_txt, True,
                                    (255, 220, 220) if bloqueado_boss else (255, 230, 200))
        screen.blit(sub_b, sub_b.get_rect(center=(boton_boss_rect.centerx,
                                                  boton_boss_rect.top + 70)))
        if save.get("boss_skin_unlocked", False):
            hint_b_txt = "recompensa: +100 monedas - B / click"
        else:
            hint_b_txt = "1ra victoria: skin nueva - B / click"
        hint_b = fuente_chica.render(hint_b_txt, True, (255, 220, 200))
        screen.blit(hint_b, hint_b.get_rect(center=(boton_boss_rect.centerx,
                                                    boton_boss_rect.top + 95)))

        # Botón MINIJUEGOS (sub-apartado)
        hover_m = boton_minijuegos_rect.collidepoint(mouse_pos)
        color_m = (60, 80, 120) if hover_m else (40, 55, 90)
        pygame.draw.rect(screen, color_m, boton_minijuegos_rect, border_radius=12)
        pygame.draw.rect(screen, (200, 220, 255), boton_minijuegos_rect, width=2, border_radius=12)
        mini_txt = fuente.render("MINIJUEGOS  (M)", True, (220, 235, 255))
        screen.blit(mini_txt, mini_txt.get_rect(center=boton_minijuegos_rect.center))

        # Botón VOLVER
        hover_v = boton_volver_rect.collidepoint(mouse_pos)
        color_v = (60, 50, 80) if hover_v else (40, 30, 60)
        pygame.draw.rect(screen, color_v, boton_volver_rect, border_radius=10)
        pygame.draw.rect(screen, (200, 180, 255), boton_volver_rect, width=2, border_radius=10)
        volver_txt = fuente.render("VOLVER", True, (230, 220, 255))
        screen.blit(volver_txt, volver_txt.get_rect(center=boton_volver_rect.center))

        pygame.display.flip()
        clock.tick(FPS)


def pantalla_instrucciones(screen, clock, fondo, fuente_titulo, fuente):
    """Apartado con explicación de cómo se juega."""
    fuente_h = pygame.font.SysFont("arial", 22, bold=True)         # subtítulos
    fuente_b = pygame.font.SysFont("arial", 17, bold=True)         # cuerpo

    # Contenido en dos columnas
    columnas = [
        # Columna izquierda
        [
            ("CÓMO JUGAR", [
                "←/→ ó A/D    moverte",
                "ESPACIO       empezar / reiniciar",
                "ESC           salir",
                "Saltás solo: aterrizá en piñas para",
                "no caer al vacío.",
            ]),
            ("PIÑAS", [
                "Normal:    rebote estándar",
                "Dorada:    mega-rebote, +50 pts",
                "Frágil:    se rompe (móvil = 2 vidas)",
                "Espinas:   ¡te mata si la pisás!",
                "Resorte:   super-rebote, +100 pts",
                "Multicolor: ULTRA-rebote, +200 pts",
            ]),
            ("ENEMIGOS", [
                "Aparecen desde 1000 m.",
                "Disparan balas que te matan.",
            ]),
        ],
        # Columna derecha
        [
            ("MONEDAS Y ALTITUD", [
                "+1 moneda cada 50 m.",
                "Fondo cambia: bosque → nubes (500 m)",
                "             → estrellas (2500 m).",
            ]),
            ("LUCKY BLOCK", [
                "Cubo amarillo cada 100 m.",
                "Tocalo: random entre",
                "+10 monedas o un super salto.",
            ]),
            ("TIENDA  (T)", [
                "Jetpack:     10 mon, 1 uso, ↓",
                "Pistola:     100 mon, +2 balas, ↑",
                "Doble salto: 100 mon, +1 salto, ESPACIO",
                "Escudo: 50 mon, 10s anti-daño, E",
                "Cartel base: 100 mon (toca pasto)",
                "Carteles extra: 100 c/u",
            ]),
            ("CARTELES  (C)", [
                "Asigná un cartel a cada causa",
                "de muerte (pinchazo, caída, bala).",
            ]),
        ],
    ]

    boton_volver_rect = pygame.Rect(20, ALTO - 55, 130, 40)

    while True:
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if boton_volver_rect.collidepoint(ev.pos):
                    return

        # ---------- Render ----------
        screen.blit(fondo, (0, 0))
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))

        # Título
        titulo = fuente_titulo.render("INFO", True, (200, 255, 220))
        sombra = fuente_titulo.render("INFO", True, (20, 60, 35))
        screen.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 4, 24))
        screen.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 20))

        # Render columnas
        col_w = ANCHO // 2 - 30
        col_x = [25, ANCHO // 2 + 5]
        for col_idx, secciones in enumerate(columnas):
            x = col_x[col_idx]
            y = 90
            for heading, lines in secciones:
                # Subtítulo
                h_txt = fuente_h.render(heading, True, (255, 220, 130))
                screen.blit(h_txt, (x, y))
                y += 28
                # Líneas
                for ln in lines:
                    line_txt = fuente_b.render(ln, True, (230, 230, 230))
                    screen.blit(line_txt, (x + 6, y))
                    y += 22
                y += 10  # espacio entre secciones

        # Botón volver
        hover_back = boton_volver_rect.collidepoint(mouse_pos)
        color_back = (90, 90, 90) if hover_back else (60, 60, 60)
        pygame.draw.rect(screen, color_back, boton_volver_rect, border_radius=10)
        pygame.draw.rect(screen, (220, 220, 220), boton_volver_rect,
                         width=2, border_radius=10)
        back_txt = fuente.render("◄ Volver", True, (240, 240, 240))
        screen.blit(back_txt, back_txt.get_rect(center=boton_volver_rect.center))

        pygame.display.flip()
        clock.tick(FPS)


def jugar(screen, clock, enano_sprite, save, sprite_moneda, fondos, sprites_pinias, sprite_jetpack,
          sprite_enemigo, sprite_lucky_block, sprite_pistola,
          sprites_fondo_disponibles, sprite_nube,
          fuente_titulo, fuente, modo=None):
    """Loop principal de juego."""
    # ----- Config del modo (None = modo normal infinito) -----
    modo = modo or {}
    monedas_mult       = modo.get("monedas_mult", 1)
    sin_lucky          = modo.get("sin_lucky", False)
    altura_primer_enem = modo.get("altura_primer_enemigo", ALTURA_PRIMER_ENEMIGO)
    tipo_forzado       = modo.get("tipo_forzado", None)  # str (ej "fragil") fuerza el tipo + estática
    sprites_pinias = modo.get("sprites_pinias_override", sprites_pinias)

    # Crear enano
    enano = Enano(enano_sprite, ANCHO // 2, ALTO - 150)

    # Crear piñas iniciales
    pinias = []
    jetpacks = []
    # Piña inicial bajo el enano: siempre normal, incluso en modos con tipo_forzado
    pinias.append(Pinia(sprites_pinias, ANCHO // 2, ALTO - 80, tipo="normal"))
    # Generar piñas hacia arriba — la primer plataforma anclada en el centro
    y = ALTO - 80
    x_prev = ANCHO // 2
    tipo_prev = "normal"
    ultimo_fue_espinas = False  # tracking literal del último nivel para no encadenar espinas
    # Histórico de las últimas dos piñas de la "cadena" (la que pisa el jugador)
    # como (tipo, movil), para evitar el patrón móvil → frágil estática → móvil.
    pin_prev = ("normal", False)
    pin_prev_prev = None
    while y > -2000:
        y -= random.randint(70, 110)
        # Las primeras pantallas no tienen espinas/resortes (zona segura de arranque)
        habilitar_peligros = y < ALTO - 600
        tipo = elegir_tipo_pinia(habilitar_peligros, tipo_anterior=tipo_prev,
                                 ultimo_fue_espinas=ultimo_fue_espinas)
        movil = tipo in ("normal", "fragil") and random.random() < 0.22 and y < ALTO - 400
        movil = evitar_patron_movil(tipo, movil, pin_prev, pin_prev_prev)
        if tipo_forzado:
            tipo = tipo_forzado; movil = False
        # Tras una espinas: fuerza la siguiente a estática y aprieta el alcance,
        # así desde la buddy llegás siempre (sin que el drift de una piña móvil
        # la saque fuera de rango).
        if ultimo_fue_espinas:
            movil = False
        alcance_actual = ALCANCE_TRAS_ESPINAS if ultimo_fue_espinas else ALCANCE_HORIZONTAL
        nuevas, x_prev = spawnear_pinias(sprites_pinias, x_prev, y, tipo, movil,
                                         alcance=alcance_actual)
        pinias.extend(nuevas)
        # Jetpacks solo después de la zona segura inicial
        if y < ALTO - 600:
            for p in nuevas:
                maybe_spawn_jetpack(p, sprite_jetpack, jetpacks)
        # Para el "tipo anterior": si fue espinas, el buddy es normal (lo que pisa el jugador)
        tipo_prev = "normal" if tipo == "espinas" else tipo
        ultimo_fue_espinas = (tipo == "espinas")
        pin_prev_prev = pin_prev
        pin_prev = ("normal", False) if tipo == "espinas" else (tipo, movil)

    # Nubes decorativas
    nubes = []
    for _ in range(6):
        nubes.append([
            random.randint(0, ANCHO),
            random.randint(-2000, ALTO - 200),
            random.uniform(0.3, 0.8),  # parallax factor
        ])

    cam_y = 0  # cuánto subió la cámara (negativo = más alto)
    score = 0
    max_altura = enano.rect.y
    particulas = []
    enemigos = []
    balas = []
    proximo_enemigo_y = altura_primer_enem    # Y donde spawneará el próximo enemigo
    lucky_blocks = []
    proximo_lucky_y = ALTURA_PRIMER_LUCKY      # Y donde spawneará el próximo lucky block
    enanitos_fondo = []
    proximo_spawn_fondo_ms = 0  # cuándo spawneamos el próximo enanito en el fondo
    game_over = False
    causa_muerte = None  # "muerto" (espinas/bala) o "caido" (cae al vacío)
    nuevo_record = False
    record_persistido = False
    flash_dorada = 0
    # Combo: sube con piñas especiales (dorada/resorte/multicolor) consecutivas.
    # Resetea al pisar normal/fragil. Multiplica el bonus de la piña especial.
    combo_count = 0
    combo_pulso_t = 0  # frames extra para resaltar el combo recién subido
    highscore = save["highscore"]

    # ----- Monedas ganadas en esta partida -----
    coins_partida = 0
    proximo_coin_metros = METROS_POR_MONEDA  # próximo umbral (50, 100, 150, ...)

    # ----- Botón jetpack en HUD (top-right) -----
    # Solo visible si el jugador lo compró en la tienda. Un único uso por partida.
    jetpack_disponible = bool(save["items"]["jetpack"])
    jetpack_usado = False
    jetpack_icono = pygame.transform.scale2x(sprite_jetpack)
    pistola_icono = pygame.transform.scale2x(sprite_pistola)
    doble_salto_icono = crear_sprite_doble_salto(70, 90)
    escudo_icono = crear_sprite_escudo(70, 90)
    # Apilamos los íconos del HUD top-right de arriba hacia abajo, según los items
    # que tenías al iniciar la partida (snapshot — los slots no se reposicionan
    # cuando consumís uno).
    slot_y = 20
    if jetpack_disponible:
        boton_jetpack_rect = jetpack_icono.get_rect(topright=(ANCHO - 20, slot_y))
        slot_y = boton_jetpack_rect.bottom + 10
    else:
        boton_jetpack_rect = pygame.Rect(0, 0, 0, 0)
    if save["items"]["pistola_balas"] > 0:
        boton_pistola_rect = pistola_icono.get_rect(topright=(ANCHO - 20, slot_y))
        slot_y = boton_pistola_rect.bottom + 10
    else:
        boton_pistola_rect = pygame.Rect(0, 0, 0, 0)
    if save["items"]["doble_saltos"] > 0:
        boton_doble_salto_rect = doble_salto_icono.get_rect(topright=(ANCHO - 20, slot_y))
        slot_y = boton_doble_salto_rect.bottom + 10
    else:
        boton_doble_salto_rect = pygame.Rect(0, 0, 0, 0)
    if save["items"]["escudos"] > 0:
        boton_escudo_rect = escudo_icono.get_rect(topright=(ANCHO - 20, slot_y))
    else:
        boton_escudo_rect = pygame.Rect(0, 0, 0, 0)
    # Estado del escudo activo (timer-based)
    escudo_fin_ms = 0  # 0 = inactivo; sino, timestamp pygame.time.get_ticks() de fin
    # Estado del buff x2 (lucky block, 10% chance)
    x2_fin_ms = 0
    # Lista de balas que disparó el jugador.
    balas_jugador = []

    def activar_doble_salto():
        """Da un salto extra mid-air (consumible)."""
        nonlocal score, flash_dorada
        if game_over or save["items"]["doble_saltos"] <= 0:
            return
        enano.saltar(FUERZA_SALTO)
        save["items"]["doble_saltos"] -= 1
        guardar_save(save)
        score += 5
        flash_dorada = max(flash_dorada, 12)
        for _ in range(20):
            color = random.choice([(120, 240, 130), (200, 255, 180), (60, 180, 80)])
            particulas.append(Particula(
                enano.rect.centerx, enano.rect.bottom, color
            ))

    def disparar_pistola():
        """Dispara una bala que apunta al enano enemigo más cercano. Si no hay
        ningún enemigo activo, la bala sale recta hacia arriba."""
        if game_over:
            return
        if save["items"]["pistola_balas"] <= 0:
            return
        # Buscar el enemigo activo más cercano al jugador.
        enemigos_activos = [e for e in enemigos if e.activo]
        ox = enano.rect.centerx
        oy = enano.rect.top - 4
        if enemigos_activos:
            target = min(
                enemigos_activos,
                key=lambda e: math.hypot(
                    e.rect.centerx - enano.rect.centerx,
                    e.rect.centery - enano.rect.centery,
                ),
            )
            dx = target.rect.centerx - ox
            dy = target.rect.centery - oy
            dist = max(1.0, math.hypot(dx, dy))
            vx = dx / dist * VELOCIDAD_BALA_JUGADOR
            vy = dy / dist * VELOCIDAD_BALA_JUGADOR
        else:
            vx, vy = 0.0, -VELOCIDAD_BALA_JUGADOR
        balas_jugador.append(BalaJugador(ox, oy, vx, vy))
        save["items"]["pistola_balas"] -= 1
        guardar_save(save)
        # Humareda en el cañón
        for _ in range(8):
            particulas.append(Particula(
                ox, oy,
                random.choice([(220, 220, 220), (180, 180, 180), (255, 240, 200)])
            ))

    def activar_escudo():
        """Activa el escudo: 10s de inmunidad a balas y espinas. Consume 1 carga."""
        nonlocal escudo_fin_ms, flash_dorada
        if game_over or save["items"]["escudos"] <= 0:
            return
        # Si ya está activo, no permitimos re-activar (evita desperdiciar cargas)
        if pygame.time.get_ticks() < escudo_fin_ms:
            return
        save["items"]["escudos"] -= 1
        escudo_fin_ms = pygame.time.get_ticks() + ESCUDO_DURACION_MS
        guardar_save(save)
        flash_dorada = max(flash_dorada, 20)
        for _ in range(30):
            color = random.choice([(140, 200, 255), (200, 230, 255), (60, 130, 220)])
            particulas.append(Particula(
                enano.rect.centerx, enano.rect.centery, color
            ))

    def escudo_activo():
        return pygame.time.get_ticks() < escudo_fin_ms

    def x2_activo():
        return pygame.time.get_ticks() < x2_fin_ms

    def x2_mult():
        return 2 if x2_activo() else 1

    def activar_jetpack_comprado():
        """Lanza al enano usando el jetpack comprado en la tienda.
        Es de un único uso TOTAL: al consumirlo se quita del save y hay que
        volver a comprarlo en la tienda."""
        nonlocal jetpack_usado, score, flash_dorada
        if not jetpack_disponible or jetpack_usado or game_over:
            return
        enano.saltar(FUERZA_JETPACK)
        jetpack_usado = True
        save["items"]["jetpack"] = False
        guardar_save(save)
        score += 30
        flash_dorada = 35
        for _ in range(50):
            color = random.choice([
                (255, 150, 0), (255, 220, 80),
                (255, 80, 50), (255, 240, 200),
            ])
            particulas.append(Particula(
                enano.rect.centerx, enano.rect.bottom, color
            ))

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    return "salir"
                if game_over and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                    return "menu"
                # ↓ durante el juego: activa el jetpack comprado
                if not game_over and ev.key == pygame.K_DOWN:
                    activar_jetpack_comprado()
                # ↑ durante el juego: dispara la pistola comprada
                if not game_over and ev.key == pygame.K_UP:
                    disparar_pistola()
                # ESPACIO durante el juego: doble salto
                if not game_over and ev.key == pygame.K_SPACE:
                    activar_doble_salto()
                # E durante el juego: activar escudo
                if not game_over and ev.key == pygame.K_e:
                    activar_escudo()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not game_over:
                if boton_jetpack_rect.collidepoint(ev.pos):
                    activar_jetpack_comprado()
                elif boton_pistola_rect.collidepoint(ev.pos):
                    disparar_pistola()
                elif boton_doble_salto_rect.collidepoint(ev.pos):
                    activar_doble_salto()
                elif boton_escudo_rect.collidepoint(ev.pos):
                    activar_escudo()

        teclas = pygame.key.get_pressed()

        if not game_over:
            enano.update(teclas, vel_mult=2.0 if x2_activo() else 1.0)

            # Colisiones con piñas (solo cayendo)
            if enano.vy > 0:
                for p in pinias:
                    if not p.activa:
                        continue
                    pies = enano.rect.bottom
                    pies_prev = pies - int(enano.vy)
                    if (pies >= p.rect.top and pies_prev <= p.rect.top + 5 and
                            p.rect.left - 5 < enano.rect.centerx < p.rect.right + 5):
                        if p.tipo == "espinas":
                            if escudo_activo():
                                # Escudo absorbe el pinchazo: rebote normal y chispas azules
                                enano.saltar(FUERZA_SALTO)
                                for _ in range(20):
                                    particulas.append(Particula(
                                        enano.rect.centerx, enano.rect.bottom,
                                        random.choice([(140, 200, 255), (200, 230, 255)])
                                    ))
                            else:
                                # Pinchazo: el enano sale despedido hacia arriba pero se muere igual
                                enano.vy = -8
                                for _ in range(25):
                                    particulas.append(Particula(
                                        enano.rect.centerx, enano.rect.bottom,
                                        (220, 40, 40)
                                    ))
                                game_over = True
                                causa_muerte = "espinas"
                        elif p.tipo == "multicolor":
                            enano.saltar(FUERZA_SALTO_MULTICOLOR)
                            combo_count += 1
                            combo_pulso_t = 30
                            score += 200 * combo_count
                            flash_dorada = 45
                            # Partículas en arcoíris (más con combo alto)
                            for _ in range(60 + combo_count * 10):
                                color = (
                                    random.randint(150, 255),
                                    random.randint(150, 255),
                                    random.randint(150, 255),
                                )
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom, color
                                ))
                            # Se gasta como la dorada → se vuelve normal
                            p.tipo = "normal"
                            p.sprite = sprites_pinias["normal"]
                        elif p.tipo == "resorte":
                            enano.saltar(FUERZA_SALTO_RESORTE)
                            combo_count += 1
                            combo_pulso_t = 30
                            score += 100 * combo_count
                            flash_dorada = 30
                            for _ in range(30 + combo_count * 5):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (220, 220, 240)
                                ))
                        elif p.tipo == "dorada":
                            enano.saltar(FUERZA_SALTO_DORADA)
                            combo_count += 1
                            combo_pulso_t = 30
                            score += 50 * combo_count
                            flash_dorada = 20
                            for _ in range(20 + combo_count * 4):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (255, 220, 80)
                                ))
                            # Apagar dorada → queda como normal reutilizable
                            p.tipo = "normal"
                            p.sprite = sprites_pinias["normal"]
                        elif p.tipo == "fragil":
                            enano.saltar()
                            combo_count = 0  # frágil corta el combo
                            p.vidas -= 1
                            # Más partículas en el segundo (y último) pisotón
                            cant = 25 if p.vidas <= 0 else 10
                            for _ in range(cant):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (140, 140, 145)
                                ))
                            if p.vidas <= 0:
                                p.activa = False  # se rompe definitivamente
                        else:  # normal
                            enano.saltar()
                            combo_count = 0  # piña normal corta el combo
                            for _ in range(6):
                                particulas.append(Particula(
                                    enano.rect.centerx, enano.rect.bottom,
                                    (160, 110, 70)
                                ))
                        break

            # Mover piñas móviles
            for p in pinias:
                p.update()
            # Reanclar jetpacks (por si su piña se mueve)
            for j in jetpacks:
                j.update()
            # Bobbing de lucky blocks
            for lb in lucky_blocks:
                lb.update()

            # Colisión con jetpacks (cualquier dirección, es un pickup)
            for j in jetpacks:
                if j.activo and j.rect.colliderect(enano.rect):
                    enano.saltar(FUERZA_JETPACK)
                    score += 30
                    flash_dorada = 35
                    for _ in range(50):
                        color = random.choice([
                            (255, 150, 0), (255, 220, 80), (255, 80, 50), (255, 240, 200)
                        ])
                        particulas.append(Particula(
                            enano.rect.centerx, enano.rect.bottom, color
                        ))
                    j.activo = False
                    break

            # Colisión con lucky blocks (cualquier dirección)
            for lb in lucky_blocks:
                if not lb.activo or not lb.rect.colliderect(enano.rect):
                    continue
                # Recompensa al azar: 10% x2-todo, 45% super salto, 45% monedas
                r = random.random()
                if r < X2_PROB:
                    # Si ya está activo, lo extiende (no lo recorta)
                    nuevo_fin = pygame.time.get_ticks() + X2_DURACION_MS
                    x2_fin_ms = max(x2_fin_ms, nuevo_fin)
                    score += 100
                    extra_particles = 60
                    extra_colors = [
                        (255, 80, 200), (180, 100, 255),
                        (120, 220, 255), (255, 230, 120),
                    ]
                elif r < X2_PROB + (1.0 - X2_PROB) / 2:
                    enano.saltar(FUERZA_LUCKY_SALTO)
                    score += 50
                    extra_particles = 0
                    extra_colors = []
                else:
                    coins_partida += LUCKY_MONEDAS * x2_mult()
                    score += 25
                    extra_particles = 0
                    extra_colors = []
                flash_dorada = 30
                for _ in range(40):
                    color = random.choice([
                        (255, 220, 60), (255, 180, 40),
                        (255, 240, 130), (255, 255, 200),
                    ])
                    particulas.append(Particula(
                        enano.rect.centerx, enano.rect.centery, color
                    ))
                # Partículas extra para el x2 (efecto más vistoso)
                for _ in range(extra_particles):
                    particulas.append(Particula(
                        enano.rect.centerx, enano.rect.centery,
                        random.choice(extra_colors)
                    ))
                lb.activo = False
                break

            # Cámara: si el enano sube por arriba del 40% de pantalla, scrollea
            limite_cam = ALTO * 0.4 + cam_y
            if enano.rect.y < limite_cam:
                delta = limite_cam - enano.rect.y
                cam_y -= delta

            # Score basado en altura máxima alcanzada (x2 si buff activo)
            if enano.rect.y < max_altura:
                score += int((max_altura - enano.rect.y) // 5) * x2_mult()
                max_altura = enano.rect.y

            # Monedas: una por cada METROS_POR_MONEDA alcanzado (x2 si buff activo).
            # Si saltamos varios umbrales en un frame (jetpack), damos todas las que toquen.
            altura_actual_m = max(0, -max_altura // 10)
            while altura_actual_m >= proximo_coin_metros:
                coins_partida += x2_mult() * monedas_mult
                proximo_coin_metros += METROS_POR_MONEDA

            # Generar más piñas arriba si hace falta
            pinia_top = min(pinias, key=lambda p: p.rect.y)
            top_y = pinia_top.rect.y
            x_prev = pinia_top.rect.centerx
            # Si la piña más alta es espinas, el "tipo previo" relevante es la buddy (normal).
            tipo_prev = "normal" if pinia_top.tipo == "espinas" else pinia_top.tipo
            ultimo_fue_espinas = (pinia_top.tipo == "espinas")
            while top_y > cam_y - 500:
                top_y -= random.randint(70, 110)
                # En la generación continua siempre habilitamos peligros: el jugador ya está jugando
                tipo = elegir_tipo_pinia(habilitar_peligros=True, tipo_anterior=tipo_prev,
                                         ultimo_fue_espinas=ultimo_fue_espinas)
                movil = tipo in ("normal", "fragil") and random.random() < 0.28
                movil = evitar_patron_movil(tipo, movil, pin_prev, pin_prev_prev)
                if tipo_forzado:
                    tipo = tipo_forzado; movil = False
                # Tras una espinas: fuerza la siguiente a estática y apreta el alcance,
                # así desde la buddy llegás siempre.
                if ultimo_fue_espinas:
                    movil = False
                alcance_actual = ALCANCE_TRAS_ESPINAS if ultimo_fue_espinas else ALCANCE_HORIZONTAL
                nuevas, x_prev = spawnear_pinias(sprites_pinias, x_prev, top_y, tipo, movil,
                                                 alcance=alcance_actual)
                pinias.extend(nuevas)
                for p in nuevas:
                    maybe_spawn_jetpack(p, sprite_jetpack, jetpacks)
                tipo_prev = "normal" if tipo == "espinas" else tipo
                ultimo_fue_espinas = (tipo == "espinas")
                pin_prev_prev = pin_prev
                pin_prev = ("normal", False) if tipo == "espinas" else (tipo, movil)
                # Spawn de enemigo cada vez que cruzamos un milestone (1000m, 1200m, ...)
                while top_y <= proximo_enemigo_y:
                    x_enemigo = random.randint(80, ANCHO - 80)
                    enemigos.append(Enemigo(sprite_enemigo, x_enemigo, proximo_enemigo_y))
                    proximo_enemigo_y -= GAP_ENTRE_ENEMIGOS
                # Spawn de lucky blocks cada 100m (omitido en modos sin lucky)
                if not sin_lucky:
                    while top_y <= proximo_lucky_y:
                        x_lucky = random.randint(60, ANCHO - 60)
                        lucky_blocks.append(LuckyBlock(sprite_lucky_block,
                                                       x_lucky, proximo_lucky_y))
                        proximo_lucky_y -= GAP_ENTRE_LUCKY

            # Limpiar piñas viejas (muy abajo) o frágiles ya rotas
            pinias = [p for p in pinias
                      if p.rect.y < cam_y + ALTO + 200 and p.activa]
            # Limpiar jetpacks ya consumidos o cuya piña salió de pantalla
            jetpacks = [j for j in jetpacks
                        if j.activo and j.pinia.rect.y < cam_y + ALTO + 200]
            # Limpiar lucky blocks consumidos o que salieron por abajo
            lucky_blocks = [lb for lb in lucky_blocks
                            if lb.activo and lb.rect.y < cam_y + ALTO + 200]
            # Limpiar enemigos que salieron por abajo
            enemigos = [e for e in enemigos if e.rect.y < cam_y + ALTO + 300]

            # Update enemigos (tick de disparo)
            ms_actual = pygame.time.get_ticks()
            for e in enemigos:
                e.update(ms_actual, enano, balas, cam_y)

            # Update balas y colisión con enano
            for b in balas:
                b.update()
                if b.activa and b.rect.colliderect(enano.rect):
                    b.activa = False
                    if escudo_activo():
                        # Escudo desvía la bala: chispas azules, no muere
                        for _ in range(20):
                            particulas.append(Particula(
                                enano.rect.centerx, enano.rect.centery,
                                random.choice([(140, 200, 255), (200, 230, 255)])
                            ))
                    else:
                        for _ in range(25):
                            particulas.append(Particula(
                                enano.rect.centerx, enano.rect.centery,
                                (255, 80, 80)
                            ))
                        game_over = True
                        causa_muerte = "muerto"
            # Limpiar balas inactivas o muy fuera de pantalla
            balas = [b for b in balas
                     if b.activa
                     and -200 < b.rect.x < ANCHO + 200
                     and cam_y - 400 < b.rect.y < cam_y + ALTO + 400]

            # Update balas del jugador y colisión con enemigos
            for bj in balas_jugador:
                bj.update()
                if not bj.activa:
                    continue
                for e in enemigos:
                    if not e.activo:
                        continue
                    if bj.rect.colliderect(e.rect):
                        bj.activa = False
                        e.activo = False
                        score += 100  # bonus por matar al enemigo
                        flash_dorada = max(flash_dorada, 25)
                        for _ in range(35):
                            color = random.choice([
                                (220, 40, 40), (255, 100, 100),
                                (180, 30, 30), (255, 220, 80),
                            ])
                            particulas.append(Particula(
                                e.rect.centerx, e.rect.centery, color
                            ))
                        break
            # Limpiar balas del jugador (consumidas o salidas de pantalla)
            balas_jugador = [bj for bj in balas_jugador
                             if bj.activa
                             and -200 < bj.rect.x < ANCHO + 200
                             and cam_y - 400 < bj.rect.y < cam_y + ALTO + 400]
            # Eliminar enemigos que mataste con la pistola
            enemigos = [e for e in enemigos if e.activo]

            # Game over si cae fuera de pantalla
            if enano.rect.y > cam_y + ALTO + 50:
                game_over = True
                causa_muerte = "caido"

        # Persistir highscore (en metros) + monedas una sola vez al morir
        if game_over and not record_persistido:
            record_persistido = True
            altura_partida = max(0, -max_altura // 10)
            if altura_partida > highscore:
                nuevo_record = True
                highscore = altura_partida
                save["highscore"] = highscore
            save["coins"] += coins_partida
            guardar_save(save)

        # Actualizar partículas
        for part in particulas:
            part.update()
        particulas = [p for p in particulas if p.vida > 0]

        # Tick del pulso del combo
        if combo_pulso_t > 0:
            combo_pulso_t -= 1

        # Enanitos de fondo: aparecen cuando te acercás a 1000m (entre 700m y 1200m)
        altura_actual_m = max(0, -max_altura // 10)
        if not game_over and 700 <= altura_actual_m <= 1200 and sprites_fondo_disponibles:
            ms_actual = pygame.time.get_ticks()
            if ms_actual >= proximo_spawn_fondo_ms:
                # Más cerca de 1000m → más frecuentes
                cercania = 1.0 - abs(altura_actual_m - 1000) / 300.0
                cercania = max(0.0, min(1.0, cercania))
                intervalo = int(2400 - cercania * 1500)  # 900ms a 1000m, 2400ms en bordes
                proximo_spawn_fondo_ms = ms_actual + random.randint(intervalo, intervalo + 600)
                direccion = random.choice([-1, 1])
                sprite_fondo = random.choice(sprites_fondo_disponibles)
                escala = random.uniform(0.35, 0.6)
                w_estimado = int(sprite_fondo.get_width() * escala)
                # Y aleatorio en la franja media del fondo
                y_fondo = random.randint(150, ALTO - 220)
                x_inicial = -w_estimado - 5 if direccion > 0 else ANCHO + 5
                enanitos_fondo.append(EnanitoFondo(
                    sprite_fondo, x_inicial, y_fondo, direccion, escala=escala
                ))
        # Update enanitos fondo
        for ef in enanitos_fondo:
            ef.update()
        enanitos_fondo = [ef for ef in enanitos_fondo if ef.activo]

        # ----------- Render -----------
        # Fondo con leve parallax. Cambia con la altitud:
        #   < 1000m  : bosque
        #   ~1000m   : crossfade bosque → nubes
        #   1000-5km : nubes
        #   ~5000m   : crossfade nubes → estrellas
        #   > 5000m  : estrellas
        altura_render_m = max(0, -max_altura // 10)
        bg_base, bg_overlay, bg_overlay_alpha = fondo_capas(altura_render_m, fondos)
        parallax_y = int(-cam_y * 0.15) % ALTO
        bg_base.set_alpha(255)
        screen.blit(bg_base, (0, parallax_y - ALTO))
        screen.blit(bg_base, (0, parallax_y))
        if bg_overlay is not None and bg_overlay_alpha > 0:
            bg_overlay.set_alpha(bg_overlay_alpha)
            screen.blit(bg_overlay, (0, parallax_y - ALTO))
            screen.blit(bg_overlay, (0, parallax_y))

        # Flash dorado
        if flash_dorada > 0:
            overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            overlay.fill((255, 220, 80, flash_dorada * 4))
            screen.blit(overlay, (0, 0))
            flash_dorada -= 1

        # Nubes con parallax
        for nube in nubes:
            ny_render = nube[1] - int(cam_y * nube[2])
            # Loop vertical
            ny_render = ((ny_render + 2000) % 2500) - 500
            screen.blit(sprite_nube, (nube[0], ny_render))

        # Enanitos de fondo (decoración cerca de los 1000m)
        for ef in enanitos_fondo:
            ef.draw(screen)

        # Piñas
        for p in pinias:
            # Solo dibujar las visibles
            if cam_y - 50 < p.rect.y < cam_y + ALTO + 50:
                p.draw(screen, cam_y)

        # Jetpacks (encima de las piñas)
        for j in jetpacks:
            if cam_y - 50 < j.rect.y < cam_y + ALTO + 50:
                j.draw(screen, cam_y)

        # Lucky blocks (flotando libres en la pantalla)
        for lb in lucky_blocks:
            if cam_y - 50 < lb.rect.y < cam_y + ALTO + 50:
                lb.draw(screen, cam_y)

        # Enemigos
        for e in enemigos:
            if cam_y - 50 < e.rect.y < cam_y + ALTO + 50:
                e.draw(screen, cam_y)

        # Balas
        for b in balas:
            b.draw(screen, cam_y)

        # Balas del jugador (las disparadas con la pistola)
        for bj in balas_jugador:
            bj.draw(screen, cam_y)

        # Partículas
        for part in particulas:
            part.draw(screen, cam_y)

        # Enano
        enano.draw(screen, cam_y)

        # Aura del escudo (encima del enano cuando está activo)
        if escudo_activo():
            ms = pygame.time.get_ticks()
            ms_restantes = max(0, escudo_fin_ms - ms)
            # Pulso suave + parpadeo final cuando quedan <2s
            base_alpha = 90
            if ms_restantes < 2000:
                # Parpadea más rápido al final
                base_alpha = int(50 + 60 * abs(math.sin(ms * 0.02)))
            else:
                base_alpha = int(70 + 30 * abs(math.sin(ms * 0.005)))
            r = max(enano.rect.width, enano.rect.height) // 2 + 14
            cx = enano.rect.centerx
            cy = enano.rect.centery - cam_y
            aura = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(aura, (140, 200, 255, base_alpha),
                               (r + 4, r + 4), r)
            pygame.draw.circle(aura, (200, 230, 255, min(255, base_alpha + 80)),
                               (r + 4, r + 4), r, width=3)
            screen.blit(aura, (cx - r - 4, cy - r - 4))

        # HUD: score
        score_text = fuente.render(f"Puntos: {score}", True, (255, 255, 255))
        sombra_score = fuente.render(f"Puntos: {score}", True, (0, 0, 0))
        screen.blit(sombra_score, (22, 22))
        screen.blit(score_text, (20, 20))

        altura_m = max(0, -max_altura // 10)
        alt_text = fuente.render(f"Altura: {altura_m} m", True, (255, 255, 255))
        sombra_alt = fuente.render(f"Altura: {altura_m} m", True, (0, 0, 0))
        screen.blit(sombra_alt, (22, 52))
        screen.blit(alt_text, (20, 50))

        # Monedas ganadas en esta partida (debajo de altura)
        screen.blit(sprite_moneda, (20, 84))
        coin_str = f"+{coins_partida}"
        coin_text = fuente.render(coin_str, True, (255, 230, 120))
        coin_sombra = fuente.render(coin_str, True, (0, 0, 0))
        screen.blit(coin_sombra, (52, 84))
        screen.blit(coin_text, (50, 82))

        # Badge del buff x2 (debajo de monedas) — pulsa fuerte
        if x2_activo():
            ms_now = pygame.time.get_ticks()
            segs = max(0, (x2_fin_ms - ms_now + 999) // 1000)
            pulso = abs(math.sin(ms_now * 0.012))
            color_x2 = (
                int(255),
                int(180 + 60 * pulso),
                int(80 + 100 * pulso),
            )
            x2_str = f"x2!  {segs}s"
            x2_text = fuente.render(x2_str, True, color_x2)
            x2_sombra = fuente.render(x2_str, True, (40, 10, 0))
            screen.blit(x2_sombra, (22, 116))
            screen.blit(x2_text, (20, 114))

        # HUD del combo (centrado arriba) — solo cuando combo >= 2
        if combo_count >= 2:
            # Pulso fuerte cuando recién subió, suave en idle
            if combo_pulso_t > 0:
                escala = 1.0 + 0.4 * (combo_pulso_t / 30.0)
            else:
                escala = 1.0 + 0.05 * abs(math.sin(pygame.time.get_ticks() * 0.008))
            color_combo = (
                255,
                int(220 - min(combo_count * 10, 100)),
                int(80 - min(combo_count * 8, 60)),
            )
            txt = fuente_titulo.render(f"COMBO x{combo_count}!", True, color_combo)
            sombra = fuente_titulo.render(f"COMBO x{combo_count}!", True, (40, 10, 0))
            if escala != 1.0:
                w, h = txt.get_size()
                txt = pygame.transform.smoothscale(
                    txt, (int(w * escala), int(h * escala)))
                sombra = pygame.transform.smoothscale(
                    sombra, (int(w * escala), int(h * escala)))
            x_combo = ANCHO // 2 - txt.get_width() // 2
            screen.blit(sombra, (x_combo + 3, 23))
            screen.blit(txt, (x_combo, 20))

        # Botón jetpack en HUD top-right (si fue comprado)
        if jetpack_disponible:
            if jetpack_usado:
                # Versión "gastada": gris semitransparente
                grayed = jetpack_icono.copy()
                gray_layer = pygame.Surface(grayed.get_size(), pygame.SRCALPHA)
                gray_layer.fill((40, 40, 40, 180))
                grayed.blit(gray_layer, (0, 0))
                screen.blit(grayed, boton_jetpack_rect)
            else:
                # Marco que pulsa suave para indicar que es clickeable
                pulso = abs(math.sin(pygame.time.get_ticks() * 0.005))
                marco = boton_jetpack_rect.inflate(8, 8)
                color_marco = (255, int(180 + 60 * pulso), int(40 + 60 * pulso))
                pygame.draw.rect(screen, color_marco, marco, width=3, border_radius=8)
                screen.blit(jetpack_icono, boton_jetpack_rect)

        # Botón pistola en HUD (debajo del jetpack si lo hay, sino arriba)
        balas_pistola = save["items"]["pistola_balas"]
        if balas_pistola > 0 and boton_pistola_rect.width > 0:
            pulso = abs(math.sin(pygame.time.get_ticks() * 0.005))
            marco = boton_pistola_rect.inflate(8, 8)
            color_marco = (255, int(180 + 60 * pulso), int(40 + 60 * pulso))
            pygame.draw.rect(screen, color_marco, marco, width=3, border_radius=8)
            screen.blit(pistola_icono, boton_pistola_rect)
            # Contador de balas a la izquierda del ícono
            contador = fuente.render(f"x{balas_pistola}", True, (255, 240, 180))
            sombra_c = fuente.render(f"x{balas_pistola}", True, (0, 0, 0))
            cy = boton_pistola_rect.centery - contador.get_height() // 2
            cx_text = boton_pistola_rect.left - contador.get_width() - 8
            screen.blit(sombra_c, (cx_text + 2, cy + 2))
            screen.blit(contador, (cx_text, cy))

        # Botón doble salto en HUD (debajo de pistola)
        saltos_extra = save["items"]["doble_saltos"]
        if saltos_extra > 0 and boton_doble_salto_rect.width > 0:
            pulso = abs(math.sin(pygame.time.get_ticks() * 0.005))
            marco = boton_doble_salto_rect.inflate(8, 8)
            color_marco = (int(120 + 80 * pulso), 230, int(120 + 80 * pulso))
            pygame.draw.rect(screen, color_marco, marco, width=3, border_radius=8)
            screen.blit(doble_salto_icono, boton_doble_salto_rect)
            # Contador a la izquierda
            contador = fuente.render(f"x{saltos_extra}", True, (180, 255, 180))
            sombra_c = fuente.render(f"x{saltos_extra}", True, (0, 0, 0))
            cy = boton_doble_salto_rect.centery - contador.get_height() // 2
            cx_text = boton_doble_salto_rect.left - contador.get_width() - 8
            screen.blit(sombra_c, (cx_text + 2, cy + 2))
            screen.blit(contador, (cx_text, cy))

        # Botón escudo en HUD (debajo de doble salto)
        escudos = save["items"]["escudos"]
        if boton_escudo_rect.width > 0 and (escudos > 0 or escudo_activo()):
            ms_now = pygame.time.get_ticks()
            if escudo_activo():
                # Marco celeste fijo + countdown
                marco = boton_escudo_rect.inflate(8, 8)
                pygame.draw.rect(screen, (140, 200, 255), marco,
                                 width=3, border_radius=8)
                screen.blit(escudo_icono, boton_escudo_rect)
                segs = max(0, (escudo_fin_ms - ms_now + 999) // 1000)
                contador_s = fuente.render(f"{segs}s", True, (200, 230, 255))
                sombra_s = fuente.render(f"{segs}s", True, (0, 0, 0))
                cy = boton_escudo_rect.centery - contador_s.get_height() // 2
                cx_text = boton_escudo_rect.left - contador_s.get_width() - 8
                screen.blit(sombra_s, (cx_text + 2, cy + 2))
                screen.blit(contador_s, (cx_text, cy))
            else:
                pulso = abs(math.sin(ms_now * 0.005))
                marco = boton_escudo_rect.inflate(8, 8)
                color_marco = (int(120 + 80 * pulso),
                               int(180 + 60 * pulso), 255)
                pygame.draw.rect(screen, color_marco, marco,
                                 width=3, border_radius=8)
                screen.blit(escudo_icono, boton_escudo_rect)
                contador = fuente.render(f"x{escudos}", True, (200, 230, 255))
                sombra_c = fuente.render(f"x{escudos}", True, (0, 0, 0))
                cy = boton_escudo_rect.centery - contador.get_height() // 2
                cx_text = boton_escudo_rect.left - contador.get_width() - 8
                screen.blit(sombra_c, (cx_text + 2, cy + 2))
                screen.blit(contador, (cx_text, cy))

        # Game over
        if game_over:
            overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))

            if causa_muerte == "caido":
                mensaje_go = "¡SE TE CAYÓ EL ENANO!"
            else:
                mensaje_go = "¡SE TE MURIÓ EL ENANO!"
            # Si tenés un cartel asignado a esta causa de muerte (y lo poseés),
            # el cartel reemplaza el clásico "¡SE TE MURIÓ EL ENANO!"
            idx_cartel = save["cartel_por_causa"].get(causa_muerte)
            cartel_disponible = (
                idx_cartel is not None
                and 0 <= idx_cartel < len(CARTELES_DISPONIBLES)
                and (
                    (idx_cartel == 0 and save["items"]["cartel_muerte"])
                    or (idx_cartel in save["items"]["carteles_extra"])
                )
            )
            if cartel_disponible:
                mensaje_cartel = CARTELES_DISPONIBLES[idx_cartel]
                cartel = crear_sprite_cartel(520, 130, fuente_titulo,
                                             texto=mensaje_cartel)
                bob = int(math.sin(pygame.time.get_ticks() * 0.004) * 3)
                screen.blit(cartel, (ANCHO // 2 - cartel.get_width() // 2,
                                     180 + bob))
            else:
                go_txt = fuente_titulo.render(mensaje_go, True, (255, 100, 100))
                screen.blit(go_txt, (ANCHO // 2 - go_txt.get_width() // 2, 200))

            score_final = fuente.render(f"Puntaje final: {score}", True, (255, 255, 255))
            screen.blit(score_final, (ANCHO // 2 - score_final.get_width() // 2, 290))

            altura_final = fuente.render(f"Altura máxima: {altura_m} m", True, (255, 255, 255))
            screen.blit(altura_final, (ANCHO // 2 - altura_final.get_width() // 2, 330))

            # Resumen de monedas ganadas en la partida
            if coins_partida > 0:
                coin_resumen = fuente.render(
                    f"+{coins_partida} monedas (total: {save['coins']})",
                    True, (255, 230, 120))
                screen.blit(sprite_moneda,
                            (ANCHO // 2 - coin_resumen.get_width() // 2 - 28, 397))
                screen.blit(coin_resumen,
                            (ANCHO // 2 - coin_resumen.get_width() // 2, 395))

            if nuevo_record:
                # Pulso suave para llamar la atención
                pulso = abs(math.sin(pygame.time.get_ticks() * 0.005))
                color_record = (255, int(200 + 55 * pulso), int(60 + 60 * pulso))
                rec_txt = fuente_titulo.render("¡NUEVO RÉCORD!", True, color_record)
                screen.blit(rec_txt, (ANCHO // 2 - rec_txt.get_width() // 2, 365))
            else:
                mejor_txt = fuente.render(f"★ Mejor: {highscore} m", True, (255, 220, 120))
                screen.blit(mejor_txt, (ANCHO // 2 - mejor_txt.get_width() // 2, 370))

            r1 = fuente.render("ESPACIO para volver al menú", True, (220, 220, 220))
            screen.blit(r1, (ANCHO // 2 - r1.get_width() // 2, 430))
            r2 = fuente.render("ESC para salir", True, (220, 220, 220))
            screen.blit(r2, (ANCHO // 2 - r2.get_width() // 2, 465))

        pygame.display.flip()
        clock.tick(FPS)


# -------------------- Main --------------------
def main():
    pygame.init()
    pygame.display.set_caption("Enanos Saltarines")
    screen = pygame.display.set_mode((ANCHO, ALTO))
    clock = pygame.time.Clock()

    # Cargar assets
    sprites_enanos = {
        "enano_clasico":  cargar_imagen("enano_clasico.png"),
        "enano_azul":     cargar_imagen("enano_azul.png"),
        "enano_verde":    cargar_imagen("enano_verde.png"),
        "enano_amarillo": cargar_imagen("enano_amarillo.png"),
        "enano_violeta":  cargar_imagen("enano_violeta.png"),
        "enano_blanco":   cargar_imagen("enano_blanco.png"),
        "enano_negro":    cargar_imagen("enano_negro.png"),
        # Skin secreta: solo aparece en el menú una vez derrotado el boss.
        "enano_boss":     crear_sprite_enano_boss(),
    }
    fondo = cargar_imagen("fondo.png", alpha=False)
    fondo_nubes = cargar_imagen("fondo_nubes.png", alpha=False)
    fondo_estrellas = cargar_imagen("fondo_estrellas.png", alpha=False)
    fondos = {
        "forest": fondo,
        "nubes": fondo_nubes,
        "estrellas": fondo_estrellas,
    }
    sprites_pinias = {
        "normal":     cargar_imagen("pinia.png"),
        "dorada":     cargar_imagen("pinia_dorada.png"),
        "fragil":     cargar_imagen("pinia_fragil.png"),
        "espinas":    cargar_imagen("pinia_espinas.png"),
        "resorte":    cargar_imagen("pinia_resorte.png"),
        "multicolor": cargar_imagen("pinia_multicolor.png"),
    }
    sprite_jetpack = cargar_imagen("jetpack.png")
    sprite_enemigo = cargar_imagen("enano_enemigo.png")
    sprite_lucky_block = cargar_imagen("lucky_block.png")
    sprite_pistola = cargar_imagen("pistola.png")
    sprite_nube = cargar_imagen("nube.png")
    sprite_moneda = crear_sprite_moneda()

    fuente_titulo = pygame.font.SysFont("arialblack,arial", 48, bold=True)
    fuente = pygame.font.SysFont("arial", 26, bold=True)

    save = cargar_save()

    # Loop entre menú, tienda y juego
    while True:
        accion, skin = menu_seleccion(
            screen, clock, sprites_enanos, save, sprite_moneda,
            fondo, fuente_titulo, fuente,
        )
        if accion == "tienda":
            tienda(screen, clock, save, sprite_moneda, sprite_jetpack, sprite_pistola,
                   fondo, fuente_titulo, fuente)
            continue
        if accion == "instrucciones":
            pantalla_instrucciones(screen, clock, fondo, fuente_titulo, fuente)
            continue
        if accion == "niveles":
            nivel_elegido = pantalla_niveles(screen, clock, save, fondo, fuente_titulo, fuente)
            if nivel_elegido == "plataformas":
                # Lanzar el juego en modo "piñas frágiles grises"
                sprites_fondo_disponibles = [
                    sprites_enanos[n] for n in sprites_enanos if n != skin
                ]
                # Piña frágil pero en gris (mismo sprite, tonalidad gris)
                sprite_fragil_gris = grisar_sprite(sprites_pinias["fragil"])
                sprites_pinias_modo = dict(sprites_pinias)
                sprites_pinias_modo["fragil"] = sprite_fragil_gris
                modo = {
                    "monedas_mult": 2,
                    "sin_lucky": True,
                    "altura_primer_enemigo": -5000,  # 500m × 10px/m
                    "tipo_forzado": "fragil",
                    "sprites_pinias_override": sprites_pinias_modo,
                }
                resultado = jugar(
                    screen, clock,
                    sprites_enanos[skin],
                    save, sprite_moneda,
                    fondos, sprites_pinias, sprite_jetpack, sprite_enemigo,
                    sprite_lucky_block, sprite_pistola, sprites_fondo_disponibles, sprite_nube,
                    fuente_titulo, fuente, modo=modo,
                )
                # Arrancar cooldown apenas termina el run
                save["nivel_plataformas_last_played"] = time.time()
                guardar_save(save)
                if resultado == "salir":
                    pygame.quit()
                    sys.exit()
            elif nivel_elegido == "boss":
                resultado = boss_fight(
                    screen, clock,
                    sprites_enanos[skin],
                    save, sprite_moneda,
                    sprites_pinias, sprite_enemigo,
                    fondo, fuente_titulo, fuente,
                )
                if resultado == "salir":
                    pygame.quit()
                    sys.exit()
            continue

        # accion == "jugar"
        # Para los enanitos de fondo: usar todas las skins disponibles excepto la del jugador
        sprites_fondo_disponibles = [
            sprites_enanos[n] for n in sprites_enanos if n != skin
        ]
        resultado = jugar(
            screen, clock,
            sprites_enanos[skin],
            save, sprite_moneda,
            fondos, sprites_pinias, sprite_jetpack, sprite_enemigo,
            sprite_lucky_block, sprite_pistola, sprites_fondo_disponibles, sprite_nube,
            fuente_titulo, fuente,
        )
        if resultado == "salir":
            pygame.quit()
            sys.exit()


if __name__ == "__main__":
    main()
