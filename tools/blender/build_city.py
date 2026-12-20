"""Build the Chiro Moon city map, one district per file.

    python tools/blender/build_city.py kitaygorod            # bpy pip module
    blender -b --python tools/blender/build_city.py -- kitaygorod
    python tools/blender/build_city.py --each                # every district, one process each
    python tools/blender/build_city.py all                   # whole city in one scene (overview)

A district target writes assets/models/source/city/<name>.blend and
assets/models/city/districts/<name>.glb. "all" writes the combined
assets/models/source/city_map.blend and assets/models/city/city_map.glb.
Every district places itself in world space, so the district .glb files line
up when instanced together at the origin.
"""
import os, sys, subprocess, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
DISTRICTS = ["trade_center", "lil_sapporo", "bullshit", "strange", "nature", "new_otso",
             "what_in_the_hell_is_this", "kitaygorod", "furry_type_shi", "rabotyagi", "river"]

def main(argv):
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    if args == ["--each"]:
        for d in DISTRICTS:
            subprocess.run([sys.executable, os.path.abspath(__file__), d], check=True)
        return
    if len(args) != 1 or args[0] not in DISTRICTS + ["all"]:
        sys.exit("usage: build_city.py <%s|all|--each>" % "|".join(DISTRICTS))
    target = args[0]
    sys.path.insert(0, HERE)
    import bpy
    from city import core   # resets the scene and builds the shared materials
    for d in (DISTRICTS if target == "all" else [target]):
        core.seed(d)
        importlib.import_module("city.districts." + d).build()
    if target == "all":
        core.backdrop()
    core.night_world()
    if target == "all":
        blend, glb = os.path.join(core.SRC, "city_map.blend"), os.path.join(core.OUT, "city_map.glb")
    else:
        blend = os.path.join(core.SRC, "city", target + ".blend")
        glb = os.path.join(core.OUT, "districts", target + ".glb")
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    print(f"[{target}] objects: {len(meshes)} tris: {tris} materials: {len(bpy.data.materials)}")
    if os.environ.get("CITY_NO_SAVE"):
        return
    os.makedirs(os.path.dirname(blend), exist_ok=True); os.makedirs(os.path.dirname(glb), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    core.export_glb(glb)

if __name__ == "__main__":
    main(sys.argv)
