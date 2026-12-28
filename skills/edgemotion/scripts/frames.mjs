import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {readFileSync} from 'node:fs';
const [, , cmd, ...args] = process.argv;
if(cmd==='library'){
  console.log(readFileSync(new URL('../references/motion.md',import.meta.url),'utf8'));
}else{
  const edge = fileURLToPath(new URL('../kit/edge.py',import.meta.url));
  const child = spawnSync(process.env.PYTHON || 'python',
    [edge,cmd || '--help',...args.filter(a=>a!=='--full')],{stdio:'inherit'});
  if(child.error) throw child.error;
  process.exitCode = child.status ?? 1;
}
