"""Export the very same portrait rest mesh for the outdoor Metal renderer."""
import json
from pathlib import Path
import sys
import subprocess
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(ROOT/'LiQingran/Character3D/Authoring/RuntimeCharacter'))
from export_character import export


def write_walking_model(collection,rig,blend,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    # The rig, bind matrices and metre scale are inherited without any bone edits.
    base=ROOT/'Sources/DivineFavoredCoupleApp/Resources/LiQingran3D'
    motion=json.loads((base/'liqingran.rig.json').read_text())
    if [b.name for b in rig.data.bones]!=[b['name'] for b in motion['bones']]:
        raise ValueError('Walking skeleton differs from the performance skeleton')
    (output/'liqingran.rig.json').write_bytes((base/'liqingran.rig.json').read_bytes())
    objects=[o for o in collection.objects if o.type=='MESH' and o.get('group')]
    for obj in objects:
        if obj.data.shape_keys:
            basis = obj.data.shape_keys.reference_key
            rest = np.empty(3 * len(obj.data.vertices), dtype=np.float32)
            shaped = np.empty_like(rest)
            obj.data.vertices.foreach_get('co', rest)
            basis.data.foreach_get('co', shaped)
            if not np.allclose(rest, shaped, rtol=0, atol=1e-5):
                raise ValueError(f'Walking bind mesh differs from {obj.name}/{basis.name}')
        for mat in obj.data.materials:
            for node in mat.node_tree.nodes:
                if node.type!='TEX_IMAGE' or not node.image:continue
                name=node.image.name
                if node.image.packed_file:
                    (output/name).write_bytes(node.image.packed_file.data)
                else:
                    (output/name).write_bytes(Path(bpy.path.abspath(node.image.filepath)).read_bytes())
    export(objects,rig,motion,output,blend,head_source='520 portrait face fit; white robe character reference')
    author = ROOT / 'Docs/Art/Combat/SwordForms/build_sword_forms.py'
    subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                    '-P', str(author), '--', 'bake', '--runtime', str(output.resolve())], check=True)
    return json.loads((output/'liqingran.native.json').read_bytes())
