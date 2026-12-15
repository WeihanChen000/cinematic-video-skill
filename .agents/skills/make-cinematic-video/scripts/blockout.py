"""Make a new editable layout and optional silent PNG sequence in a fresh folder.
Blender 4.2: blender -b --factory-startup --python-exit-code 1 -P blockout.py -- shot.json out [--render] [--audit]
Use --audit for a sampled trajectory and center visibility CSV. Specifying ease,
watch or occluders in the input also enables this mode. Other plans retain Bezier keys.
All frame numbers, including Blender keys, are zero-based. Positions in metres, Z up.
"""
import argparse
import json
import math
from pathlib import Path
import sys


def check(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def xyz(arr):
    return isinstance(arr, list) and len(arr) == 3 and all(number(v) for v in arr)


def validate(data):
    for k in ['fps', 'frames']:
        check(type(data[k]) is int and data[k] > 0, f'{k} must be a positive integer')
    check(data['fps'] <= 240 and 2 <= data['frames'] <= 1048575, 'Check fps and frames')
    size = data['size']
    check(len(size) == 2 and all(type(v) is int and 16 <= v <= 8192 and not v % 2 for v in size), 'Use even pixel dimensions')
    check(number(data['lens']) and 1 <= data['lens'] <= 400, 'Set lens in mm')
    seen = {'Camera', 'Look', 'Key'}
    paths = [('camera', data['camera'], 3)]
    for obj in data['objects']:
        key = obj['id']
        check(isinstance(key,str) and key.strip() and len(key.encode()) <= 60 and key not in seen, 'Use unique short object IDs')
        seen.add(key)
        check(obj['shape'] in ('box', 'sphere', 'cylinder'), 'Unknown shape: '+key)
        check(xyz(obj['size']) and min(obj['size']) > 0, 'Use positive dimensions: '+key)
        rgb = obj.get('rgb', [0.55]*3)
        check(xyz(rgb) and min(rgb) >= 0 and max(rgb) <= 1, 'Use RGB in 0..1: '+key)
        paths.append((key, obj['keys'], 2))
    for name, rows, columns in paths:
        last = -1
        for row in rows:
            check(len(row) == columns and all(xyz(v) for v in row[1:]), f'Check {name} key vectors')
            n = row[0]
            check(type(n) is int and last < n < data['frames'], f'Unordered or out-of-range frame in {name}')
            last = n
        check(rows and rows[0][0] == 0, f'Begin {name} at frame zero')
    check(data['camera'][-1][0] == data['frames']-1, 'Key the final camera position and aim')


def animate(obj, rows, index=1):
    for key in rows:
        obj.location = key[index]
        if len(rows)>1:
            obj.keyframe_insert(data_path='location', frame=key[0])
    if len(rows)>1:
        for fc in obj.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()


def build(data, out, render, audit=None):
    import bpy
    check(bpy.app.background and not bpy.data.filepath, 'Use a fresh background process with --factory-startup')
    out.mkdir(parents=True, exist_ok=False)
    if audit is not None:
        write_audit, objects, watch, blockers = audit
        write_audit(out, data, objects, watch, blockers)
    # In-memory factory startup objects only. Never open or mutate an existing scene.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, data['frames']-1
    sc.render.resolution_x,sc.render.resolution_y = data['size']
    sc.render.resolution_percentage = 100
    sc.render.fps,sc.render.fps_base = data['fps'],1
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 1
    sc.cycles.use_denoising = False
    sc.world = bpy.data.worlds.new('Sky')
    sc.world.color = (0.32,0.32,0.32)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = '//frames/'
    sc.render.use_overwrite = False
    bpy.ops.object.light_add(type='AREA', location=(0,-2,6))
    light = bpy.context.object
    light.name,light.data.energy,light.data.size = 'Key',430,5
    bpy.ops.object.camera_add()
    cam = sc.camera = bpy.context.object
    cam.data.lens = data['lens']
    cam.data.clip_start = 0.01
    bpy.ops.object.empty_add(type='PLAIN_AXES')
    aim = bpy.context.object
    aim.name = 'Look'
    follow = cam.constraints.new('TRACK_TO')
    follow.track_axis,follow.up_axis,follow.target = 'TRACK_NEGATIVE_Z','UP_Y',aim
    animate(cam,data['camera'])
    animate(aim,data['camera'],2)
    ops = bpy.ops.mesh
    makers = dict(box=ops.primitive_cube_add,sphere=ops.primitive_uv_sphere_add,cylinder=ops.primitive_cylinder_add)
    for obj in data['objects']:
        makers[obj['shape']]()
        ob = bpy.context.object
        ob.name = obj['id']
        ob.dimensions = obj['size']
        mat = bpy.data.materials.new(ob.name)
        mat.diffuse_color = (*obj.get('rgb',[0.55]*3),1)
        ob.data.materials.append(mat)
        animate(ob,obj['keys'])
    for f in range(data['frames']):
        sc.frame_set(f)
        d = aim.location-cam.location
        check(d.length > 0.015 and math.hypot(d.x,d.y) > d.length*0.005, f'Camera at target or near a vertical flip on frame {f}')
    sc.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'layout.blend'))
    if render:
        (out/'frames').mkdir(exist_ok=True)
        for f in range(data['frames']):
            sc.frame_set(f)
            file = out/'frames'/f'{f:06d}.png'
            sc.render.filepath = str(file)
            bpy.ops.render.render(write_still=True)
            check(file.is_file() and file.stat().st_size>0, 'No output at frame '+str(f))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--audit', action='store_true',
                        help='Bake camera and moving props at each frame, save shot.json and report.csv')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    spec = json.loads(args.plan.read_text(encoding='utf-8-sig'))
    audit = None
    if args.audit or any(k in spec for k in ('ease', 'watch', 'occluders')):
        import runpy
        helpers = runpy.run_path(str(Path(__file__).resolve().with_name('bake_path.py')))
        spec, objects, watch, blockers = helpers['prepare'](spec)
        audit = helpers['write_audit'], objects, watch, blockers
    validate(spec)
    build(spec, args.out.resolve(), args.render, audit)
