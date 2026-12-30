# Conner Ward via Opus 5.6 2026
"""Local silhouette, depth and normals for the 34 source frames. Scratch paths from the CEN-312 session."""
import cv2,numpy as np,sys,torch,time,os
from PIL import Image
W='/tmp/plaster/work/'
SETS={'side':list(range(169,186)),'front':list(range(96,113))}
if len(sys.argv)>1: SETS={k:[v[int(i)] for i in sys.argv[1].split(',')] for k,v in SETS.items()}
from rembg import new_session,remove
ses=new_session('birefnet-general')
def lift(im,m):
    # lift the red-lit body to a neutral, evenly exposed grey so nets see form, on flat light grey
    f=im.astype('float32')/255
    l=np.maximum(f[...,2],0.6*f[...,1]*(m>0.98)+0.4*f[...,0]); l=np.maximum(l,f[...,0])
    l=np.clip(l,0,1)**0.45
    a=m[...,None]
    body=np.stack([l*.92,l*.96,l],-1)
    return ((body*a+0.80*(1-a))*255).clip(0,255).astype('uint8')
t=time.time(); D={}
for S,fr in SETS.items():
    for k in fr:
        im=cv2.imread(f'/tmp/plaster/{S}/{k:03d}.png')
        if S=='front': im=cv2.resize(im,(1080,1920),interpolation=cv2.INTER_CUBIC)
        m=np.asarray(remove(Image.fromarray(im[...,::-1]),session=ses,only_mask=True)).astype('float32')/255
        cv2.imwrite(W+f'{S}_{k:03d}_m.png',(m*255).astype('uint8'))
        cv2.imwrite(W+f'{S}_{k:03d}_l.png',lift(im,m)); D[(S,k)]=1
print('mask',time.time()-t,flush=True); t=time.time()
from transformers import AutoImageProcessor,AutoModelForDepthEstimation
id='depth-anything/Depth-Anything-V2-Large-hf'
mod=AutoModelForDepthEstimation.from_pretrained(id).to('mps').eval()
mean=torch.tensor([.485,.456,.406])[:,None,None]; std=torch.tensor([.229,.224,.225])[:,None,None]
for (S,k) in D:
    im=cv2.imread(W+f'{S}_{k:03d}_l.png')[...,::-1]
    x=cv2.resize(im,(574,1022),interpolation=cv2.INTER_AREA)
    x=((torch.from_numpy(x.copy()).permute(2,0,1)/255.-mean)/std)[None].to('mps')
    with torch.no_grad(): d=mod(x).predicted_depth[0].float().cpu().numpy()
    np.save(W+f'{S}_{k:03d}_d.npy',d)
print('depth',time.time()-t,flush=True); t=time.time()
del mod
import diffusers
pipe=diffusers.MarigoldNormalsPipeline.from_pretrained('prs-eth/marigold-normals-v1-1',torch_dtype=torch.float32).to('mps')
pipe.set_progress_bar_config(disable=True)
for (S,k) in D:
    im=Image.open(W+f'{S}_{k:03d}_l.png').convert('RGB')
    g=torch.Generator('cpu').manual_seed(3)
    N=pipe(im,num_inference_steps=4,ensemble_size=1,processing_resolution=1024,generator=g).prediction[0]
    np.save(W+f'{S}_{k:03d}_n.npy',np.asarray(N).astype('float16'))
print('normals',time.time()-t)
