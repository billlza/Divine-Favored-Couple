"""Convert real groom curves to bounded strand meshes for the native renderer."""
import math
import bpy
from mathutils import Vector


def tube(name, paths, radius, collection, material, sides=4, strand_radii=None, with_locks=False):
    vertices=[];faces=[];directions=[]
    if with_locks:
        from fringe_locks import append_locks
        append_locks(paths, vertices, faces, directions)
        # Solid locks carry the fringe at game distance. Keep discrete flyaways
        # wide enough to survive rasterisation along their outer profile.
        paths = paths[::5]
        strand_radii = [[1.75 * r for r in strand] for strand in strand_radii[::5]]
    for strand, points in enumerate(paths):
        points=[Vector(p) for p in points]
        start=len(vertices)
        for i,p in enumerate(points):
            tangent=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            axis=tangent.cross(Vector((0,1,0)))
            if axis.length<.01:axis=tangent.cross(Vector((1,0,0)))
            axis.normalize();other=tangent.cross(axis).normalized()
            r = (strand_radii[strand][i] if strand_radii is not None
                 else radius * (.18 + .82 * min(1, (len(points) - i) / 3)))
            for k in range(sides):
                a=2*math.pi*k/sides
                vertices.append(p+r*(axis*math.cos(a)+other*math.sin(a)))
                directions.append(tangent)
            if i:
                for k in range(sides):
                    a=start+(i-1)*sides+k;b=start+(i-1)*sides+(k+1)%sides
                    faces.append((a,b,b+sides,a+sides))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    mesh.materials.append(material)
    for p in mesh.polygons:p.use_smooth=True
    flow = mesh.attributes.new('Strand direction', 'FLOAT_VECTOR', 'POINT')
    import numpy as np
    flow.data.foreach_set('vector', np.asarray(directions, dtype=np.float32).ravel())
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    return obj


def convert_groom(source, collection, transform):
    from character_source import material
    data=source.data
    count=len(data.curves)
    maximum=350 if source.name.startswith(('Length fibers','Continuous scalp')) else 95
    step=max(1,math.ceil(count/maximum))
    paths=[]
    radii=[]
    to_character = transform @ source.matrix_world
    # A retained strand represents a cluster. Preserve its cross-sectional area
    # while following the original root-to-tip taper along the sampled path.
    radius_scale = to_character.to_scale().x * math.sqrt(step)
    for i in range(0,count,step):
        curve=data.curves[i]
        points=list(curve.points)
        sample=max(1,len(points)//15)
        samples = list(range(0, len(points), sample))
        if samples[-1] != len(points) - 1:
            samples.append(len(points) - 1)
        paths.append([to_character @ points[j].position for j in samples])
        radii.append([points[j].radius * radius_scale for j in samples])
    mat=material('Strands '+source.name,(.016,.011,.009),.49)
    return tube(source.name, paths, 0, collection, mat, strand_radii=radii,
                with_locks=source.name.startswith('Fringe lock'))


def transfer_flow(collection):
    """Continue the comb direction of real fibres across the solid scalp and bun."""
    from mathutils.kdtree import KDTree
    import numpy as np
    hair = [o for o in collection.objects if o.get('group') == 'hair']
    guides, directions = [], []
    for obj in hair:
        attr = obj.data.attributes.get('Strand direction')
        if attr is not None:
            for i in range(0, len(obj.data.vertices), 16):
                guides.append(obj.data.vertices[i].co.copy())
                directions.append(attr.data[i].vector[:])
    tree = KDTree(len(guides))
    for i, co in enumerate(guides):
        tree.insert(co, i)
    tree.balance()
    for obj in hair:
        if obj.data.attributes.get('Strand direction') is None:
            values = [directions[tree.find(v.co)[1]] for v in obj.data.vertices]
            flow = obj.data.attributes.new('Strand direction', 'FLOAT_VECTOR', 'POINT')
            flow.data.foreach_set('vector', np.asarray(values, dtype=np.float32).ravel())
