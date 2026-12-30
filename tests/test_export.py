import bpy
import pytest

from io_scene_md3 import fmt_md3 as fmt
from io_scene_md3.export_md3 import MD3Exporter


def test_export_doesnt_crash(tmpdir, simple_blend):
    fname = tmpdir / 'output.md3'
    MD3Exporter(bpy.context)(str(fname), enable_convert=False, adjust_scale_bug=False)
    assert fname.exists()
    assert fname.stat().st_size > 0


@pytest.mark.parametrize('materials, uv_count, expected', [
    (['BodyPaint.001'], 1, 'BodyPaint'),
    (['First', 'Second'], 2, 'First'),
    (['Unused'], 0, None),
    ([], 1, None),
    ([None], 0, None),
    ([None], 1, None),
    (['BodyPaint', None], 1, 'BodyPaint'),
    ([None, 'Second'], 1, 'Second'),
])
def test_surface_shaders(tmpdir, simple_blend, materials, uv_count, expected):
    mesh = bpy.context.selected_objects[0].data
    for name in materials:
        mesh.materials.append(bpy.data.materials.new(name) if name is not None else None)
    for _ in range(uv_count):
        mesh.uv_layers.new()

    check_shader(tmpdir, expected)


@pytest.mark.parametrize('base, override, expected', [
    (None, 'Gold', 'Gold'),
    ('Blue', 'Gold', 'Gold'),
    ('Blue', None, None),
])
def test_object_material(tmpdir, simple_blend, base, override, expected):
    obj = bpy.context.selected_objects[0]
    obj.data.uv_layers.new()
    obj.data.materials.append(bpy.data.materials.new(base) if base else None)
    slot = obj.material_slots[0]
    slot.link = 'OBJECT'
    slot.material = bpy.data.materials.new(override) if override else None
    check_shader(tmpdir, expected)


def check_shader(tmpdir, expected):
    fname = tmpdir / 'shaders.md3'
    MD3Exporter(bpy.context)(str(fname), enable_convert=False, adjust_scale_bug=False)
    with fname.open('rb') as f:
        header = fmt.Header.funpack(f)
        f.seek(header.offSurfaces)
        surface = fmt.Surface.funpack(f)
        assert surface.nShaders == (0 if expected is None else 1)
        assert surface.offTris - surface.offShaders == surface.nShaders * fmt.Shader.size
        if expected is not None:
            f.seek(header.offSurfaces + surface.offShaders)
            shader = fmt.Shader.funpack(f)
            assert shader.name == expected
            assert shader.index == 0
