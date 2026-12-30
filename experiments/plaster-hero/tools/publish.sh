#!/bin/bash
# Conner Ward via Claude Code 2026 | Publish the prototype to https://bas-plaster-hero.pages.dev (own Cloudflare Pages project, hidden from search engines). bas.run is not touched.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); out=$(mktemp -d)/bas-plaster-hero; mkdir -p "$out"; cp "$here/poster.jpg" "$out/"
python3 - "$here/index.html" "$out/index.html" <<'P'
import sys,re
s=open(sys.argv[1]).read(); s=re.sub(r'<!--.*?-->\n?','',s[:1200],flags=re.S)+s[1200:]; m='<title>BAS</title>'; assert s.count(m)==1
s=s.replace(m,'''<title>BAS: plaster hero (prototype)</title>
<meta name="robots" content="noindex,nofollow">
<meta name="description" content="A single runner, broken across depth.">
<meta property="og:title" content="BAS: plaster hero (prototype)">
<meta property="og:description" content="A single runner, broken across depth. Move the pointer, then scroll.">
<meta property="og:image" content="https://bas-plaster-hero.pages.dev/poster.jpg">
<meta name="twitter:card" content="summary_large_image">''')
open(sys.argv[2],'w').write(s)
P
printf '/*\n  X-Robots-Tag: noindex, nofollow\n' > "$out/_headers"
set -a; eval "$(grep -E '^CLOUDFLARE_(ACCOUNT_ID|API_TOKEN)=' ~/dev/central/.env)"; set +a
cd "$out" && ~/dev/central-wiki-v2-local/node_modules/.bin/wrangler pages deploy . --project-name=bas-plaster-hero --branch=main --commit-dirty=true | tail -1
