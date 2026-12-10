import {defineConfig} from 'vite';
import {resolve} from 'node:path';
import {readFileSync,statSync} from 'node:fs';
const engineBytes=statSync(resolve('node_modules/@relate/relate-wasm/relate_bg.wasm')).size;
const input={main:resolve('ui/index.html'),inspector:resolve('ui/inspector.html')};
const define={__ENGINE_BYTES__:engineBytes};
// Neo4j Browser is hosted only with the static demo (scripts/vendor_neo4j_browser.py).
if(process.env.VITE_STATIC_DEMO==='1'){
 input.browser=resolve('ui/browser.html');input.neo4j=resolve('ui/neo4j/index.html');
 define.__NEO4J_BROWSER_FILES__=JSON.stringify(JSON.parse(readFileSync(resolve('docs/neo4j/release.json'))).scripts);
}
export default defineConfig({root:'ui', define, build:{outDir:'../cascade/web',emptyOutDir:true,rollupOptions:{input}},worker:{format:'es'}});
