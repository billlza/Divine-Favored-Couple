"""Canonical wrist frame, original quads and UV seams of the licensed human base."""
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
BASE=ROOT/'LiQingran/Character3D/Authoring/Character/SourceAssets/body/data/3dobjs/base.obj'

def unit(v):
    return v/np.linalg.norm(v)

def hand_source():
    points,texcoords,faces,charts,joints=[],[],[],[],{}
    group=''
    for line in BASE.read_text().splitlines():
        if line.startswith('v '):points.append(tuple(map(float,line.split()[1:4])))
        elif line.startswith('vt '):texcoords.append(tuple(map(float,line.split()[1:3])))
        elif line.startswith('g '):group=line.split()[1]
        elif line.startswith('f ') and (group=='body' or group.startswith('joint-l-')):
            ids=[tok.split('/') for tok in line.split()[1:]]
            face=[int(i[0])-1 for i in ids]
            if group=='body':
                faces.append(face);charts.append([int(i[1])-1 for i in ids])
            else:joints.setdefault(group[8:],set()).update(face)
    points=np.asarray(points)*.1
    centers={name:points[list(ids)].mean(0) for name,ids in joints.items()}
    wrist=centers['hand']
    longitudinal=unit(centers['finger-3-1']-wrist)
    across=centers['finger-5-1']-centers['finger-2-1']
    across=unit(across-longitudinal*np.dot(across,longitudinal))
    axes=np.stack((across,longitudinal,np.cross(across,longitudinal)))
    local=(points-wrist)@axes.T
    keep=[i for i,f in enumerate(faces) if all(-.064<local[j,1] and np.linalg.norm(local[j])<.218 for j in f)]
    ids=sorted({v for i in keep for v in faces[i]});remap={v:i for i,v in enumerate(ids)}
    quads=[[remap[j] for j in faces[i]] for i in keep]
    texcoords=np.asarray(texcoords)
    uv=np.asarray([texcoords[charts[i]] for i in keep])
    fingers=np.array([[(centers[f'finger-{i}-{j}']-wrist)@axes.T for j in range(1,5)] for i in range(1,6)])
    return local[ids],quads,fingers,uv
