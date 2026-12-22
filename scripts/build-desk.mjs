import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const a='android/src/main/assets/';
const modules=['legacy','catalog','muscle-labels','stats','share','exchange'].map(n=>read(a+n+'.js')).concat(read('desktop/desk.js'));
const notices=['LICENSE',a+'licenses/movekit.txt',a+'licenses/exercises-dataset.txt'].map(read).join('\n').replaceAll('&','&amp;').replaceAll('<','&lt;');
mkdirSync('build',{recursive:true});
writeFileSync('build/LaiYingDe-Desktop.html',read('desktop/index.html').replace('LICENSES',()=>notices)
  .replace('<!--modules-->',()=>modules.map(s=>'<script>'+s.replace(/<\/script/gi,'<\\/script')+'</script>').join('\n')));
