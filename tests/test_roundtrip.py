from PIL import Image, ImageChops, ImageStat

import bpy

from io_scene_md3.export_md3 import MD3Exporter
from io_scene_md3.import_md3 import MD3Importer


def render_to_file(path):
    # Save to a literal path. Blender can interpret braces in temp paths as templates.
    status = bpy.ops.render.render()
    assert status == {'FINISHED'}
    result = next(img for img in bpy.data.images if img.type == 'RENDER_RESULT')
    result.save_render(str(path))


def compare_images(a, b):
    with Image.open(a) as img_a, Image.open(b) as img_b:
        assert img_a.size == img_b.size
        # Require visible geometry against the transparent background.
        for img in (img_a, img_b):
            assert img.getchannel('A').getextrema() == (0, 255)
        errors = ImageStat.Stat(ImageChops.difference(img_a, img_b)).rms
        assert max(errors) < 10, errors


def test_render(tmpdir, simple_blend):
    img_a = tmpdir / 'a.png'
    img_b = tmpdir / 'b.png'

    old_scene = bpy.context.scene
    old_scene.render.film_transparent = True
    old_scene.render.image_settings.color_mode = 'RGBA'
    # The exporter only writes selected objects. The fixture only selects one.
    bpy.ops.object.select_by_type(type='MESH')
    originals = list(bpy.context.selected_objects)
    render_to_file(img_a)

    # Use the default unit conversion, without the intentional 1.016x enlargement.
    fname = tmpdir / 'output.md3'
    MD3Exporter(bpy.context)(str(fname), enable_convert=True, adjust_scale_bug=False)
    MD3Importer(bpy.context)(str(fname), enable_convert=True)

    new_scene = bpy.context.scene
    assert old_scene is not new_scene

    # Reuse the original camera, lights, resolution and color management.
    imported = [obj for obj in new_scene.objects if obj.type == 'MESH']
    assert len(imported) == len(originals) > 0
    for obj in originals:
        obj.hide_render = True
    for obj in imported:
        old_scene.collection.objects.link(obj)
    bpy.context.window.scene = old_scene
    render_to_file(img_b)

    compare_images(img_a, img_b)
