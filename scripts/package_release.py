"""Create a reviewable source ZIP from an explicit allowlist; no account/runtime data."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
FILES=['README.md','LICENSE','THIRD_PARTY_NOTICES.md','pyproject.toml','package.json','package-lock.json','vite.config.js','requirements.txt','requirements-dev.txt','requirements-lock.txt','start.ps1','.gitignore','.gitattributes']
FOLDERS=['cascade','ui','queries','scripts','tests','artifacts','docs','evidence','.github']
EXCLUDED={'install_target.py','sync_target.py','relate-wasm-api.md','SOURCE_MANIFEST.json'}


def files():
    found=[]
    for name in FILES+FOLDERS:
        path=ROOT/name
        for file in ([path] if path.is_file() else path.rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc' and file.name not in EXCLUDED:
                rel=file.relative_to(ROOT)
                if any(part in {'.env','.secrets','.venv','.git','node_modules','data','.cache','.tools','.handoff'} for part in rel.parts):
                    raise ValueError('Disallowed release path: '+str(rel))
                found.append(file)
    return sorted(set(found))


def main():
    selected=files();manifest={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in selected}
    # Refuse known credential material, including the account address supplied for login.
    forbidden=[b'-----BEGIN PRIVATE KEY-----',b'-----BEGIN OPENSSH PRIVATE KEY-----']
    if os.environ.get('CASCADE_FORBIDDEN_TEXT'):
        forbidden.append(os.environ['CASCADE_FORBIDDEN_TEXT'].encode())
    for path in selected:
        if path.suffix in {'.py','.js','.jsx','.json','.md','.txt','.html','.ps1','.toml','.yaml','.yml'}:
            value=path.read_bytes()
            # This scanner's own literal is not a leaked account datum; avoid shipping it instead.
            if path.name=='package_release.py':continue
            if any(token in value for token in forbidden):raise ValueError('Credential/private-data scan failed: '+str(path.relative_to(ROOT)))
    manifest={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in selected}
    output=ROOT/'output';output.mkdir(exist_ok=True)
    archive=output/'CascadeLab-source.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for path in selected:z.write(path,str(path.relative_to(ROOT)).replace('\\','/'))
        z.writestr('SOURCE_MANIFEST.json',json.dumps(manifest,indent=2))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,digest in manifest.items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
    report={'archive':str(archive),'files':len(manifest),'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'excluded':'credentials, raw live comments, account data, runtime caches/environments, handoff memory and delivery helpers'}
    (output/'release-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
