from vpython import *
import random

# -----------------------------
# Escena principal
# -----------------------------
scene.title = "Vista principal (3ª persona) con visión en 1ª persona"
scene.width = 1000
scene.height = 700
scene.background = color.cyan
scene.center = vector(4, 0.5, 4)
scene.autoscale = False
scene.userzoom = True
scene.userspin = True

# -----------------------------
# Escena secundaria (1ª persona)
# -----------------------------
vision = canvas(title='', width=300, height=200, background=color.gray(0.9))
vision.select()  # activamos esta escena temporalmente
vision.range = 3
vision.forward = vector(0, -0.1, -1)
vision.visible = True

# Ubicación flotante en la esquina superior derecha (simulada con HTML overlay)
scene.append_to_caption("\n\n")
scene.append_to_caption("<div style='position:absolute; top:10px; right:10px;'>")
scene.append_to_caption("</div>")

# Volvemos a la escena principal
scene.select()

# -----------------------------
# Parámetros del terreno
# -----------------------------
rows, cols = 8, 8
cell_size = 1

# -----------------------------
# Crear suelo
# -----------------------------
for i in range(rows):
    for j in range(cols):
        box(canvas=scene, pos=vector(i, 0, j), size=vector(cell_size, 0.2, cell_size), color=color.green)

# -----------------------------
# Árboles
# -----------------------------
num_arboles = 6
arboles = []
for _ in range(num_arboles):
    x, z = random.randint(0, rows-1), random.randint(0, cols-1)
    tronco = box(canvas=scene, pos=vector(x, 0.5, z), size=vector(0.2, 1, 0.2), color=color.orange)
    hojas = sphere(canvas=scene, pos=vector(x, 1.5, z), radius=0.5, color=color.green)
    arboles.append((tronco, hojas))

# -----------------------------
# Personaje (agente)
# -----------------------------
personaje = box(canvas=scene, pos=vector(4, 0.5, 4), size=vector(0.5, 0.8, 0.5), color=color.orange)
direccion = vector(0, 0, -1)

# -----------------------------
# Funciones de movimiento
# -----------------------------
def mover(dx, dz):
    personaje.pos += vector(dx, 0, dz)

def mover_arriba():
    mover(0, -1)
def mover_abajo():
    mover(0, 1)
def mover_izquierda():
    mover(-1, 0)
def mover_derecha():
    mover(1, 0)

# -----------------------------
# Crear esferas de colores
# -----------------------------
esferas = []

def agregar_esfera(color_str):
    color_map = {
        "Rojo": color.red,
        "Verde": color.green,
        "Azul": color.blue,
        "Amarillo": color.yellow,
        "Morado": color.magenta,
        "Naranja": color.orange
    }
    x, z = random.randint(0, rows-1), random.randint(0, cols-1)
    esfera = sphere(canvas=scene, pos=vector(x, 0.6, z), radius=0.3, color=color_map[color_str])
    esferas.append(esfera)

# -----------------------------
# Botones GUI
# -----------------------------
scene.append_to_caption("\n\n")
button(text="↑ Arriba", bind=lambda _: mover_arriba())
scene.append_to_caption("\n")
button(text="↓ Abajo", bind=lambda _: mover_abajo())
scene.append_to_caption("\n")
button(text="← Izquierda", bind=lambda _: mover_izquierda())
scene.append_to_caption("\n")
button(text="→ Derecha", bind=lambda _: mover_derecha())
scene.append_to_caption("\n\n")

for c in ["Rojo", "Verde", "Azul", "Amarillo", "Morado", "Naranja"]:
    button(text=f"Añadir {c}", bind=lambda _, color_str=c: agregar_esfera(color_str))
    scene.append_to_caption("\n")

# -----------------------------
# Cámara principal (3ª persona)
# -----------------------------
scene.camera.pos = vector(4, 8, 12)
scene.camera.axis = vector(0, -5, -10)

# -----------------------------
# Cámara de visión (1ª persona)
# -----------------------------
# Copiamos los mismos objetos en la subescena "vision"
for i in range(rows):
    for j in range(cols):
        box(canvas=vision, pos=vector(i, 0, j), size=vector(cell_size, 0.2, cell_size), color=color.green)
for tronco, hojas in arboles:
    box(canvas=vision, pos=tronco.pos, size=tronco.size, color=tronco.color)
    sphere(canvas=vision, pos=hojas.pos, radius=hojas.radius, color=hojas.color)
for e in esferas:
    sphere(canvas=vision, pos=e.pos, radius=e.radius, color=e.color)

agente_copia = box(canvas=vision, pos=personaje.pos, size=personaje.size, color=color.orange)

# -----------------------------
# Bucle principal
# -----------------------------
while True:
    rate(30)
    # Actualiza cámara del agente (1ª persona)
    vision.camera.pos = personaje.pos + vector(0, 0.6, 0)
    vision.camera.axis = direccion * 2

    # Mueve la copia del agente en la mini vista
    agente_copia.pos = personaje.pos
