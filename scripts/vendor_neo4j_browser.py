"""Install the official open-source Neo4j Browser release, unmodified, for the static demo.

Neo4j Browser is GPL-3.0. Its files stay together in docs/neo4j/ with its licence.
Usage: python scripts/vendor_neo4j_browser.py
"""
import hashlib
import io
import json
import re
import shutil
import tarfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = '2025.8.0'
URL = f'https://github.com/neo4j/neo4j-browser/releases/download/{VERSION}/neo4j-browser-{VERSION}.tgz'
SHA256 = '4ed8ca29a27519a79f7013258acbcb020649a7fef354e1e157c1dc8f0a83cef2'
TARGET = ROOT/'docs/neo4j'


def main():
    with urlopen(URL, timeout=120) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('The Neo4j Browser release does not match its pinned checksum')
    if TARGET.exists():
        shutil.rmtree(TARGET)
    scripts = []
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive.getmembers():
            name = member.name.removeprefix('package/')
            if not member.isfile() or not (name.startswith('dist/') or name in {'LICENSE', 'LICENSES.txt'}):
                continue
            content = archive.extractfile(member).read()
            if name == 'dist/index.html':
                # Our page replaces this one; it loads the same scripts in the same order.
                scripts = re.findall(r'<script src="([^"]+)"', content.decode('utf-8'))
                continue
            path = (TARGET/name.removeprefix('dist/')).resolve()
            if not path.is_relative_to(TARGET.resolve()):
                raise ValueError('Unexpected path in the release: '+member.name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if not scripts:
        raise ValueError('No scripts found in the release')
    record = {'name': 'Neo4j Browser', 'version': VERSION, 'license': 'GPL-3.0', 'release': URL, 'sha256': SHA256,
              'source': f'https://github.com/neo4j/neo4j-browser/tree/{VERSION}', 'scripts': scripts}
    (TARGET/'release.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(f'Neo4j Browser {VERSION} installed. Run scripts/build_static.py next.')


if __name__ == '__main__':
    main()
