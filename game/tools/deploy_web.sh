#!/usr/bin/env bash
# Builds the "Web" preset and prepares it for GitHub Pages (the gh-pages branch).
#
#   GODOT=godot game/tools/deploy_web.sh <gh-pages checkout dir>
#
# Then commit and push that directory. What it does, so every deploy loads cleanly:
# - no PWA service worker (preset "Web" has it off, and nothing here needs threads)
# - keeps tools/web/index.service.worker.js at its old URL: it retires the caching
#   worker one earlier deploy installed (see that file). Never delete it from gh-pages.
# - names the game data index-<commit>.pck and adds ?v=<commit> to the page's
#   scripts, so a browser can never mix files from two builds after a deploy.
# - splits the game data into 45 MB parts (GitHub refuses files over 100 MB); a small
#   script in index.html streams them back together as one file while it loads.
set -euo pipefail

GODOT=${GODOT:-godot}
DEST=${1:?usage: deploy_web.sh <gh-pages checkout dir>}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT="$ROOT/export/web"
VER=$(git -C "$ROOT" rev-parse --short HEAD)
if ! git -C "$ROOT" diff --quiet HEAD -- game; then VER="$VER-dirty"; fi

rm -rf "$OUT" && mkdir -p "$OUT"
"$GODOT" --headless --path "$ROOT/game" --import >/dev/null 2>&1 || true
"$GODOT" --headless --path "$ROOT/game" --export-release "Web" "$OUT/index.html"

mv "$OUT/index.pck" "$OUT/index-$VER.pck"
python3 - "$OUT/index.html" "$VER" <<'PY'
import json, os, re, sys
path, ver = sys.argv[1], sys.argv[2]
html = open(path).read()
m = re.search(r"const GODOT_CONFIG = (\{.*?\});", html)
cfg = json.loads(m.group(1))
assert "serviceWorker" not in cfg, "the Web preset must not export a PWA service worker"
pck = f"index-{ver}.pck"
cfg["mainPack"] = pck
cfg["fileSizes"][pck] = cfg["fileSizes"].pop("index.pck")
html = html.replace(m.group(0), "const GODOT_CONFIG = " + json.dumps(cfg, separators=(",", ":")) + ";")
html = html.replace('<script src="index.js"></script>', f'<script src="index.js?v={ver}"></script>')
assert f"index.js?v={ver}" in html

# split the data file and join the parts again in the page
PART = 45_000_000
full = os.path.join(os.path.dirname(path), pck)
parts = []
with open(full, "rb") as src:
    while chunk := src.read(PART):
        parts.append(f"{pck}.{len(parts):02d}")
        with open(os.path.join(os.path.dirname(path), parts[-1]), "wb") as dst:
            dst.write(chunk)
size = os.path.getsize(full)
assert size == cfg["fileSizes"][pck] == sum(os.path.getsize(os.path.join(os.path.dirname(path), p)) for p in parts)
os.remove(full)
JOIN = """<script>/* Kiana: the game data is stored in parts, see tools/deploy_web.sh */(function(){
const NAME=%s,PARTS=%s,PART=%d,SIZE=%d,real=window.fetch.bind(window);
window.fetch=function(input,init){
	const url=new URL(typeof input==='string'?input:(input.url||input),location.href);
	if(url.pathname.split('/').pop()!==NAME)return real(input,init);
	const open=async function(i,skip){
		const r=await real(new URL(PARTS[i],url).href,init);
		if(!r.ok)throw new Error('Could not load '+PARTS[i]+' ('+r.status+')');
		return {body:r.body.getReader(),skip:skip};
	};
	/* The engine retries a failed start by itself but ignores errors after that, so later
	   failures are retried here from the byte already reached, then shown to the player. */
	const fail=function(err){
		const box=document.getElementById('status'),note=document.getElementById('status-notice'),bar=document.getElementById('status-progress');
		if(box&&note){box.style.visibility='visible';note.style.display='block';note.textContent='The game could not finish downloading. Check your connection and reload the page.';}
		if(bar)bar.style.display='none';
		console.error(err);
	};
	return open(0,0).then(function(part){
		let i=0,got=0,tries=0;
		return new Response(new ReadableStream({
			async pull(out){
				for(;;){
					try{
						if(!part)part=await open(i,got);
						const step=await part.body.read();
						if(step.done){
							if(got<Math.min(PART,SIZE-i*PART))throw new Error(PARTS[i]+' ended early');
							if(++i>=PARTS.length){out.close();return;}
							part=null;got=0;tries=0;
							continue;
						}
						const drop=Math.min(part.skip,step.value.length);
						part.skip-=drop;
						if(drop===step.value.length)continue;
						const data=step.value.subarray(drop);
						got+=data.length;tries=0;
						out.enqueue(data);
						return;
					}catch(err){
						if(part)part.body.cancel().catch(function(){});
						part=null;
						if(++tries>=4){fail(err);out.error(err);return;}
						await new Promise(function(done){setTimeout(done,1000*tries);});
					}
				}
			},
			cancel(why){return part?part.body.cancel(why):undefined;}
		}),{headers:{'Content-Type':'application/octet-stream','Content-Length':String(SIZE)}});
	});
};
})();</script>
""" % (json.dumps(pck), json.dumps(parts), PART, size)
tag = f'<script src="index.js?v={ver}"></script>'
html = html.replace(tag, JOIN + tag)
open(path, "w").write(html)
PY
cp "$ROOT/game/tools/web/index.service.worker.js" "$OUT/"
touch "$OUT/.nojekyll"

# replace the site's files; old game data goes too
find "$DEST" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -a "$OUT/." "$DEST/"
echo "web build $VER ready in $DEST"
