import { spawn, execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { existsSync, writeFileSync } from 'node:fs'
import { join,resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { SEED_REPORTS } from './web/src/relief/seedReports.ts'
import { INCIDENTS, SEED_OFFERS, GROUPS, GROUP_LABELS, CALLS } from './web/src/relief/data.ts'

process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const children = []
function stop(code=0) {
  for (const child of children) child.kill()
  process.exit(code)
}
process.on('disconnect',()=>stop())
process.on('SIGINT',()=>stop())
process.on('SIGTERM',()=>stop())
process.on('exit',()=>{for(const child of children) child.kill()})
function launch(program,args,cwd,extra={}) {
  const child = spawn(program,args,{cwd,env:{...process.env,...extra},stdio:'inherit',windowsHide:true})
  children.push(child)
  child.on('exit',code=>stop(code??1))
}
const py = resolve('discovery/.venv/Scripts/python.exe')
const live = process.argv.includes('--live')
if (live) console.log('Amazon Location enabled. Each supplier search may incur AWS charges.')
const java = execFileSync(py,['-c','import jdk4py; print(jdk4py.JAVA)'],{encoding:'utf8'}).trim()+'.exe'
const dir = join(process.env.LOCALAPPDATA,'Raahat','db')
const jar = join(dir,'DynamoDBLocal.jar')
if (!existsSync(jar)) throw Error('Install DynamoDB Local in '+dir)
writeFileSync('discovery/session.json',JSON.stringify({incidents:INCIDENTS.map(i=>i.id),groups:GROUPS,offers:SEED_OFFERS,labels:GROUP_LABELS,calls:CALLS,reports:SEED_REPORTS}))
const RELIEF_SECRET = randomBytes(32).toString('hex')
const env = {VITE_SHARED:'1',RAAHAT_LOCAL_AUTH:'1',RELIEF_SECRET}
const vite = resolve('web/node_modules/vite/bin/vite.js')
if (!process.argv.includes('--skip-build')) execFileSync(process.execPath,[vite,'build'],{cwd:'web',env:{...process.env,...env},stdio:'inherit'})
launch(java,['-Djava.library.path='+join(dir,'DynamoDBLocal_lib'),'-jar',jar,'-sharedDb','-disableTelemetry','-port','8766','-dbPath',dir,'-cors','http://127.0.0.1:8765'],dir)
launch(py,['-m','uvicorn','service:app','--host','127.0.0.1','--port','8765'],'discovery',{
  RELIEF_SECRET, RAAHAT_MODE:live?'live':'directory', RAAHAT_DIRECTORY:resolve('discovery/providers.json'),AWS_LAMBDA_FUNCTION_NAME:'',
  ...(live ? {RAAHAT_LOCATION_PROFILE:'raahat', AWS_REGION:'ap-south-1'} : {}),
})
for(let i=0;i<45;i++){
  await new Promise(r=>setTimeout(r,1000))
  try { if ((await fetch('http://127.0.0.1:8765/incidents')).ok) break } catch {}
  if(i===44) throw Error('Database startup failed')
}
launch(process.execPath,[vite,'preview','--host','127.0.0.1','--port','4188','--strictPort'],'web',env)
