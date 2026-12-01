"""Build the full-body scene character without mutating reviewed input files."""
import argparse
from pathlib import Path
import sys
import math
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from character_source import PORTRAIT,assemble
from character_rig import bind,export_rig,pose
from export_character import export


def camera(scene,collection,name,location,target,scale):
    data=bpy.data.cameras.new(name);data.type='ORTHO';data.ortho_scale=scale
    obj=bpy.data.objects.new(name,data);collection.objects.link(obj)
    obj.location=location;obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=obj


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    source=output/'LiQingran_FullBody.blend'
    if source.exists():raise FileExistsError(source)
    bpy.ops.wm.open_mainfile(filepath=str(PORTRAIT));scene=bpy.context.scene
    character=bpy.data.collections.new('LiQingran full body');scene.collection.children.link(character)
    objects=assemble(scene,character,output)
    rig,definitions=bind(objects,character)
    animations=export_rig(rig,output)
    inspection=bpy.data.collections.new('Full body review');scene.collection.children.link(inspection)
    for obj in bpy.data.objects:
        if obj.type=='LIGHT':obj.hide_render=True
    for name,loc,energy,size in [('Key',(-3,-4,5),450,4),('Fill',(3,-2,3),180,3),('Rim',(0,3,4),380,3)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size
        obj=bpy.data.objects.new(name,data);inspection.objects.link(obj);obj.location=loc
        obj.rotation_euler=(Vector((0,0,1.0))-obj.location).to_track_quat('-Z','Y').to_euler()
    camera(scene,inspection,'Full body three quarter',(2.5,-6,2.4),(0,0,.91),1.98)
    scene.world.color=(.12,.12,.12)
    scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
    scene.render.resolution_x=900;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    bpy.context.preferences.filepaths.save_version=0
    # The render uses actual skinning. Runtime buffers remain in bind pose.
    pose(rig,0,False)
    scene['character_scope']='Full body, reviewed face, skinned DCC mesh, idle and walk; no MetaHuman/DNA claim.'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
    export(objects,rig,animations,output,source)
    scene.render.filepath=str(output/'FullBody_three_quarter.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':main()
