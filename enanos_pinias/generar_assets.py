"""
Generador de assets en pixel art para Enanos & Piñas.
Crea las skins de los enanos, las piñas y el fondo del bosque.
"""
from PIL import Image, ImageDraw, ImageFilter
import os
import random
import math

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# ---------- Paleta ----------
SKIN_TONES = {
    "marron_claro":     (200, 150, 110),
    "marron":           (160, 110, 75),
    "marron_oscuro":    (110, 75, 50),
    "rojizo":           (180, 100, 70),
    "negro":            (75, 55, 45),
}

GORRO_COLORES = [
    (200, 50, 50),    # rojo
    (50, 110, 200),   # azul
    (60, 160, 80),    # verde
    (220, 180, 40),   # amarillo
    (140, 70, 180),   # violeta
    (240, 240, 240),  # blanco
]

BARBA_COLORES = [
    (240, 240, 230),  # blanca
    (200, 200, 195),  # gris
    (130, 90, 50),    # marron
    (50, 40, 30),     # negra
]

BLACK = (30, 25, 25)
WHITE = (250, 245, 235)


# ---------- Helpers de pixel art ----------
def new_canvas(w, h, scale=1):
    """Crea un canvas RGBA transparente."""
    return Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))


def px(draw, x, y, color, scale=1):
    """Dibuja un 'pixel' (en realidad un cuadrado de tamaño scale)."""
    draw.rectangle([x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1], fill=color)


def fill_rect(draw, x1, y1, x2, y2, color, scale=1):
    draw.rectangle([x1 * scale, y1 * scale, (x2 + 1) * scale - 1, (y2 + 1) * scale - 1], fill=color)


# ---------- Generador de skin de enano ----------
def generar_enano(skin_color, gorro_color, barba_color, scale=6, ojos_color=BLACK):
    """
    Enano de 16x20 pixels, escalado.
    Estilo: cuerpo robusto, gorro puntiagudo, barba grande.
    """
    W, H = 16, 20
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    # Sombra de borde general (silueta)
    # ---- Cuerpo / túnica (parte baja) ----
    tunica = tuple(max(0, c - 30) for c in skin_color[:3])
    # Túnica
    fill_rect(d, 4, 13, 11, 18, tunica, scale)
    # Cinturón
    fill_rect(d, 4, 16, 11, 16, (60, 40, 25), scale)
    # Hebilla
    px(d, 7, 16, (220, 180, 60), scale)
    px(d, 8, 16, (220, 180, 60), scale)
    # Botas
    fill_rect(d, 4, 19, 6, 19, BLACK, scale)
    fill_rect(d, 9, 19, 11, 19, BLACK, scale)

    # ---- Brazos ----
    fill_rect(d, 2, 13, 3, 16, tunica, scale)  # brazo izq
    fill_rect(d, 12, 13, 13, 16, tunica, scale)  # brazo der
    # Manos (color piel)
    fill_rect(d, 2, 16, 3, 17, skin_color, scale)
    fill_rect(d, 12, 16, 13, 17, skin_color, scale)

    # ---- Cabeza ----
    # Cara base
    fill_rect(d, 5, 7, 10, 12, skin_color, scale)
    # Sombras laterales de cara
    sombra_piel = tuple(max(0, c - 25) for c in skin_color)
    px(d, 5, 12, sombra_piel, scale)
    px(d, 10, 12, sombra_piel, scale)

    # Nariz
    nariz = tuple(max(0, c - 20) for c in skin_color)
    px(d, 7, 9, nariz, scale)
    px(d, 8, 9, nariz, scale)
    px(d, 7, 10, nariz, scale)
    px(d, 8, 10, nariz, scale)

    # Ojos (apenas visibles arriba de la nariz, el gorro tapa)
    px(d, 6, 8, ojos_color, scale)
    px(d, 9, 8, ojos_color, scale)

    # Mejillas
    mejilla = (220, 130, 110)
    px(d, 5, 10, mejilla, scale)
    px(d, 10, 10, mejilla, scale)

    # ---- Barba (grandota, estilo gnomo) ----
    # Barba cubre desde abajo de la nariz hasta el cinturón
    # Forma trapezoidal + flequillos
    fill_rect(d, 4, 11, 11, 15, barba_color, scale)
    # Bordes redondeados de barba
    px(d, 4, 11, (0, 0, 0, 0), scale)
    px(d, 11, 11, (0, 0, 0, 0), scale)
    px(d, 3, 14, barba_color, scale)
    px(d, 12, 14, barba_color, scale)
    # Boca asomando
    fill_rect(d, 7, 11, 8, 11, (140, 60, 60), scale)
    # Highlights barba
    barba_light = tuple(min(255, c + 25) for c in barba_color[:3])
    px(d, 5, 12, barba_light, scale)
    px(d, 10, 12, barba_light, scale)
    px(d, 6, 14, barba_light, scale)
    px(d, 9, 14, barba_light, scale)

    # ---- Gorro puntiagudo ----
    # Capa principal
    fill_rect(d, 4, 5, 11, 7, gorro_color, scale)
    fill_rect(d, 5, 3, 10, 4, gorro_color, scale)
    fill_rect(d, 6, 1, 9, 2, gorro_color, scale)
    fill_rect(d, 7, 0, 8, 0, gorro_color, scale)
    # Sombra del gorro
    sombra_gorro = tuple(max(0, c - 40) for c in gorro_color)
    fill_rect(d, 4, 7, 11, 7, sombra_gorro, scale)
    px(d, 4, 6, sombra_gorro, scale)
    # Highlight gorro
    light_gorro = tuple(min(255, c + 35) for c in gorro_color)
    fill_rect(d, 5, 4, 5, 5, light_gorro, scale)
    px(d, 6, 2, light_gorro, scale)

    # Pompón en la punta
    px(d, 7, -1, WHITE, scale) if False else None  # fuera de canvas, omitir

    return img


# ---------- Generador de Pili (rubia, pelo largo) ----------
def generar_pili(scale=6):
    """
    Pili: enana rubia con pelo largo, sin barba ni gorro.
    16x20 como el resto de los enanos para que matchee con el resto del juego.
    """
    W, H = 16, 20
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    skin = SKIN_TONES["marron_claro"]
    sombra_piel = tuple(max(0, c - 25) for c in skin)
    rubio = (240, 210, 110)
    rubio_claro = (255, 235, 160)
    rubio_oscuro = (180, 140, 60)
    tunica = (180, 90, 130)            # túnica rosa/violeta
    tunica_oscura = (130, 60, 95)
    cinturon = (90, 50, 30)
    moño = (220, 80, 130)              # moñito en el pelo

    # ---- Túnica (parte baja) ----
    fill_rect(d, 4, 13, 11, 18, tunica, scale)
    fill_rect(d, 4, 18, 11, 18, tunica_oscura, scale)
    # Cinturón
    fill_rect(d, 4, 16, 11, 16, cinturon, scale)
    px(d, 7, 16, (220, 180, 60), scale)
    px(d, 8, 16, (220, 180, 60), scale)
    # Botas
    fill_rect(d, 4, 19, 6, 19, BLACK, scale)
    fill_rect(d, 9, 19, 11, 19, BLACK, scale)

    # ---- Brazos ----
    fill_rect(d, 2, 13, 3, 16, tunica, scale)
    fill_rect(d, 12, 13, 13, 16, tunica, scale)
    # Manos
    fill_rect(d, 2, 16, 3, 17, skin, scale)
    fill_rect(d, 12, 16, 13, 17, skin, scale)

    # ---- Pelo largo (cae por los costados hasta la cintura) ----
    # Mechones largos: van desde el tope de la cabeza hasta y=16-17
    fill_rect(d, 3, 6, 4, 17, rubio, scale)        # mechón izquierdo largo
    fill_rect(d, 11, 6, 12, 17, rubio, scale)      # mechón derecho largo
    # Highlights del pelo (verticales, lado claro)
    fill_rect(d, 3, 7, 3, 15, rubio_claro, scale)
    fill_rect(d, 11, 7, 11, 12, rubio_claro, scale)
    # Sombra interna del pelo
    px(d, 4, 16, rubio_oscuro, scale)
    px(d, 11, 16, rubio_oscuro, scale)
    # Puntas del pelo (curva suave hacia adentro)
    px(d, 4, 17, rubio_oscuro, scale)
    px(d, 11, 17, rubio_oscuro, scale)

    # ---- Cabeza ----
    fill_rect(d, 5, 7, 10, 12, skin, scale)
    px(d, 5, 12, sombra_piel, scale)
    px(d, 10, 12, sombra_piel, scale)

    # ---- Flequillo (tapa la frente) ----
    fill_rect(d, 4, 5, 11, 6, rubio, scale)
    fill_rect(d, 5, 4, 10, 4, rubio, scale)
    fill_rect(d, 6, 3, 9, 3, rubio, scale)
    # Pequeño copete arriba
    fill_rect(d, 7, 2, 8, 2, rubio_claro, scale)
    # Highlights del flequillo
    px(d, 5, 5, rubio_claro, scale)
    px(d, 6, 4, rubio_claro, scale)
    # Sombra del flequillo sobre la frente
    fill_rect(d, 5, 6, 10, 6, rubio_oscuro, scale)

    # ---- Ojos grandes (estilo dibujo, más expresivos que los enanos) ----
    # Blancos
    fill_rect(d, 6, 8, 6, 9, WHITE, scale)
    fill_rect(d, 9, 8, 9, 9, WHITE, scale)
    # Pupilas
    px(d, 6, 8, (60, 110, 180), scale)   # ojos celestes
    px(d, 9, 8, (60, 110, 180), scale)
    # Brillito
    px(d, 6, 9, (200, 230, 255), scale)
    px(d, 9, 9, (200, 230, 255), scale)
    # Pestañas (puntito al costado)
    px(d, 5, 8, BLACK, scale)
    px(d, 10, 8, BLACK, scale)

    # ---- Nariz pequeña ----
    nariz = tuple(max(0, c - 20) for c in skin)
    px(d, 7, 10, nariz, scale)
    px(d, 8, 10, nariz, scale)

    # ---- Boca (sonrisa) ----
    fill_rect(d, 7, 11, 8, 11, (180, 60, 80), scale)
    px(d, 6, 11, (140, 60, 60), scale)
    px(d, 9, 11, (140, 60, 60), scale)

    # ---- Mejillas rosadas ----
    mejilla = (240, 150, 160)
    px(d, 5, 10, mejilla, scale)
    px(d, 10, 10, mejilla, scale)

    # ---- Moñito en el pelo (arriba a la derecha) ----
    fill_rect(d, 9, 1, 10, 2, moño, scale)
    px(d, 9, 1, (255, 200, 220), scale)  # highlight
    px(d, 8, 2, moño, scale)
    px(d, 11, 2, moño, scale)

    return img


# ---------- Generador de Valen (pelo largo marrón oscuro) ----------
def generar_valen(scale=6):
    """
    Valen: enana con pelo largo marrón muy oscuro/casi negro, sin barba ni gorro.
    Misma silueta 16x20 que el resto.
    """
    W, H = 16, 20
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    skin = SKIN_TONES["marron_claro"]
    sombra_piel = tuple(max(0, c - 25) for c in skin)
    pelo = (45, 30, 22)                 # marrón muy oscuro (casi negro)
    pelo_claro = (85, 60, 45)           # highlight marrón
    pelo_oscuro = (25, 18, 14)          # sombra
    tunica = (60, 110, 130)             # túnica turquesa apagado
    tunica_oscura = (40, 80, 100)
    cinturon = (60, 40, 25)
    cinta = (200, 60, 80)               # cinta de pelo roja

    # ---- Túnica ----
    fill_rect(d, 4, 13, 11, 18, tunica, scale)
    fill_rect(d, 4, 18, 11, 18, tunica_oscura, scale)
    fill_rect(d, 4, 16, 11, 16, cinturon, scale)
    px(d, 7, 16, (220, 180, 60), scale)
    px(d, 8, 16, (220, 180, 60), scale)
    # Botas
    fill_rect(d, 4, 19, 6, 19, BLACK, scale)
    fill_rect(d, 9, 19, 11, 19, BLACK, scale)

    # ---- Brazos ----
    fill_rect(d, 2, 13, 3, 16, tunica, scale)
    fill_rect(d, 12, 13, 13, 16, tunica, scale)
    # Manos
    fill_rect(d, 2, 16, 3, 17, skin, scale)
    fill_rect(d, 12, 16, 13, 17, skin, scale)

    # ---- Pelo largo (cae por los costados, llega a la cintura) ----
    fill_rect(d, 3, 6, 4, 17, pelo, scale)        # mechón izq largo
    fill_rect(d, 11, 6, 12, 17, pelo, scale)      # mechón der largo
    # Highlights
    fill_rect(d, 4, 8, 4, 13, pelo_claro, scale)
    fill_rect(d, 11, 8, 11, 11, pelo_claro, scale)
    # Sombras internas
    px(d, 3, 16, pelo_oscuro, scale)
    px(d, 12, 16, pelo_oscuro, scale)
    px(d, 3, 17, pelo_oscuro, scale)
    px(d, 12, 17, pelo_oscuro, scale)

    # ---- Cabeza ----
    fill_rect(d, 5, 7, 10, 12, skin, scale)
    px(d, 5, 12, sombra_piel, scale)
    px(d, 10, 12, sombra_piel, scale)

    # ---- Flequillo (de costado, asimétrico) ----
    fill_rect(d, 4, 5, 11, 6, pelo, scale)
    fill_rect(d, 5, 4, 10, 4, pelo, scale)
    fill_rect(d, 6, 3, 9, 3, pelo, scale)
    # Mechón asimétrico cubriendo más el lado izquierdo
    px(d, 5, 7, pelo, scale)
    # Copete arriba
    fill_rect(d, 7, 2, 8, 2, pelo_oscuro, scale)
    # Highlight del flequillo
    px(d, 6, 4, pelo_claro, scale)
    px(d, 9, 5, pelo_claro, scale)
    # Sombra sobre la frente
    fill_rect(d, 5, 6, 10, 6, pelo_oscuro, scale)

    # ---- Ojos (verdes, con brillo) ----
    fill_rect(d, 6, 8, 6, 9, WHITE, scale)
    fill_rect(d, 9, 8, 9, 9, WHITE, scale)
    px(d, 6, 8, (60, 130, 80), scale)         # iris verde
    px(d, 9, 8, (60, 130, 80), scale)
    px(d, 6, 9, (180, 230, 200), scale)       # brillo
    px(d, 9, 9, (180, 230, 200), scale)
    # Pestañas
    px(d, 5, 8, BLACK, scale)
    px(d, 10, 8, BLACK, scale)

    # ---- Nariz ----
    nariz = tuple(max(0, c - 20) for c in skin)
    px(d, 7, 10, nariz, scale)
    px(d, 8, 10, nariz, scale)

    # ---- Boca (sonrisa pequeña) ----
    fill_rect(d, 7, 11, 8, 11, (160, 50, 70), scale)
    px(d, 6, 11, (130, 50, 50), scale)
    px(d, 9, 11, (130, 50, 50), scale)

    # ---- Mejillas ----
    mejilla = (230, 145, 145)
    px(d, 5, 10, mejilla, scale)
    px(d, 10, 10, mejilla, scale)

    # ---- Cinta roja en el pelo (vincha) ----
    fill_rect(d, 4, 4, 11, 4, cinta, scale)
    px(d, 4, 4, (255, 120, 140), scale)  # highlight
    px(d, 11, 4, (140, 30, 50), scale)    # sombra

    return img


# ---------- Generador de piña ----------
def generar_pinia(scale=6):
    """Piña tipo plataforma, vista de costado, 24x16."""
    W, H = 28, 16
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    base = (110, 70, 35)
    medio = (140, 90, 50)
    claro = (175, 120, 70)
    oscuro = (75, 45, 20)
    verde = (80, 140, 60)
    verde_oscuro = (50, 100, 40)

    # Forma ovalada general (escamas)
    # Filas de escamas ofset, formando rombos
    cx, cy = 14, 8
    for y in range(2, 14):
        for x in range(1, 27):
            # Distancia normalizada para hacer forma ovalada
            dx = (x - cx) / 13.0
            dy = (y - cy) / 6.5
            if dx * dx + dy * dy <= 1.0:
                # Patrón de escamas (rombos): ofset por fila
                offset = (y % 2) * 2
                if (x + offset) % 4 == 0 or (x + offset) % 4 == 1:
                    color = medio
                else:
                    color = base
                # Sombra abajo
                if dy > 0.4:
                    color = tuple(max(0, c - 20) for c in color)
                # Highlight arriba izquierda
                if dx < -0.3 and dy < -0.2:
                    color = tuple(min(255, c + 25) for c in color)
                px(d, x, y, color, scale)

    # Bordes oscuros entre escamas (líneas diagonales)
    for y in range(3, 13, 2):
        for x in range(2, 26):
            dx = (x - cx) / 13.0
            dy = (y - cy) / 6.5
            if dx * dx + dy * dy <= 0.95:
                if (x + y) % 4 == 0:
                    px(d, x, y, oscuro, scale)

    # Hojitas verdes arriba
    fill_rect(d, 11, 0, 12, 1, verde_oscuro, scale)
    fill_rect(d, 13, 0, 14, 2, verde, scale)
    fill_rect(d, 15, 0, 16, 1, verde_oscuro, scale)
    px(d, 12, 2, verde, scale)
    px(d, 15, 2, verde, scale)
    # Hoja central más alta
    px(d, 14, -1, verde, scale) if False else None

    return img


# ---------- Generador de fondo de bosque ----------
def generar_fondo(W=800, H=600):
    """Fondo de bosque mágico estilo pixel art (escalado a tamaño de juego)."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)

    # ---- Cielo gradient (atardecer) ----
    for y in range(H):
        t = y / H
        r = int(60 + (255 - 60) * (1 - t) * 0.6 + 80 * t)
        g = int(80 + (180 - 80) * (1 - t) * 0.7 + 60 * t)
        b = int(140 + (60 - 140) * t)
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # ---- Sol/luna ----
    sun_x, sun_y, sun_r = W - 150, 120, 55
    for r in range(sun_r + 30, sun_r, -1):
        alpha = (sun_r + 30 - r) / 30.0
        glow = (
            int(255 * alpha + 0 * (1 - alpha)),
            int(220 * alpha + 0 * (1 - alpha)),
            int(150 * alpha + 0 * (1 - alpha)),
        )
        d.ellipse([sun_x - r, sun_y - r, sun_x + r, sun_y + r],
                  outline=glow)
    d.ellipse([sun_x - sun_r, sun_y - sun_r, sun_x + sun_r, sun_y + sun_r],
              fill=(255, 230, 170))

    # ---- Estrellitas ----
    random.seed(42)
    for _ in range(60):
        sx = random.randint(0, W)
        sy = random.randint(0, int(H * 0.4))
        b = random.choice([(255, 255, 230), (200, 200, 255), (255, 220, 200)])
        d.rectangle([sx, sy, sx + 1, sy + 1], fill=b)

    # ---- Montañas lejanas ----
    montaña_color = (60, 70, 110)
    puntos = [(0, 380)]
    x = 0
    random.seed(7)
    while x < W:
        x += random.randint(40, 100)
        y = 280 + random.randint(-30, 60)
        puntos.append((x, y))
    puntos.append((W, 380))
    puntos.append((W, H))
    puntos.append((0, H))
    d.polygon(puntos, fill=montaña_color)

    # ---- Montañas medias ----
    montaña2 = (40, 55, 85)
    puntos2 = [(0, 440)]
    x = 0
    random.seed(13)
    while x < W:
        x += random.randint(60, 120)
        y = 360 + random.randint(-20, 40)
        puntos2.append((x, y))
    puntos2.append((W, 440))
    puntos2.append((W, H))
    puntos2.append((0, H))
    d.polygon(puntos2, fill=montaña2)

    # ---- Pinos lejanos (siluetas) ----
    pino_color = (25, 40, 35)
    random.seed(21)
    for _ in range(25):
        px_ = random.randint(-20, W)
        py_ = random.randint(380, 460)
        size = random.randint(40, 90)
        # Tronco
        d.rectangle([px_ + size // 2 - 3, py_, px_ + size // 2 + 3, py_ + 15],
                    fill=(20, 15, 10))
        # Copa triangular en capas
        for i, frac in enumerate([1.0, 0.75, 0.5]):
            w_ = int(size * frac)
            top = py_ - size + i * 12
            d.polygon([
                (px_ + size // 2, top),
                (px_ + size // 2 - w_ // 2, top + size // 2),
                (px_ + size // 2 + w_ // 2, top + size // 2),
            ], fill=pino_color)

    # ---- Pinos cercanos (más oscuros y grandes) ----
    pino_cerca = (15, 30, 25)
    random.seed(33)
    for _ in range(8):
        px_ = random.randint(-30, W)
        py_ = random.randint(500, 580)
        size = random.randint(120, 180)
        # Tronco
        d.rectangle([px_ + size // 2 - 5, py_, px_ + size // 2 + 5, py_ + 25],
                    fill=(15, 10, 8))
        # Copa
        for i, frac in enumerate([1.0, 0.78, 0.55, 0.35]):
            w_ = int(size * frac)
            top = py_ - size + i * 18
            d.polygon([
                (px_ + size // 2, top),
                (px_ + size // 2 - w_ // 2, top + size // 2 + 5),
                (px_ + size // 2 + w_ // 2, top + size // 2 + 5),
            ], fill=pino_cerca)

    # ---- Suelo / pasto en la parte inferior ----
    d.rectangle([0, H - 40, W, H], fill=(30, 50, 35))
    # Hierba en el borde
    random.seed(55)
    for x in range(0, W, 4):
        h = random.randint(2, 7)
        d.line([(x, H - 40), (x, H - 40 - h)], fill=(50, 90, 50))

    # ---- Niebla suave (un poco de blur) ----
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))

    # ---- Polvo mágico / luciérnagas ----
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    random.seed(99)
    for _ in range(40):
        fx = random.randint(0, W)
        fy = random.randint(150, H - 50)
        size = random.randint(2, 4)
        col = (255, 230, 150, random.randint(120, 220))
        od.ellipse([fx - size, fy - size, fx + size, fy + size], fill=col)
        # Halo
        od.ellipse([fx - size * 3, fy - size * 3, fx + size * 3, fy + size * 3],
                   fill=(255, 230, 150, 30))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    return img


# ---------- Fondos alternativos (por altitud) ----------
def generar_fondo_nubes(W=800, H=600):
    """Cielo celeste con nubes blancas. Aparece a partir de los 1000 m."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)

    # Gradiente de cielo (más oscuro arriba, claro abajo)
    for y in range(H):
        t = y / H
        r = int(120 + 110 * t)
        g = int(170 + 60 * t)
        b = int(235 - 25 * t)
        d.line([(0, y), (W, y)], fill=(max(0, min(255, r)),
                                       max(0, min(255, g)),
                                       max(0, min(255, b))))

    # Nubes: clusters de elipses blancas con un toque de sombra abajo
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    random.seed(101)
    for _ in range(22):
        cx = random.randint(-30, W + 30)
        cy = random.randint(40, H - 60)
        # Sombra (un poco abajo, gris claro)
        for _ in range(random.randint(4, 8)):
            ox = cx + random.randint(-60, 60)
            oy = cy + random.randint(-10, 10) + 6
            rx = random.randint(35, 75)
            ry = random.randint(15, 28)
            od.ellipse([ox - rx, oy - ry, ox + rx, oy + ry],
                       fill=(180, 195, 220, 140))
        # Nube principal blanca
        for _ in range(random.randint(5, 9)):
            ox = cx + random.randint(-60, 60)
            oy = cy + random.randint(-15, 10)
            rx = random.randint(35, 80)
            ry = random.randint(18, 32)
            od.ellipse([ox - rx, oy - ry, ox + rx, oy + ry],
                       fill=(250, 250, 252, 235))
        # Highlight
        for _ in range(random.randint(2, 4)):
            ox = cx + random.randint(-40, 40)
            oy = cy + random.randint(-20, -5)
            rx = random.randint(20, 40)
            ry = random.randint(8, 16)
            od.ellipse([ox - rx, oy - ry, ox + rx, oy + ry],
                       fill=(255, 255, 255, 200))

    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    return img


def generar_fondo_estrellas(W=800, H=600):
    """Cielo nocturno estrellado. Aparece a partir de los 5000 m."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)

    # Gradiente nocturno: violeta arriba a azul profundo abajo
    for y in range(H):
        t = y / H
        r = int(20 + 30 * (1 - t))
        g = int(15 + 15 * (1 - t))
        b = int(45 + 60 * (1 - t))
        d.line([(0, y), (W, y)], fill=(max(0, min(255, r)),
                                       max(0, min(255, g)),
                                       max(0, min(255, b))))

    # Estrellas pequeñas dispersas
    random.seed(202)
    for _ in range(280):
        sx = random.randint(0, W - 1)
        sy = random.randint(0, H - 1)
        size = random.choice([1, 1, 1, 1, 2, 2, 3])
        b = random.randint(180, 255)
        col = (b, b, max(120, b - random.randint(0, 30)))
        if size == 1:
            d.point((sx, sy), fill=col)
        else:
            d.ellipse([sx - size, sy - size, sx + size, sy + size], fill=col)

    # Estrellas brillantes con destellos en cruz
    for _ in range(18):
        sx = random.randint(50, W - 50)
        sy = random.randint(30, H - 30)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(255, 255, 240))
        d.line([(sx - 6, sy), (sx + 6, sy)], fill=(220, 220, 240))
        d.line([(sx, sy - 6), (sx, sy + 6)], fill=(220, 220, 240))

    # Vía láctea suave (banda diagonal de estrellas más densas)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    random.seed(303)
    for _ in range(150):
        # Banda que va de (0, H*0.8) a (W, H*0.2)
        progreso = random.random()
        bx = int(progreso * W + random.randint(-60, 60))
        by = int(H * 0.8 - progreso * H * 0.6 + random.randint(-40, 40))
        if 0 <= bx < W and 0 <= by < H:
            alpha = random.randint(80, 180)
            od.point((bx, by), fill=(220, 200, 255, alpha))

    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    # Luna (arriba a la derecha)
    moon_x, moon_y, moon_r = W - 130, 110, 48
    # Halo
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for r in range(moon_r + 35, moon_r, -1):
        a = int((moon_r + 35 - r) * 4)
        hd.ellipse([moon_x - r, moon_y - r, moon_x + r, moon_y + r],
                   outline=(220, 220, 240, a))
    img = Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB")
    d = ImageDraw.Draw(img)
    d.ellipse([moon_x - moon_r, moon_y - moon_r,
               moon_x + moon_r, moon_y + moon_r], fill=(235, 235, 215))
    # Cráteres
    d.ellipse([moon_x - 22, moon_y - 18, moon_x - 8, moon_y - 6],
              fill=(200, 200, 180))
    d.ellipse([moon_x + 5, moon_y + 8, moon_x + 22, moon_y + 24],
              fill=(200, 200, 180))
    d.ellipse([moon_x - 5, moon_y + 15, moon_x + 5, moon_y + 25],
              fill=(200, 200, 180))

    return img


# ---------- Variantes de piña ----------
def recolor_pinia(base_img, mapper):
    """
    Aplica una función mapper(r,g,b,a) -> (r,g,b,a) a cada píxel no-verde.
    Las hojas verdes (g > r and g > b) se respetan.
    """
    out = base_img.copy()
    pixels = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            if g > r and g > b:  # hoja verde, no tocar
                continue
            pixels[x, y] = mapper(r, g, b, a)
    return out


def generar_pinia_fragil(base_pinia):
    """Piña gris agrietada: rebote normal, después se rompe."""
    def mapper(r, g, b, a):
        lum = (r + g + b) // 3
        gris = max(60, min(200, lum))
        return (gris, gris, gris + 5, a)
    img = recolor_pinia(base_pinia, mapper)
    # Grietas oscuras
    d = ImageDraw.Draw(img)
    W, H = img.size
    s = W // 28  # estimar scale (pinia base es 28 ancho)
    grietas = [
        [(8 * s, 5 * s), (12 * s, 9 * s), (10 * s, 12 * s)],
        [(18 * s, 4 * s), (16 * s, 8 * s), (20 * s, 11 * s), (17 * s, 13 * s)],
    ]
    for grieta in grietas:
        for i in range(len(grieta) - 1):
            d.line([grieta[i], grieta[i + 1]], fill=(30, 25, 25, 255), width=max(2, s // 2))
    return img


def generar_pinia_espinas(base_pinia):
    """Piña azul fría con picos integrados en el cuerpo: te mata si la pisás.
    Los picos no flotan: sus bases y puntas viven adentro de la silueta."""
    def mapper(r, g, b, a):
        # Recolor a tonalidad azul oscura (mantiene shading de la base)
        lum = (r + g + b) / 3.0
        return (
            int(lum * 0.35),
            int(lum * 0.55),
            min(255, int(lum * 1.1 + 30)),
            a,
        )
    img = recolor_pinia(base_pinia, mapper)
    d = ImageDraw.Draw(img)
    W, H = img.size
    s = W // 28

    azul_oscuro = (10, 25, 60, 255)
    azul_punta = (140, 200, 255, 255)

    # Picos pequeños incrustados en la "corona" superior de la piña.
    # Las bases viven dentro del cuerpo (y=5) y las puntas no se salen del óvalo (y=3).
    cx_oval, cy_oval = 14, 8
    rx_oval, ry_oval = 13.0, 6.5
    spike_xs = [3, 6, 9, 18, 21, 24]
    for sx in spike_xs:
        # Saltearse si la base no entra en el óvalo (en y≈5)
        dxn = (sx + 0.5 - cx_oval) / rx_oval
        dyn = (5 - cy_oval) / ry_oval
        if dxn * dxn + dyn * dyn > 0.92:
            continue
        x_px = sx * s
        d.polygon([
            (x_px, 5 * s),
            (x_px + s, 5 * s),
            (x_px + s // 2, 3 * s),
        ], fill=azul_punta, outline=azul_oscuro)

    # Detalle: pequeños picos secundarios sobre el cuerpo (insinúan textura espinosa
    # pero todos dentro de la silueta).
    detalle = [(5, 9), (10, 11), (17, 9), (22, 11), (8, 7), (19, 7)]
    for (sx, sy) in detalle:
        dxn = (sx + 0.5 - cx_oval) / rx_oval
        dyn = (sy - cy_oval) / ry_oval
        if dxn * dxn + dyn * dyn > 0.85:
            continue
        x_px = sx * s
        y_px = sy * s
        d.polygon([
            (x_px, y_px + s),
            (x_px + s, y_px + s),
            (x_px + s // 2, y_px - s // 3),
        ], fill=azul_oscuro)

    return img


def generar_pinia_multicolor(base_pinia):
    """Piña arcoíris: super-mega-rebote, ultra rara."""
    import colorsys
    out = base_pinia.copy()
    pixels = out.load()
    W, H = out.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            # Mantener hojas verdes
            if g > r and g > b:
                continue
            # Conservar luminosidad de la base para preservar el shading
            lum = (r + g + b) / (3 * 255)
            # Hue cíclico en bandas diagonales
            h = ((x * 2 + y * 5) % 84) / 84.0
            s = 0.9
            v = max(0.45, min(1.0, 0.4 + lum * 0.7))
            rr, gg, bb = colorsys.hsv_to_rgb(h, s, v)
            pixels[x, y] = (int(rr * 255), int(gg * 255), int(bb * 255), a)
    return out


def generar_pistola(scale=4):
    """Pistola pixel art HORIZONTAL apuntando a la derecha (pose limpia para el HUD)."""
    W, H = 18, 14
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    metal = (110, 115, 130)
    metal_claro = (170, 175, 190)
    metal_oscuro = (60, 65, 80)
    grip = (100, 60, 35)
    grip_oscuro = (60, 35, 18)
    grip_claro = (140, 95, 60)

    # Slide horizontal (cuerpo)
    fill_rect(d, 2, 4, 13, 7, metal, scale)
    fill_rect(d, 2, 4, 13, 4, metal_claro, scale)       # highlight arriba
    fill_rect(d, 2, 7, 13, 7, metal_oscuro, scale)      # sombra abajo
    fill_rect(d, 2, 4, 2, 7, metal_oscuro, scale)       # sombra atrás
    # Mira pequeñita arriba
    px(d, 12, 3, metal_oscuro, scale)
    px(d, 5, 3, metal_oscuro, scale)

    # Cañón saliendo a la derecha
    fill_rect(d, 13, 5, 16, 6, metal, scale)
    px(d, 13, 5, metal_claro, scale)
    px(d, 13, 6, metal_oscuro, scale)
    px(d, 16, 5, BLACK, scale)                           # boca del cañón
    px(d, 16, 6, BLACK, scale)

    # Trigger guard (debajo del slide, delante del grip)
    fill_rect(d, 6, 8, 10, 10, metal_oscuro, scale)
    px(d, 7, 9, metal, scale)                            # hueco interno
    px(d, 8, 9, metal, scale)
    # Trigger asomando
    px(d, 7, 8, metal_oscuro, scale)

    # Empuñadura (atrás del slide, hacia abajo)
    fill_rect(d, 2, 8, 6, 12, grip, scale)
    fill_rect(d, 2, 12, 6, 12, grip_oscuro, scale)       # sombra inferior
    fill_rect(d, 2, 8, 2, 12, grip_oscuro, scale)        # sombra izq
    fill_rect(d, 6, 8, 6, 12, grip_oscuro, scale)        # sombra der
    # Texturas en el grip
    for gy in (9, 10, 11):
        px(d, 3, gy, grip_oscuro, scale)
        px(d, 5, gy, grip_oscuro, scale)
    # Highlight grip
    px(d, 4, 9, grip_claro, scale)
    px(d, 4, 10, grip_claro, scale)

    return img


def generar_lucky_block(scale=4):
    """Cubo amarillo con signo '?' al estilo Mario."""
    W, H = 14, 14
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    amarillo = (240, 200, 40)
    amarillo_claro = (255, 230, 100)
    amarillo_oscuro = (170, 120, 20)
    marron_oscuro = (90, 50, 10)
    negro = (25, 15, 0)
    blanco = (255, 250, 220)

    # Borde negro
    fill_rect(d, 0, 0, 13, 0, negro, scale)
    fill_rect(d, 0, 13, 13, 13, negro, scale)
    fill_rect(d, 0, 0, 0, 13, negro, scale)
    fill_rect(d, 13, 0, 13, 13, negro, scale)
    # Cuerpo amarillo
    fill_rect(d, 1, 1, 12, 12, amarillo, scale)
    # Highlight arriba e izquierda
    fill_rect(d, 1, 1, 12, 1, amarillo_claro, scale)
    fill_rect(d, 1, 1, 1, 12, amarillo_claro, scale)
    # Sombra abajo y derecha
    fill_rect(d, 1, 12, 12, 12, amarillo_oscuro, scale)
    fill_rect(d, 12, 1, 12, 12, amarillo_oscuro, scale)
    # Rivets en las 4 esquinas
    px(d, 2, 2, marron_oscuro, scale)
    px(d, 11, 2, marron_oscuro, scale)
    px(d, 2, 11, marron_oscuro, scale)
    px(d, 11, 11, marron_oscuro, scale)

    # Signo "?" en marrón oscuro (con sombra blanca para que resalte)
    # Mapa del "?" en una grilla 6x8 (x=4..9, y=3..10):
    # ..??..
    # .?..?.
    # ....?.
    # ...?..
    # ..?...
    # ......
    # ..?...
    # ......
    interrog = [
        (5, 3), (6, 3),
        (4, 4), (7, 4),
        (7, 5),
        (6, 6),
        (5, 7),
        (5, 9),  # punto del "?"
    ]
    # Sombra blanca/clara debajo
    for (qx, qy) in interrog:
        px(d, qx, qy + 1, blanco, scale)
    for (qx, qy) in interrog:
        px(d, qx, qy, marron_oscuro, scale)

    return img


def generar_jetpack(scale=5):
    """Jetpack pickup: dos cilindros plateados con caps rojos y llamas."""
    W, H = 14, 18
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)

    plata = (190, 195, 205)
    plata_clara = (230, 235, 245)
    plata_oscura = (110, 115, 130)
    rojo = (200, 40, 40)
    rojo_oscuro = (130, 20, 20)
    naranja = (255, 140, 30)
    amarillo = (255, 220, 80)
    blanco = (255, 255, 255)

    # Tanque izquierdo (x: 2-5)
    fill_rect(d, 2, 3, 5, 12, plata, scale)
    fill_rect(d, 2, 3, 2, 12, plata_oscura, scale)  # sombra izq
    fill_rect(d, 5, 3, 5, 12, plata_clara, scale)   # highlight der
    # Tanque derecho (x: 8-11)
    fill_rect(d, 8, 3, 11, 12, plata, scale)
    fill_rect(d, 8, 3, 8, 12, plata_oscura, scale)
    fill_rect(d, 11, 3, 11, 12, plata_clara, scale)

    # Caps rojos arriba
    fill_rect(d, 2, 1, 5, 2, rojo, scale)
    fill_rect(d, 8, 1, 11, 2, rojo, scale)
    # Borde inferior cap
    fill_rect(d, 2, 2, 5, 2, rojo_oscuro, scale)
    fill_rect(d, 8, 2, 11, 2, rojo_oscuro, scale)
    # Tapa highlight
    px(d, 3, 1, blanco, scale)
    px(d, 9, 1, blanco, scale)

    # Conector central entre tanques
    fill_rect(d, 6, 5, 7, 9, plata, scale)
    px(d, 6, 5, plata_oscura, scale)
    px(d, 7, 9, plata_oscura, scale)

    # Llamas abajo
    # Anillo naranja
    fill_rect(d, 2, 13, 5, 14, naranja, scale)
    fill_rect(d, 8, 13, 11, 14, naranja, scale)
    # Llamas amarillas
    fill_rect(d, 3, 15, 4, 16, amarillo, scale)
    fill_rect(d, 9, 15, 10, 16, amarillo, scale)
    px(d, 3, 17, naranja, scale)
    px(d, 4, 17, amarillo, scale)
    px(d, 9, 17, amarillo, scale)
    px(d, 10, 17, naranja, scale)

    return img


def generar_pinia_resorte(base_pinia):
    """Piña normal con un resorte metálico arriba: mega-rebote."""
    img = base_pinia.copy()
    d = ImageDraw.Draw(img)
    W, H = img.size
    s = W // 28
    # Resorte metálico arriba (espirales)
    plata_clara = (220, 220, 230, 255)
    plata = (170, 170, 185, 255)
    plata_oscura = (110, 110, 125, 255)
    # Cuerpo del resorte (zigzag horizontal entre x=10 y x=18, encima de la piña)
    spring_top = 0
    spring_bot = 4 * s
    cx = 14 * s
    spring_w = 5 * s
    for i in range(4):
        ya = spring_bot - int(i * (spring_bot - spring_top) / 4)
        yb = spring_bot - int((i + 1) * (spring_bot - spring_top) / 4)
        d.line(
            [(cx - spring_w // 2, ya), (cx + spring_w // 2, yb)],
            fill=plata, width=max(2, s // 2)
        )
        d.line(
            [(cx - spring_w // 2, ya - 1), (cx + spring_w // 2, yb - 1)],
            fill=plata_clara, width=max(1, s // 3)
        )
    # Plataforma del resorte arriba
    d.rectangle(
        [cx - spring_w // 2 - s, spring_top, cx + spring_w // 2 + s, spring_top + s],
        fill=plata, outline=plata_oscura
    )
    # Brillo
    d.line(
        [(cx - spring_w // 2, spring_top + s // 3), (cx + spring_w // 2, spring_top + s // 3)],
        fill=plata_clara, width=max(1, s // 3)
    )
    return img


# ---------- Generador de plataforma de tierra (suelo extra) ----------
def generar_nube(scale=4):
    """Pequeña nube decorativa."""
    W, H = 24, 10
    img = new_canvas(W, H, scale)
    d = ImageDraw.Draw(img)
    color = (240, 240, 250)
    sombra = (200, 205, 220)
    fill_rect(d, 3, 3, 20, 7, color, scale)
    fill_rect(d, 5, 1, 18, 2, color, scale)
    fill_rect(d, 8, 0, 15, 0, color, scale)
    # Sombras
    fill_rect(d, 3, 7, 20, 7, sombra, scale)
    return img


# ---------- Generar todo ----------
def main():
    print("Generando skins de enanos...")
    skin_specs = [
        ("enano_clasico",     "marron",        (200, 50, 50),  (240, 240, 230)),  # rojo + barba blanca
        ("enano_azul",        "marron_claro",  (50, 110, 200), (130, 90, 50)),    # azul + barba marron
        ("enano_verde",       "marron_oscuro", (60, 160, 80),  (200, 200, 195)),  # verde + barba gris
        ("enano_amarillo",    "rojizo",        (220, 180, 40), (50, 40, 30)),     # amarillo + barba negra
        ("enano_violeta",     "marron",        (140, 70, 180), (240, 240, 230)),  # violeta + barba blanca
        ("enano_blanco",      "marron_claro",  (240, 240, 240),(130, 90, 50)),    # blanco + barba marron
        ("enano_negro",       "negro",         (40, 35, 35),   (240, 240, 230)),  # gorro casi negro + barba blanca, piel oscura
    ]
    for nombre, skin_key, gorro, barba in skin_specs:
        img = generar_enano(SKIN_TONES[skin_key], gorro, barba, scale=6)
        img.save(os.path.join(ASSETS_DIR, f"{nombre}.png"))
        print(f"  {nombre}.png")

    print("Generando enano enemigo...")
    enemigo = generar_enano(
        SKIN_TONES["marron_oscuro"],
        gorro_color=(110, 25, 25),    # rojo muy oscuro / sangre
        barba_color=(35, 28, 28),     # barba casi negra
        scale=6,
        ojos_color=(230, 50, 50),     # ojos rojos brillantes
    )
    enemigo.save(os.path.join(ASSETS_DIR, "enano_enemigo.png"))
    print("  enano_enemigo.png")

    print("Generando piña...")
    pinia = generar_pinia(scale=5)
    pinia.save(os.path.join(ASSETS_DIR, "pinia.png"))
    print("  pinia.png")

    print("Generando piña dorada (especial)...")
    # Piña dorada: misma forma pero recoloreada
    pinia_d = pinia.copy()
    pixels = pinia_d.load()
    for y in range(pinia_d.height):
        for x in range(pinia_d.width):
            r, g, b, a = pixels[x, y]
            if a > 0 and not (g > r and g > b):  # no recolorear las hojas verdes
                # Convertir tono marron a dorado
                lum = (r + g + b) / 3
                pixels[x, y] = (
                    min(255, int(lum * 1.4 + 60)),
                    min(255, int(lum * 1.2 + 30)),
                    int(lum * 0.4),
                    a,
                )
    pinia_d.save(os.path.join(ASSETS_DIR, "pinia_dorada.png"))
    print("  pinia_dorada.png")

    print("Generando piña frágil...")
    pinia_f = generar_pinia_fragil(pinia)
    pinia_f.save(os.path.join(ASSETS_DIR, "pinia_fragil.png"))
    print("  pinia_fragil.png")

    print("Generando piña con espinas...")
    pinia_e = generar_pinia_espinas(pinia)
    pinia_e.save(os.path.join(ASSETS_DIR, "pinia_espinas.png"))
    print("  pinia_espinas.png")

    print("Generando piña con resorte...")
    pinia_r = generar_pinia_resorte(pinia)
    pinia_r.save(os.path.join(ASSETS_DIR, "pinia_resorte.png"))
    print("  pinia_resorte.png")

    print("Generando piña multicolor...")
    pinia_mc = generar_pinia_multicolor(pinia)
    pinia_mc.save(os.path.join(ASSETS_DIR, "pinia_multicolor.png"))
    print("  pinia_multicolor.png")

    print("Generando jetpack...")
    jp = generar_jetpack(scale=5)
    jp.save(os.path.join(ASSETS_DIR, "jetpack.png"))
    print("  jetpack.png")

    print("Generando lucky block...")
    lb = generar_lucky_block(scale=4)
    lb.save(os.path.join(ASSETS_DIR, "lucky_block.png"))
    print("  lucky_block.png")

    print("Generando pistola...")
    pistola = generar_pistola(scale=4)
    pistola.save(os.path.join(ASSETS_DIR, "pistola.png"))
    print("  pistola.png")

    print("Generando fondo bosque...")
    fondo = generar_fondo(800, 600)
    fondo.save(os.path.join(ASSETS_DIR, "fondo.png"))
    print("  fondo.png")

    print("Generando fondo de nubes (1000m+)...")
    fondo_n = generar_fondo_nubes(800, 600)
    fondo_n.save(os.path.join(ASSETS_DIR, "fondo_nubes.png"))
    print("  fondo_nubes.png")

    print("Generando fondo de estrellas (5000m+)...")
    fondo_e = generar_fondo_estrellas(800, 600)
    fondo_e.save(os.path.join(ASSETS_DIR, "fondo_estrellas.png"))
    print("  fondo_estrellas.png")

    print("Generando nube decorativa...")
    nube = generar_nube(scale=4)
    nube.save(os.path.join(ASSETS_DIR, "nube.png"))
    print("  nube.png")

    print("\nListo papá. Todos los assets en:", ASSETS_DIR)


if __name__ == "__main__":
    main()
