"""Gerar a transição da capa: blender -b -P studio/blender/transicao_luz.py."""
from pathlib import Path

import bpy

assets = Path(__file__).resolve().parents[1] / "assets"
scene = bpy.context.scene
scene.render.resolution_x = 960
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_end = 96
scene.view_settings.view_transform = "Standard"
editor = scene.sequence_editor_create()
strips = getattr(editor, "strips", None) or editor.sequences
for channel, name in enumerate(("cidade_motor.webp", "cidade_motor_noite.webp"), 1):
    strip = strips.new_image(name, str(assets / name), channel, 1)
    strip.frame_final_duration = scene.frame_end
    strip.transform.scale_x = strip.transform.scale_y = 0.5
strip.blend_type = "ALPHA_OVER"
for frame, alpha in ((1, 0), (40, 1), (57, 1), (96, 0)):
    strip.blend_alpha = alpha
    strip.keyframe_insert(data_path="blend_alpha", frame=frame)
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "WEBM"
scene.render.ffmpeg.codec = "WEBM"
scene.render.filepath = str(assets / "ciclo_luz.webm")
bpy.ops.render.render(animation=True)
