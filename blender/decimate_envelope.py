"""Collapse the Tripo envelope to a web GLB and report its size."""

import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from decimate_decor_props import decimate_to, export_glb, join_import, shrink_images, tris

SRC = os.path.join(HERE, "props", "SM_Decor_Envelope.glb")
OUT = os.path.join(HERE, "props", "SM_Decor_Envelope_web.glb")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob, dropped = join_import(SRC, "SM_Decor_Envelope")
    before = tris(ob)
    after = decimate_to(ob, 12000)
    images = shrink_images(1024)
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    export_glb(ob, OUT)
    report = {
        "dropped": dropped,
        "tris_before": before,
        "tris_after": after,
        "images": images,
        "size": [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)],
        "bytes": os.path.getsize(OUT),
    }
    print("@@JSON@@" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
