"""Build the account-free WASM inspector for a static host or GitHub Pages."""
import os
from pathlib import Path
import shutil
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
npm='npm.cmd' if os.name=='nt' else 'npm'
subprocess.run([npm,'run','build','--','--outDir','../output/static-build','--base','./'],cwd=ROOT,env={**os.environ,'VITE_STATIC_DEMO':'1'},check=True)
build=ROOT/'output/static-build'
docs=ROOT/'docs'
shutil.copy2(build/'inspector.html',docs/'index.html')
shutil.copy2(build/'browser.html',docs/'browser.html')
shutil.copy2(build/'neo4j/index.html',docs/'neo4j/index.html')
for folder in ['assets','licenses']:
    destination=(docs/folder).resolve()
    if not destination.is_relative_to(docs.resolve()):raise ValueError('Generated assets escaped docs/')
    if folder=='assets' and destination.exists():
        expected={f.name for f in (build/folder).iterdir() if f.is_file()}
        for old in destination.iterdir():
            if old.is_file() and old.name not in expected and re.fullmatch(r'.+-[A-Za-z0-9_-]{8}\.(js|css|wasm)',old.name):old.unlink()
    shutil.copytree(build/folder,docs/folder,dirs_exist_ok=True)
(docs/'.nojekyll').write_text('',encoding='utf-8')
print('Static Relate WASM demo built at docs/index.html. It embeds three labelled synthetic graphs; real predictions load from docs/graphs (scripts/publish_graphs.py).')
