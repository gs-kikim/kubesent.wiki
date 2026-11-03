import {spawn} from 'node:child_process';
import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const root=dirname(fileURLToPath(import.meta.url));
const out=join(root,'../.local/graph-model-review');await mkdir(out,{recursive:true});
const profile=await mkdtemp(join(tmpdir(),'kubescent-graph-browser-'));
const chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
let ws;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
try {
 let endpoint;
 for(let i=0;i<100;i++){try{const [port,path]=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).trim().split('\n');endpoint=`ws://127.0.0.1:${port}${path}`;break;}catch{await pause(100);}}
 assert(endpoint,'Chrome did not expose its debugging endpoint');
 ws=new WebSocket(endpoint);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
 let next=1,session;const pending=new Map();const exceptions=[];
 ws.addEventListener('message',event=>{const msg=JSON.parse(event.data);if(msg.method==='Runtime.exceptionThrown')exceptions.push(msg.params.exceptionDetails);if(pending.has(msg.id)){const task=pending.get(msg.id);pending.delete(msg.id);msg.error?task.reject(new Error(JSON.stringify(msg.error))):task.resolve(msg.result);}});
 const call=(method,params={},sid=session)=>new Promise((resolve,reject)=>{const id=next++;const timer=setTimeout(()=>{pending.delete(id);reject(new Error(`Timed out: ${method}`));},15000);pending.set(id,{resolve:v=>{clearTimeout(timer);resolve(v);},reject:e=>{clearTimeout(timer);reject(e);}});ws.send(JSON.stringify({id,method,params,...(sid?{sessionId:sid}:{})}));});
 const target=await call('Target.createTarget',{url:'about:blank'});session=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await call('Page.enable');await call('Runtime.enable');await call('Emulation.setDeviceMetricsOverride',{width:1500,height:1160,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(join(root,'graph-model.html')).href});
 const evaluate=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
 for(let i=0;i<100;i++){if(await evaluate('document.querySelectorAll("#graph .node").length > 0'))break;await pause(50);}
 const model=JSON.parse(await readFile(join(root,'graph-model.json'),'utf8'));const checks=[];
 for(const view of model.views){
  await evaluate(`document.querySelector('[data-view="${view.id}"]').click()`);await pause(80);
  const count=await evaluate('document.querySelectorAll("#graph .node").length');assert.equal(count,Object.keys(view.positions).length);
  assert.equal(await evaluate('document.querySelectorAll("#graph .edge").length'),view.edges.length);
  for(const name of Object.keys(view.positions)){
   await evaluate(`document.querySelector('[data-node="${name}"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`);
   assert.equal(await evaluate('document.getElementById("selection").textContent'),name);
   assert.equal(await evaluate('document.querySelectorAll("#fields tbody tr").length'),model.nodes[name].fields.length);
  }
  for(const e of view.edges){await evaluate(`document.querySelector('[data-edge="${e.id}"]').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`);assert.equal(await evaluate('document.getElementById("identity").textContent'),e.condition);}
  const collisions=await evaluate(`(()=>{const nodes=[...document.querySelectorAll('#graph .node')].map(n=>{const c=n.querySelector('circle');return {name:n.dataset.node,x:+c.getAttribute('cx'),y:+c.getAttribute('cy'),r:+c.getAttribute('r')}});const labels=[...document.querySelectorAll('#graph .edge-label')].map(t=>({id:t.parentElement.dataset.edge,b:t.getBBox()}));const hits=[];for(const l of labels)for(const n of nodes){const dx=n.x-Math.max(l.b.x,Math.min(n.x,l.b.x+l.b.width));const dy=n.y-Math.max(l.b.y,Math.min(n.y,l.b.y+l.b.height));if(Math.hypot(dx,dy)<n.r-2)hits.push({edge:l.id,node:n.name});}for(let i=0;i<labels.length;i++)for(let j=i+1;j<labels.length;j++){const a=labels[i].b,b=labels[j].b;if(a.x<b.x+b.width&&a.x+a.width>b.x&&a.y<b.y+b.height&&a.y+a.height>b.y)hits.push({edge:labels[i].id,other:labels[j].id});}return hits})()`);
  await evaluate(`document.querySelector('[data-node="${view.positions.Process?'Process':Object.keys(view.positions)[0]}"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`);
  const shot=await call('Page.captureScreenshot',{format:'png'});await writeFile(join(out,view.id+'.png'),Buffer.from(shot.data,'base64'));
  checks.push({view:view.id,nodes:count,edges:view.edges.length,collisions});
 }
 await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
 assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),'Page overflows mobile viewport');
 await evaluate(`view('runtime');document.querySelector('[data-node="Network"]').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`);assert.equal(await evaluate('document.getElementById("selection").textContent'),'Network');
 assert.equal(exceptions.length,0,'Browser JavaScript exceptions');
 const result={checks,interaction:'all nodes clicked and all edges keyboard-activated',mobile_page_overflow:false,javascript_exceptions:exceptions.length};
 await writeFile(join(out,'browser-check.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
 assert(checks.every(v=>v.collisions.length===0),'Diagram label collisions require repair');
} finally {
 if(ws)ws.close();chrome.kill('SIGTERM');await pause(200);await rm(profile,{recursive:true,force:true,maxRetries:5,retryDelay:200});
}
