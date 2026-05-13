# 🍃 Enanos & Piñas

Platformer infinito al estilo Doodle Jump, pero con enanitos marrones saltando entre piñas en un bosque mágico al atardecer.

![preview](preview_gameplay.png)

## ¿Qué es?

Tu enanito salta solo. Vos lo movés con las flechas y tenés que aterrizar sobre las piñas para seguir subiendo cada vez más alto. Si te caés, perdiste. Las **piñas doradas** te dan un mega-rebote y +50 puntos.

## Instalación

```bash
pip install pygame
```

## Cómo correrlo

Desde la carpeta del proyecto:

```bash
python enanos_pinias.py
```

## Controles

| Tecla | Acción |
|---|---|
| ← → ó A / D | Mover izquierda / derecha |
| ESPACIO | Seleccionar skin / Reiniciar |
| ESC | Salir |

Ojo que hay **wrap horizontal**: si te salís por la izquierda, aparecés por la derecha (y viceversa).

## 6 skins de enanitos

- 🔴 Enano Clásico (gorro rojo, barba blanca)
- 🔵 Enano Azul
- 🟢 Enano Verde
- 🟡 Enano Amarillo
- 🟣 Enano Violeta
- ⚪ Enano Blanco

Todos hechos en pixel art generado a código (`generar_assets.py`). Si querés más, copiá una entrada en `skin_specs` y dale.

## Estructura

```
enanos_pinias/
├── enanos_pinias.py      # juego principal (pygame)
├── generar_assets.py      # regenera todos los sprites
├── assets/
│   ├── enano_*.png        # 6 skins
│   ├── pinia.png
│   ├── pinia_dorada.png
│   ├── nube.png
│   └── fondo.png
└── README.md
```

## Ideas para extender

- Agregar enemigos (búhos, ardillas) que te tiren piñas
- Power-ups: ala delta de hoja, jet de luciérnagas
- Música de fondo y SFX (sí, podés meter ElevenLabs ahí 👀)
- Leaderboard local con `json` en disco
- Modo dos jugadores en pantalla dividida
