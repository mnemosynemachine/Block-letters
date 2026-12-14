import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {makeHub} from './test-store.mjs';
const {hub}=makeHub();
const host=createServer(async(req,res)=>{try{if(['/Block-Letters-Words.txt','/bot-vocabulary.txt','/BOT-VOCABULARY-LICENSE.txt'].includes(req.url)){res.end(readFileSync(new URL('../docs'+req.url,import.meta.url)));return}let body=[];for await(const chunk of req)body.push(chunk);const request=new Request(`http://127.0.0.1:${process.env.PORT||8765}${req.url}`,{method:req.method,headers:req.headers,...(req.method==='GET'||req.method==='HEAD'?{}:{body:Buffer.concat(body)})});const result=await hub.fetch(request);res.writeHead(result.status,Object.fromEntries(result.headers));res.end(Buffer.from(await result.arrayBuffer()))}catch{res.writeHead(500);res.end('Error')}});host.listen(Number(process.env.PORT||8765),'127.0.0.1');
