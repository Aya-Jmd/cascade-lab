import {defineConfig} from 'vite';
import {resolve} from 'node:path';
import {statSync} from 'node:fs';
const engineBytes=statSync(resolve('node_modules/@relate/relate-wasm/relate_bg.wasm')).size;
export default defineConfig({root:'ui', define:{__ENGINE_BYTES__:engineBytes}, build:{outDir:'../cascade/web',emptyOutDir:true,rollupOptions:{input:{main:resolve('ui/index.html'),inspector:resolve('ui/inspector.html')}}},worker:{format:'es'}});
