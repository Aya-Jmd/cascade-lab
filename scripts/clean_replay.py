"""Verify a fresh isolated installation using cached wheels and no package network."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--wheels',type=Path,required=True)
    args=p.parse_args()
    out=ROOT/'output';out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cascade-clean-',dir=out) as temp:
        clean=Path(temp)
        for folder in ['cascade','artifacts','scripts']:
            shutil.copytree(ROOT/folder,clean/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        shutil.copyfile(ROOT/'requirements-lock.txt',clean/'requirements-lock.txt')
        subprocess.run([sys.executable,'-m','venv',str(clean/'.venv')],check=True)
        python=clean/'.venv'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
        subprocess.run([str(python),'-m','pip','install','--no-index','--find-links',str(args.wheels.resolve()),'-r',str(clean/'requirements-lock.txt')],check=True,stdout=subprocess.DEVNULL)
        report=out/'clean-replay.json'
        subprocess.run([str(python),str(clean/'scripts/acceptance.py'),'--out',str(report)],cwd=clean,check=True)
        data=json.loads(report.read_text())
        data['installation']='fresh venv; --no-index; cached wheels only'
        data['network_guard']='socket audit rejects non-loopback connects in replay server'
        report.write_text(json.dumps(data,indent=2),encoding='utf-8')
        print('Fresh isolated installation and guarded offline replay PASS.')


if __name__=='__main__':main()
