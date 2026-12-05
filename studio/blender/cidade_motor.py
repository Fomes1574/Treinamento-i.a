"""Genesis Studio — arte da cidade gerada a partir do MAPA REAL do motor.

Diferente de `cidade.py` (maquete conceitual), este script lê `genesis_zumbi.world`
e constrói exatamente os 12 prédios, portas e ruas da simulação. Depois exporta
uma calibração de projeção (grade do motor -> pixel da imagem) para a interface
desenhar habitantes, portas e eventos por cima do render, no lugar certo.

Executar de um destes jeitos (a partir da raiz do repositório):
  blender --background --python studio/blender/cidade_motor.py
  python studio/blender/cidade_motor.py          # com `pip install bpy` (Python 3.13)

Saída: studio/assets/cidade_motor.webp, cidade_motor_noite.webp e cidade_motor.json.
A arte não é fato do mundo: o motor continua sendo a autoridade.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genesis_zumbi.world import BUILDING_H, BUILDING_W, HEIGHT, WIDTH, World  # noqa: E402

OUT = ROOT / "studio" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
import os  # noqa: E402

RES_X, RES_Y = (int(v) for v in os.environ.get("GENESIS_RES", "1920x1200").split("x"))
SAMPLES = int(os.environ.get("GENESIS_SAMPLES", "40"))
rng = random.Random(7)
world = World()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def to_b(x: float, y: float, z: float = 0.0) -> tuple[float, float, float]:
    """Grade do motor (x para leste, y para sul) -> Blender (x leste, y norte)."""
    return (x, -y, z)


def mat(name, hexcolor, rough=0.8, metal=0.0, emit=None, strength=0.0):
    rgb = [int(hexcolor[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        e = [int(emit[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        bsdf.inputs["Emission Color"].default_value = (*e, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*rgb, 1)
    return m


M = {
    "terra": mat("Terra", "2E3F36"), "grama": mat("Grama", "6E8A5C"), "calcada": mat("Calcada", "A9AA9A"),
    "asfalto": mat("Asfalto", "3D474B", 0.9), "faixa": mat("Faixa", "DCD8B8"), "vidro": mat("Vidro", "2F4A55", 0.2, 0.1),
    "vidro_luz": mat("Janela acesa", "6B5B3A", 0.4, 0, "FFC873", 6.0), "madeira": mat("Porta", "6A5646"),
    "tronco": mat("Tronco", "5E4C3B"), "metal": mat("Metal", "4A5A5C", 0.45, 0.3),
    "folhas": [mat(f"Folhagem {i}", c) for i, c in enumerate(["6F9160", "4F774F", "86A06A"])],
    "fundo": mat("Fundo", "141E26"),
}
_colors: dict[str, bpy.types.Material] = {}


def color(c):
    if c not in _colors:
        _colors[c] = mat("Cor_" + c, c)
    return _colors[c]


def box(name, cx, cy, cz, sx, sy, sz, material, bevel=0.0):
    """Caixa com centro em coordenadas do motor (cx, cy) e altura cz."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=to_b(cx, cy, cz))
    o = bpy.context.object
    o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("chanfro", "BEVEL")
        mod.width, mod.segments = bevel, 2
    return o


def gable(name, x0, y0, w, d, z, material, ridge=1.3, overhang=0.25):
    """Telhado de duas águas; cumeeira no sentido leste-oeste."""
    o = overhang
    pts = [(x0 - o, y0 - o, z), (x0 + w + o, y0 - o, z), (x0 + w + o, y0 + d + o, z), (x0 - o, y0 + d + o, z),
           (x0 - o, y0 + d / 2, z + ridge), (x0 + w + o, y0 + d / 2, z + ridge)]
    verts = [to_b(*p) for p in pts]
    faces = [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


# ----------------------------------------------------------------- terreno e ruas
box("Base", WIDTH / 2, HEIGHT / 2, -0.6, WIDTH + 2, HEIGHT + 2, 1.2, M["terra"], 0.2)
box("Calçamento", WIDTH / 2, HEIGHT / 2, 0.02, WIDTH, HEIGHT, 0.04, M["calcada"])
road_x = [(10.5, 2.0), (21.5, 2.0), (32.5, 2.0), (44.5, 2.0), (0.6, 1.0)]
road_y = [(9.5, 2.6), (19.5, 2.6), (29.6, 2.0), (0.6, 1.0)]
for cx, wdt in road_x:
    box("Rua N-S", cx, HEIGHT / 2, 0.05, wdt, HEIGHT, 0.03, M["asfalto"])
    for k in range(int(HEIGHT)):
        if k % 2 == 0:
            box("Faixa", cx, k + 0.5, 0.068, 0.08, 0.6, 0.005, M["faixa"])
for cy, hgt in road_y:
    box("Rua L-O", WIDTH / 2, cy, 0.051, WIDTH, hgt, 0.03, M["asfalto"])
    for k in range(int(WIDTH)):
        if k % 2 == 0:
            box("Faixa", k + 0.5, cy, 0.069, 0.6, 0.08, 0.005, M["faixa"])

# ----------------------------------------------------------------- prédios do motor
STYLE = {  # nome -> (parede, telhado, altura, tipo de telhado)
    "Casa Azul": ("B9C3C7", "4E6E86", 2.6, "gable"), "Casa Verde": ("B8C1A6", "5B7A4F", 2.4, "gable"),
    "Casa Amarela": ("D8C78F", "8E6A45", 2.6, "gable"), "Casa Branca": ("DEDAD0", "7A6B60", 2.5, "gable"),
    "Casa Rosa": ("D7B3AA", "8B5048", 2.4, "gable"), "Casa Cinza": ("A9AAA6", "565C60", 2.7, "gable"),
    "Padaria São Jorge": ("D1B48D", "A2603F", 2.8, "gable"), "Mercearia Central": ("B9B29B", "5F7B72", 3.2, "flat"),
    "Escola Municipal": ("C7B9A0", "506F78", 4.4, "flat"), "Clínica Bem-Estar": ("D4D6CB", "6C8892", 4.0, "flat"),
    "Igreja Matriz": ("C9B89E", "7C5E50", 5.2, "gable"), "Prefeitura": ("C8C0AA", "5E7076", 4.8, "flat"),
}
for b in world.buildings.values():
    wall, roof, h, kind = STYLE[b.name]
    x0, y0, w, d = b.x0 + 0.15, b.y0 + 0.15, BUILDING_W - 0.3, BUILDING_H - 0.3
    box(b.name + " calçada", b.x0 + BUILDING_W / 2, b.y0 + BUILDING_H / 2, 0.06, BUILDING_W + 0.4,
        BUILDING_H + 0.4, 0.06, M["calcada"])
    box(b.name, x0 + w / 2, y0 + d / 2, 0.09 + h / 2, w, d, h, color(wall), 0.04)
    if kind == "gable":
        gable(b.name + " telhado", x0, y0, w, d, h + 0.09, color(roof))
    else:
        box(b.name + " laje", x0 + w / 2, y0 + d / 2, h + 0.2, w + 0.3, d + 0.3, 0.22, color(roof), 0.03)
        box(b.name + " caixa d'água", x0 + 1.2, y0 + 1.2, h + 0.6, 1.0, 1.0, 0.6, M["metal"], 0.03)
    if b.name == "Igreja Matriz":
        box("Torre", x0 + w - 1.2, y0 + d - 1.4, h + 1.6, 1.4, 1.4, 3.2, color(wall), 0.03)
        box("Torre telhado", x0 + w - 1.2, y0 + d - 1.4, h + 3.5, 1.6, 1.6, 0.5, color(roof))
    # janelas na fachada sul (frente) e leste
    floors = max(1, int((h - 0.4) / 1.3))
    for f in range(floors):
        z = 0.95 + f * 1.3
        for i in range(int(w // 1.2)):
            xx = x0 + 0.7 + i * 1.2
            if abs(xx - (b.door[0] + 0.5)) < 0.9 and f == 0:
                continue
            lit = rng.random() < 0.35
            box("janela", xx, y0 + d + 0.02, z, 0.55, 0.06, 0.6, M["vidro_luz"] if lit else M["vidro"])
        for j in range(int(d // 1.4)):
            yy = y0 + 0.8 + j * 1.4
            lit = rng.random() < 0.35
            box("janela", x0 + w + 0.02, yy, z, 0.06, 0.55, 0.6, M["vidro_luz"] if lit else M["vidro"])
    # porta exatamente na célula de porta do motor
    dx, dy = b.door
    box(b.name + " porta", dx + 0.5, y0 + d + 0.04, 0.6, 0.8, 0.08, 1.1, M["madeira"])
    box(b.name + " toldo", dx + 0.5, y0 + d + 0.35, 1.35, 1.3, 0.7, 0.07, color(roof))

# ----------------------------------------------------------------- vegetação e postes (decoração)
spots = []  # cantos de trás dos quarteirões: longe das portas e das calçadas da frente
for b in world.buildings.values():
    spots += [(b.x0 - 0.7, b.y0 + 0.6), (b.x0 + BUILDING_W + 0.7, b.y0 + 0.6)]
spots = sorted(set(spots))
for i, (x, y) in enumerate(spots):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.12, depth=1.0, location=to_b(x, y, 0.55))
    bpy.context.object.data.materials.append(M["tronco"])
    for j in range(2):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.75 - j * 0.15, location=to_b(x, y, 1.3 + j * 0.45))
        bpy.context.object.data.materials.append(M["folhas"][(i + j) % 3])
for cx, _ in road_x[:4]:
    for cy, _ in road_y[:3]:
        box("Poste", cx + 1.15, cy + 1.45, 1.3, 0.08, 0.08, 2.6, M["metal"])
        box("Luminária", cx + 1.0, cy + 1.45, 2.6, 0.35, 0.15, 0.1, mat("Lâmpada", "E8DDB0", 0.3, 0, "FFE2A0", 3.0))


# ----------------------------------------------------------------- câmera isométrica e luz
cam_data = bpy.data.cameras.new("Isometrica")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("Isometrica", cam_data)
scene.collection.objects.link(cam)
center = Vector(to_b(WIDTH / 2, HEIGHT / 2, 0))
dist = 80
cam.location = center + Vector((dist * math.cos(math.radians(45)) * 0.82, -dist * math.sin(math.radians(45)) * 0.82,
                                dist * 0.57))
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = RES_X, RES_Y
scene.render.film_transparent = True   # o fundo vem da interface

# enquadrar: ortho_scale cobre a projeção dos cantos do mapa com margem
cam_data.ortho_scale = 60
bpy.context.view_layer.update()
corners = [Vector(to_b(x, y, z)) for x in (-1, WIDTH + 1) for y in (-1, HEIGHT + 1) for z in (0, 6)]
uv = [world_to_camera_view(scene, cam, c) for c in corners]
span_u = max(p.x for p in uv) - min(p.x for p in uv)
span_v = (max(p.y for p in uv) - min(p.y for p in uv)) * RES_Y / RES_X
cam_data.ortho_scale *= max(span_u, span_v) * 1.06
bpy.context.view_layer.update()
uv = [world_to_camera_view(scene, cam, c) for c in corners]
mid = Vector(((max(p.x for p in uv) + min(p.x for p in uv)) / 2 - 0.5, (max(p.y for p in uv) + min(p.y for p in uv)) / 2 - 0.5))
cam_data.shift_x, cam_data.shift_y = mid.x, mid.y * RES_Y / RES_X
bpy.context.view_layer.update()

world_bg = bpy.data.worlds.new("Ceu")
scene.world = world_bg
world_bg.use_nodes = True
bg = world_bg.node_tree.nodes["Background"]

sun_data = bpy.data.lights.new("Sol", "SUN")
sun = bpy.data.objects.new("Sol", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), math.radians(8), math.radians(-35))
fill_data = bpy.data.lights.new("Preenchimento", "AREA")
fill_data.shape, fill_data.size = "DISK", 30
fill = bpy.data.objects.new("Preenchimento", fill_data)
scene.collection.objects.link(fill)
fill.location = center + Vector((-30, -25, 40))
fill.rotation_euler = (center - fill.location).to_track_quat("-Z", "Y").to_euler()

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    scene.view_settings.view_transform = "AgX"
except Exception:
    pass
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 88


def project(x: float, y: float, z: float = 0.0) -> list[float]:
    p = world_to_camera_view(scene, cam, Vector(to_b(x, y, z)))
    return [round(p.x * RES_X, 3), round((1 - p.y) * RES_Y, 3)]


o = project(0, 0)
ex = [a - b for a, b in zip(project(1, 0), o)]
ey = [a - b for a, b in zip(project(0, 1), o)]
ez = [a - b for a, b in zip(project(0, 0, 1), o)]
calib = {
    "imagem": "cidade_motor.webp", "imagem_noite": "cidade_motor_noite.webp", "largura": RES_X, "altura": RES_Y,
    "grade": {"largura": WIDTH, "altura": HEIGHT},
    "projecao": {"origem": o, "ex": ex, "ey": ey, "ez": ez,
                 "nota": "pixel = origem + x*ex + y*ey + z*ez (x,y em células do motor; z em metros)"},
    "alturas": {name: STYLE[name][2] for name in STYLE},
    "gerado_por": f"Blender {bpy.app.version_string}, Cycles {SAMPLES} amostras",
}
(OUT / "cidade_motor.json").write_text(json.dumps(calib, ensure_ascii=False, indent=2), encoding="utf-8")
# cópia em JS para a interface abrir direto do disco (file://), sem servidor
(OUT / "cidade_motor.js").write_text("window.GENESIS_ARTE=" + json.dumps(calib, ensure_ascii=False) + ";\n",
                                     encoding="utf-8")

# dia
sun_data.energy, sun_data.color = 4.2, (1.0, 0.94, 0.85)
fill_data.energy, fill_data.color = 2500, (0.75, 0.86, 1.0)
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.62, 0.7, 1), 0.6
M["vidro_luz"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
scene.render.filepath = str(OUT / "cidade_motor.webp")
bpy.ops.render.render(write_still=True)

# noite
sun_data.energy, sun_data.color = 0.25, (0.6, 0.7, 1.0)
fill_data.energy, fill_data.color = 500, (0.45, 0.55, 0.9)
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.05, 0.07, 0.12, 1), 0.35
M["vidro_luz"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0
scene.render.filepath = str(OUT / "cidade_motor_noite.webp")
bpy.ops.render.render(write_still=True)
print("Genesis: arte e calibração em", OUT)
