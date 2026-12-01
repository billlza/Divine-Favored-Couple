"""Crop the hand UVs from the MakeHuman System Assets CC0 archive (see README)."""
import argparse
import io
import json
import zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from hand_topology import HERE, hand_source


def main():
    parser=argparse.ArgumentParser();parser.add_argument('archive',type=Path)
    args=parser.parse_args();coords=hand_source()[3].reshape(-1,2)
    with zipfile.ZipFile(args.archive) as archive:
        for sex,name in [('male','ChenHand'),('female','QingranHand')]:
            key=f'skins/young_asian_{sex}/young_lightskinned_{sex}_diffuse3.png'
            image=Image.open(io.BytesIO(archive.read(key))).convert('RGB');w,h=image.size
            lo=np.floor(coords.min(0)*[w,h]).astype(int)-4;hi=np.ceil(coords.max(0)*[w,h]).astype(int)+4
            crop=image.crop((lo[0],h-hi[1],hi[0],h-lo[1]))
            if sex=='female':
                rgb=np.asarray(crop)*.54+np.array([242,225,229])*.46
                crop=Image.fromarray(rgb.clip(0,255).astype('uint8'))
            crop.save(HERE/(name+'Albedo.png'))
            light=crop.convert('L')
            relief=(np.asarray(light).astype(float)-np.asarray(light.filter(ImageFilter.GaussianBlur(2))).astype(float))/255
            dy,dx=np.gradient(relief);norm=np.dstack((-dx*1.9,dy*1.9,np.ones(relief.shape)))
            norm/=np.linalg.norm(norm,axis=2)[:,:,None]
            Image.fromarray(np.uint8((norm*.5+.5)*255)).save(HERE/(name+'Detail.png'))
            (HERE/'HandUV.json').write_text(json.dumps(dict(min=(lo/[w,h]).tolist(),max=(hi/[w,h]).tolist()),indent=2)+'\n')

if __name__=='__main__':main()
