"""Genesis Studio: maquete 3D conceitual para Blender 4.x.
Executar com Blender, não com o Python comum:
blender --background --python studio/blender/cidade.py
Gera studio/assets/cidade.blend e cidade.png. Sem dependências externas.
A cena é arte de referência, não o mapa autoritativo do motor.
"""
import math
import random
from pathlib import Path
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(1000)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, hexcolor, rough=.8, metal=0):
    rgb = [int(hexcolor[i:i+2], 16)/255 for i in (0, 2, 4)]
    rgb = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m

grass = mat("Terreno", "718361")
soil = mat("Base mineral", "34483D")
walk = mat("Calcada", "A2A594")
road = mat("Asfalto", "414E52")
stripe = mat("Sinalizacao", "D8D5B6")
glass = mat("Vidro azul", "344F59", .25, .12)
door = mat("Madeira", "68594B")
trunk = mat("Tronco", "685744")
leaves = [mat("Folhagem %d" % i, c) for i,c in enumerate(["789765", "527A51", "698A59"])]
metal = mat("Metal", "485D5F", .45, .25)
lamp = mat("Luminaria", "DFD6B1")
human = mat("Habitante", "79B9C8")
outsider = mat("Forasteiro", "C96A62")
skin = mat("Pele", "D9BBA0")
zskin = mat("Pele do forasteiro", "9EA989")
back = mat("Fundo", "172630")
materials = {}

def color(c):
    if c not in materials:
        materials[c] = mat("Cor_"+c, c)
    return materials[c]

def cube(name, x,y,z, sx,sy,sz, material, bevel=.015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,y,z))
    obj = bpy.context.object
    obj.name=name
    obj.dimensions=(sx,sy,sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod=obj.modifiers.new("Chanfro discreto","BEVEL")
        mod.width=bevel
        mod.segments=2
        obj.modifiers.new("Normais ponderadas","WEIGHTED_NORMAL")
    return obj

def roof_gable(name,x,y,w,d,z,material):
    o=.12
    ridge=.78
    verts=[(x-o,y-o,z),(x+w+o,y-o,z),(x+w+o,y+d+o,z),(x-o,y+d+o,z),(x+w/2,y-o,z+ridge),(x+w/2,y+d+o,z+ridge)]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],[(0,3,2,1),(0,4,5,3),(4,1,2,5),(0,1,4),(3,5,2)])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)

def building(spec):
    x,y,w,d,h,name,wall,roof,style=spec
    cube(name+" base",x+w/2,y+d/2,.045,w+.32,d+.32,.09,walk)
    cube(name,x+w/2,y+d/2,.09+h/2,w,d,h,color(wall))
    if style=="gable":
        roof_gable(name+" telhado",x,y,w,d,h+.09,color(roof))
    else:
        cube(name+" cobertura",x+w/2,y+d/2,h+.17,w+.16,d+.16,.16,color(roof))
        cube(name+" equipamento",x+.65,y+.65,h+.38,.65,.75,.26,metal)
    levels=max(1,int(h/.95))
    for j in range(levels):
        z=.72+j*.95
        if z+.2>h: continue
        for i in range(max(1,int((w-.2)/.68))):
            xx=x+.4+i*.68
            if xx>=x+w-.16: continue
            cube(name+" janela frontal",xx,y+d+.015,z,.26,.045,.38,glass,.008)
            cube(name+" moldura",xx,y+d+.045,z-.2,.30,.055,.045,walk,.005)
        for i in range(max(1,int((d-.2)/.72))):
            yy=y+.4+i*.72
            if yy>=y+d-.15: continue
            cube(name+" janela lateral",x+w+.015,yy,z,.045,.26,.38,glass,.008)
    cube(name+" porta",x+w*.55,y+d+.026,.49,.39,.06,.82,door,.008)

cube("Base da maquete",9,9,-.36,18.6,18.6,.72,soil,.09)
cube("Superficie",9,9,.025,18,18,.05,grass,.03)
for r in (6.5,13.5):
    cube("Calcada vertical",r,9,.06,1.64,18,.08,walk)
    cube("Calcada horizontal",9,r,.06,18,1.64,.08,walk)
    cube("Rua vertical",r,9,.108,1.12,18,.04,road)
    cube("Rua horizontal",9,r,.108,18,1.12,.04,road)
    for j in range(17):
        t=j+0.45
        cube("Faixa central",r,t,.136,.025,.43,.008,stripe,0)
        cube("Faixa central",t,r,.136,.43,.025,.008,stripe,0)
for x in (6.5,13.5):
    for y in (6.5,13.5):
        for i in range(5):
            cube("Faixa de pedestres",x-.45+i*.19,y-.76,.14,.1,.36,.012,stripe,0)

SPECS = [
(1,1,2.6,2.8,2,"Casa 01","A8A38E","8B5C4D","gable"),(4.1,1.3,2.1,2.6,2.6,"Casa 02","BAB49E","53707C","gable"),
(9.1,.9,3.8,3.5,3,"Escola","C2B6A0","526F77","flat"),(15.2,1.1,2,2.5,1.9,"Casa 03","C6B59D","93604E","gable"),
(.9,8,4.2,3,2.8,"Mercado","B8B19A","617C74","flat"),(9.2,7.8,3.5,3,3.8,"Clinica","C9C7B6","6C8791","flat"),
(15.2,8,2.2,3.2,3.3,"Igreja","B9A991","856A5C","gable"),(1.1,14.7,2.5,2.3,2,"Casa 04","B1AF98","7D544A","gable"),
(4.2,14.7,2.2,2.6,2.1,"Casa 05","B1B8A0","4E7077","gable"),(9,14.6,3.6,2.8,3.8,"Prefeitura","C6BEA8","627479","flat"),
(15,14.6,2.3,2.6,2.3,"Padaria","C7AC8A","A26C4F","gable"),(1.5,4.4,2,1.1,1.1,"Anexo","A99D89","776A56","flat")]
for spec in SPECS:
    building(spec)
for i,(x,y) in enumerate([(.45,5.4),(3.8,5.5),(8.2,1.3),(8.3,4.6),(12.6,4.5),(17.5,5.2),(.5,11.9),(5.7,9.5),(8.1,12.1),(12.6,11.8),(17.6,12.4),(.4,17.3),(3.6,17.6),(8.2,17.5),(12.6,17.3),(17.6,17.5),(5.4,3.9),(15.1,4.4),(2.6,12.4),(10.2,12.4)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=7,radius=.09,depth=.86,location=(x,y,.48))
    bpy.context.object.data.materials.append(trunk)
    for j in range(2):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.55-j*.10,location=(x,y,1.02+j*.33))
        obj=bpy.context.object
        obj.name="Arvore %02d"%i
        obj.scale=(1,.88,1.2)
        obj.data.materials.append(leaves[(i+j)%3])
for x,y in [(6.05,3.8),(13.05,11.2),(6.05,15.4),(14,5.2)]:
    cube("Poste",x,y,.94,.07,.07,1.76,metal)
    cube("Luminaria",x+.1,y,1.85,.29,.13,.11,lamp)
for x,y,c in [(6.22,2.8,"8A6B59"),(13.24,9.4,"6B929B"),(3.1,6.72,"B0B4A6")]:
    cube("Carro",x,y,.30,.39,.8,.27,color(c),.055)
    cube("Cabine",x,y,.51,.31,.4,.19,glass,.035)

def person(i,x,y,body,head):
    cube("Agente %02d corpo"%i,x,y,.34,.16,.14,.36,body,.025)
    cube("Agente %02d cabeca"%i,x,y,.61,.18,.18,.19,head,.035)
    for dx in (-.046,.046):
        cube("Agente %02d perna"%i,x+dx,y,.12,.066,.08,.19,body,.01)
for i in range(30):
    along=(i*2.17+14*.12*(1+i%3))%17.3+.3
    x=6.5+(-.62 if i%4==0 else .62) if i%2==0 else along
    y=along if i%2==0 else (6.5 if i%4==1 else 13.5)+.64
    if i%6==0: x=14.14
    person(i,x,y,human,skin)
person(30,2.97,6.5,outsider,zskin)

cube("Piso de estúdio",9,9,-.83,200,200,.18,back,0)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=48
scene.cycles.use_denoising=True
scene.world.color=(.23,.23,.23)
def area(name, location, power, size, color, target):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.shape="DISK"
    data.size=size
    data.color=color
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=location
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
area("Key",(-6,-10,27),2400,12,(1,.88,.72),(9,9,0))
area("Fill",(30,3,19),1700,14,(.72,.86,1),(9,9,0))
area("Rim",(10,29,20),2100,11,(.78,1,.92),(9,9,0))
camera_data=bpy.data.cameras.new("Isometrica")
camera=bpy.data.objects.new("Isometrica",camera_data)
scene.collection.objects.link(camera)
camera.location=(35,35,31)
camera.rotation_euler=(Vector((9,9,1.0))-camera.location).to_track_quat("-Z","Y").to_euler()
camera_data.type="ORTHO"
camera_data.ortho_scale=34
scene.camera=camera
scene.render.resolution_x=1800
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(OUT/"cidade.png")
try:
    scene.view_settings.view_transform="AgX"
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"cidade.blend"))
bpy.ops.render.render(write_still=True)
print("Genesis: arquivos em",OUT)
