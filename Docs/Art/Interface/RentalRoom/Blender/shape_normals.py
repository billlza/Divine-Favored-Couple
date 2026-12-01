"""Store normals in the point domain shared by UsdSkel expressions and native GPU skinning."""
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
import json
import numpy as np
from pxr import Usd, UsdGeom, UsdSkel, Vt, UsdUtils, Sdf


def normals(points, faces):
    values=np.zeros_like(points)
    for tri in faces:
        a,b,c=tri.T
        ns=np.cross(points[b]-points[a],points[c]-points[a])
        for indices in [a,b,c]: np.add.at(values,indices,ns)
    size=np.linalg.norm(values,axis=1)
    values/=np.maximum(size[:,None],1e-12)
    return values


def triangles(mesh):
    count=np.array(mesh.GetFaceVertexCountsAttr().Get(),dtype=int)
    indices=np.array(mesh.GetFaceVertexIndicesAttr().Get(),dtype=int)
    begin=np.cumsum(count)-count
    return [np.column_stack([indices[begin[count>i]],indices[begin[count>i]+i-1],indices[begin[count>i]+i]])
            for i in range(2,max(count))]


def corneal_interior(mesh):
    """Keep the optical surface inside the lid seam shared with the skin."""
    prim=mesh.GetPrim()
    attr=prim.GetAttribute('primvars:Corneal_normal')
    if not attr:
        return None
    optical=np.asarray(attr.Get(),dtype=np.float32)
    counts=np.asarray(mesh.GetFaceVertexCountsAttr().Get(),dtype=int)
    points=np.asarray(mesh.GetFaceVertexIndicesAttr().Get(),dtype=int)
    subset=prim.GetChild('Fitted_eyes_and_tear_film')
    if not subset:
        raise ValueError('Corneal normals have no fitted eye surface')
    eye_faces=np.zeros(len(counts),dtype=bool)
    eye_faces[np.asarray(UsdGeom.Subset(subset).GetIndicesAttr().Get(),dtype=int)]=True
    eye_corners=np.repeat(eye_faces,counts)
    interior=np.setdiff1d(points[eye_corners], points[~eye_corners])
    if not len(interior) or not np.allclose(np.linalg.norm(optical[interior],axis=1),1,atol=.002):
        raise ValueError('Invalid fitted corneal normal domain')
    return interior,optical[interior]


def write_normals(filename,verify_shared=False):
    filename=Path(filename).resolve()
    with TemporaryDirectory() as folder:
        root=Path(folder);layer=root/(filename.stem+'.usdc')
        with zipfile.ZipFile(filename) as archive: archive.extractall(root)
        scene=Usd.Stage.Open(str(layer)); fixed=0; manifest={}; binary=bytearray()
        meshes=sorted((p for p in scene.Traverse() if p.IsA(UsdGeom.Mesh)),key=lambda p:p.GetName())
        for prim in meshes:
            shapes=UsdSkel.BindingAPI(prim).GetBlendShapeTargetsRel().GetTargets()
            if not shapes:continue
            mesh=UsdGeom.Mesh(prim);points=np.array(mesh.GetPointsAttr().Get(),dtype=np.float32)
            faces=triangles(mesh);base=normals(points,faces)
            cornea=corneal_interior(mesh)
            if cornea is not None:
                indices,optical=cornea
                base[indices]=optical
            descriptors={}
            def store(key,values):
                descriptors[key]=len(binary)
                binary.extend(values.astype('<f4').tobytes())
            store('Basis',base)
            mesh.GetNormalsAttr().Set(Vt.Vec3fArray.FromNumpy(base))
            mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
            for target in sorted(shapes,key=lambda target:target.name):
                shape=UsdSkel.BlendShape(scene.GetPrimAtPath(target));delta=shape.GetOffsetsAttr().Get()
                raw=shape.GetPointIndicesAttr().Get()
                ix=np.array(raw,dtype=int) if raw is not None else np.arange(len(points))
                moved=points.copy();moved[ix]+=np.asarray(delta)
                shape_normals=normals(moved,faces)
                if cornea is not None and target.name != 'Blink':
                    shape_normals[indices]=optical
                store(target.name,shape_normals)
                ds=(shape_normals-base)[ix]
                shape.CreateNormalOffsetsAttr().Set(Vt.Vec3fArray.FromNumpy(ds))
            manifest[prim.GetName()]={'points':len(points),'offsets':descriptors}
            fixed+=1
        if fixed<2:raise ValueError('Missing deforming skin and eyelashes')
        scene.GetRootLayer().Save()
        output=root/'finished.usdz'
        if not UsdUtils.CreateNewUsdzPackage(Sdf.AssetPath(str(layer)),str(output)):
            raise IOError('Could not package the skinned model')
        import shutil
        data=filename.with_name('expression_normals.bin')
        table=filename.with_name('expression_normals.json')
        if verify_shared:
            if data.read_bytes()!=binary or json.loads(table.read_text())!=manifest:
                raise ValueError('Flute and hut expression mesh domains differ')
        else:
            data.write_bytes(binary)
            table.write_text(json.dumps(manifest,indent=2))
        shutil.copyfile(output,filename)
        print('Normal domains synchronized for',fixed,'meshes')
