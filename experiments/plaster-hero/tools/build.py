#!/usr/bin/env python3
# Conner Ward via Opus 5.6 2026
"""Inline textures, fonts and poster into ../index.html.  python3 build.py TEXDIR"""
import base64, pathlib, re, sys
here = pathlib.Path(__file__).resolve().parent; tex = pathlib.Path(sys.argv[1])
b = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode() if pathlib.Path(p).exists() else ''
s = (here/'index.src.html').read_text()
fmax = re.search(r'^FMAX = ([\d.]+)', (here/'bake.py').read_text(), re.M).group(1)
if (tex/'fmax.txt').exists(): fmax = (tex/'fmax.txt').read_text().strip()   # flow range these textures were baked with
if len(sys.argv) > 2: fmax = sys.argv[2]
for k, v in {'INTRANET': b(here.parents[2]/'public/fonts/IntraNet.woff2'), 'SANS': b(here/'42dotSans-subset.woff2'), 'POSTER': b(here.parent/'poster.jpg'),
             'H': ','.join(f'"{b(tex/f"H{i}.webp")}"' for i in range(4)), 'S': b(tex/'S.webp'), 'B': b(tex/'B.png'), 'F': b(tex/'F.png'), 'FMAX': fmax}.items():
    s = s.replace('{{'+k+'}}', v)
(here.parent/'index.html').write_text(s); print('index.html', round(len(s)/1e6, 2), 'MB')
