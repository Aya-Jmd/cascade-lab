import {defineConfig} from 'vite';
import {resolve} from 'node:path';
export default defineConfig({root:'ui', build:{outDir:'../cascade/web',emptyOutDir:true,rollupOptions:{input:{main:resolve('ui/index.html'),inspector:resolve('ui/inspector.html')}}},worker:{format:'es'}});
