"""Download raw elevation samples from the AWS Terrain Tiles public archive.
References and redistribution details in README.md. Values are metres, never a rendered picture."""
from pathlib import Path
import gzip,math,subprocess
import numpy as np
from scipy.ndimage import affine_transform
def read(lat,lon):
    tile=f'N{lat:02d}E{lon:03d}'
    f=Path(tile+'.gz')
    if not f.exists():
        subprocess.run(['curl','-fL','--retry','3',f'https://s3.amazonaws.com/elevation-tiles-prod/skadi/N{lat:02d}/{tile}.hgt.gz','-o',str(f)],check=True)
    return np.frombuffer(gzip.open(f,'rb').read(),dtype='>i2').reshape(3601,3601)
def extract(name,src,x,y,lat,rot,spacing,width):
    a=math.radians(rot)
    b,d=math.cos(a),math.sin(a)
    mt=np.array([[-b,d],[d,b]])*spacing/(111200/3600)
    mt[1]/=math.cos(math.radians(lat))
    cam=np.array([y,x])
    src=src.astype('f4')
    out=affine_transform(src,mt,offset=cam-mt@np.array([width/2-.5,width/2-.5]),output_shape=(width,width),order=3,mode='reflect')
    np.save(name,out)
    print(name,out.min(),out.max(),out[width//2,width//2])
if __name__=='__main__':
    high=np.block([[read(28,86)[:-1,:-1],read(28,87)[:-1,:-1]],[read(27,86)[:-1,:-1],read(27,87)[:-1,:-1]]])
    extract('summit',high,3334,3600+69,27.98,-6,16,4096)
