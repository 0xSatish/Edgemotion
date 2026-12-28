import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const edge = fileURLToPath(new URL('../kit/edge.py',import.meta.url));
const child = spawnSync(process.env.PYTHON || 'python',[edge,'new',...process.argv.slice(2)],{stdio:'inherit'});
if(child.error) throw child.error;
process.exitCode = child.status ?? 1;
