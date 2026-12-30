#!/usr/bin/env python3
# Conner Ward via Opus 5.6 2026
"""Bake 32 moments (16 profile + 16 frontal) into relief textures for index.html.
in : work dir with {side,front}_NNN_{m.png,l.png,d.npy,n.npy} (see infer.py)
out: H0..H3.webp (interior height), S.webp (signed distance), F.png (optical flow)

height = screened Poisson solve inside the silhouette: gradients from the surface normals
(large slopes compressed, as a relief carver does), pulled gently to the depth net so limbs
still pass in front of each other; then extended past the edge so filtering stays clean."""
import cv2, numpy as np, sys, os, torch
import scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, label
W, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
CW, CH, N = 640, 912, 16
FR = {'side': range(169, 185), 'front': range(96, 112)}
SR = 20.0                                   # sdf range, cell px
FMAX = 170.0                                # flow range, cell px

def biggest(m):
    lab, n = label(m); c = np.bincount(lab.ravel()); c[0] = 0; return lab == c.argmax()

def crop_affine(S, m, i):
    """full frame -> cell. Frontal runner grows and wanders: normalise it."""
    ys, xs = np.where(m > .5)
    if S == 'side':
        s = .565; return np.array([[s, 0, 6], [0, s, 12-300*s]], 'float32')
    return None

def solve(m, gx, gy, d, lam=0.0012):
    idx = -np.ones(m.shape, int); idx[m] = np.arange(m.sum()); n = m.sum()
    rows, cols, vals, b = [], [], [], []; e = 0
    for ax, g in ((1, gx), (0, gy)):
        a = idx[:, :-1] if ax else idx[:-1]; c = idx[:, 1:] if ax else idx[1:]
        gg = (g[:, :-1]+g[:, 1:])/2 if ax else (g[:-1]+g[1:])/2
        dd = d[:, 1:]-d[:, :-1] if ax else d[1:]-d[:-1]
        ok = (a >= 0) & (c >= 0); k = ok.sum()
        gg = np.where(np.abs(dd) > 0.018, dd*22, gg)      # true occlusion step seen by the depth net
        rows += [np.arange(e, e+k)]*2; cols += [a[ok], c[ok]]; vals += [-np.ones(k), np.ones(k)]
        b.append(gg[ok]); e += k
    A = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (e, n))
    M = A.T@A + lam*sp.eye(n); r = A.T@np.concatenate(b) + lam*(d[m]*60)
    x, _ = sla.cg(M, r, x0=d[m]*60, rtol=1e-4, maxiter=900)
    h = np.zeros(m.shape); h[m] = x; return h

def extend(a, m, steps=(2, 4, 8, 16, 40)):
    out = np.where(m, a, 0.); w = m.astype('float64')
    res = out.copy(); done = m.copy()
    for s in steps:
        ww = gf(w, s); v = gf(out, s)/np.maximum(ww, 1e-9); f = (~done) & (ww > .02)
        res[f] = v[f]; done |= f
    res[~done] = a[m].mean(); return res

H, SD, L = [], [], []
PACK = 'pack' in sys.argv[3:]                 # only redo the last step
for S, fr in ({} if PACK else FR).items():
    ks = list(fr); boxes = []
    for k in ks:
        m = cv2.imread(f'{W}/{S}_{k:03d}_m.png', 0) > 127; m = biggest(m); ys, xs = np.where(m)
        top = ys.min(); up = ys < top + .45*(ys.max()-top)
        boxes.append((top, ys.max(), xs[up].mean()))
    B = np.array(boxes, float); t = np.arange(len(ks))
    if S == 'front':                          # head height grows linearly with approach
        head = []
        for k in ks:
            m = biggest(cv2.imread(f'{W}/{S}_{k:03d}_m.png', 0) > 127)
            head.append(np.sqrt(m.sum()))
        ps = np.polyval(np.polyfit(t, head, 1), t); px = np.polyval(np.polyfit(t, B[:, 2], 1), t); py = np.polyval(np.polyfit(t, B[:, 0], 1), t)
    for i, k in enumerate(ks):
        b = f'{W}/{S}_{k:03d}'
        m = cv2.imread(b+'_m.png', 0).astype('float32')/255; l = cv2.imread(b+'_l.png'); hh, ww = m.shape
        d = cv2.resize(np.load(b+'_d.npy'), (ww, hh), interpolation=cv2.INTER_CUBIC)
        n = cv2.resize(np.load(b+'_n.npy').astype('float32'), (ww, hh), interpolation=cv2.INTER_CUBIC)
        if S == 'side': M = crop_affine(S, m, i)
        else:
            s = .555*(ps[0]/ps[i]); M = np.array([[s, 0, CW/2-px[i]*s], [0, s, 34-py[i]*s]], 'float32')
        wa = lambda a, bv=0: cv2.warpAffine(a, M, (CW, CH), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=bv)
        m = wa(m); d = wa(d); n = cv2.warpAffine(n, M, (CW, CH), flags=cv2.INTER_LINEAR); l = cv2.warpAffine(l, M, (CW, CH), borderValue=(204, 204, 204))
        mb = biggest(gf(m, 1.0) > .5)
        lo, hi = np.percentile(d[mb], [1, 99]); d = np.clip((d-lo)/(hi-lo), -.1, 1.1)
        nz = np.maximum(n[..., 2], .12); gx, gy = -n[..., 0]/nz, n[..., 1]/nz   # y down in image
        mag = np.hypot(gx, gy)+1e-6; c = 1.1*np.log1p(mag/1.1)/mag             # compress steep slopes
        h = solve(mb, gx*c, gy*c, d)
        H.append(extend(h, mb)); L.append(l)
        sm = gf(mb.astype('float32'), 1.1); mm = sm > .5
        sd = edt(mm)-edt(~mm); sd = gf(sd.astype('float32'), .8)
        if S == 'side': pass
        SD.append(np.clip(sd/SR, -1, 1))
        print(S, k, 'h', np.percentile(h[mb], [1, 50, 99]).round(1), flush=True)
if not PACK: np.savez_compressed(f'{W}/bake.npz', H=np.array(H, 'float32'), SD=np.array(SD, 'float32'))

# --- optical flow i->i+1 and i+1->i (cyclic), RAFT large, extended outside the body
if not PACK:
    import torchvision
    net = torchvision.models.optical_flow.raft_large(weights='DEFAULT').to('mps').eval()
    def raft(a, b):
        f = lambda x: (torch.from_numpy(x[..., ::-1].copy()).permute(2, 0, 1)[None].float()/127.5-1).to('mps')
        with torch.no_grad(): return net(f(a), f(b), num_flow_updates=20)[-1][0].permute(1, 2, 0).cpu().numpy()
    F = np.zeros((4*(CH//8), 8*(CW//8), 4), 'uint8'); mx = 0
    for q in range(32):
        st = q//16*16; j = st+(q-st+1) % 16; cell = []
        for a, b in ((q, j), (j, q)):
            f = raft(L[a], L[b]); mk = SD[a] > 0
            f = np.stack([cv2.resize(gf(extend(f[..., z], mk), 2.0).astype('float32'), (CW//8, CH//8), interpolation=cv2.INTER_AREA) for z in (0, 1)], -1)
            mx = max(mx, np.abs(f).max()); cell.append(np.clip(f/FMAX*127+128, 0, 255))
        r, c = divmod(q, 8); F[r*(CH//8):(r+1)*(CH//8), c*(CW//8):(c+1)*(CW//8)] = np.concatenate(cell, -1).round()
    print('max flow px', mx)
    # alpha is premultiplied by browsers: store the two halves side by side as RGB instead
    F2 = np.zeros((F.shape[0]*2, F.shape[1], 3), 'uint8'); F2[:F.shape[0], :, :2] = F[..., :2]; F2[F.shape[0]:, :, :2] = F[..., 2:]
    cv2.imwrite(f'{OUT}/F.png', F2[..., ::-1])

# --- pack. A smooth 1/8 size 16-bit base (B.png) plus what is left over, square-root companded so
# lossy webp errors land on edges and not on skin. One height scale per figure set.
from PIL import Image
z = np.load(f'{W}/bake.npz'); H, SD = z['H'], z['SD']
for s in (0, 16):
    ins = np.concatenate([H[i][SD[i] > 0] for i in range(s, s+16)]); lo, hi = np.percentile(ins, [.3, 99.8])
    H[s:s+16] = np.clip((H[s:s+16]-lo)/(hi-lo), 0, 1)
u8 = lambda a: (np.clip(a, 0, 1)*255).round().astype('uint8')
bs = [np.round(cv2.resize(cv2.GaussianBlur(h, (0, 0), 6), (CW//8, CH//8), interpolation=cv2.INTER_AREA)*65535) for h in H]
from scipy.ndimage import map_coordinates
gy, gx = np.meshgrid((np.arange(CH)+.5)/8-.5, (np.arange(CW)+.5)/8-.5, indexing='ij')
D = [h-map_coordinates(b/65535, [gy, gx], order=3, prefilter=False, mode='nearest') for h, b in zip(H, bs)]   # cubic b-spline, same in the shader
D = [.5+.5*np.sign(d)*np.sqrt(np.clip(np.abs(d)/.6, 0, 1)) for d in D]
b = np.vstack([np.hstack(bs[r*8:r*8+8]) for r in range(4)]).astype('int32')
Image.fromarray(np.stack([b >> 8, b & 255, b*0], -1).astype('uint8')).save(f'{OUT}/B.png', optimize=True)
for a in range(4):
    Image.fromarray(u8(np.vstack([np.hstack(D[a*8+r*4:a*8+r*4+4]) for r in (0, 1)]))).save(f'{OUT}/H{a}.webp', quality=88, method=6)
S2 = np.vstack([np.hstack([cv2.resize(SD[r*8+c], (CW//2, CH//2), interpolation=cv2.INTER_AREA) for c in range(8)]) for r in range(4)])
Image.fromarray(u8(S2*.5+.5)).save(f'{OUT}/S.webp', quality=95, method=6)
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(f'{OUT}/{f}'))
