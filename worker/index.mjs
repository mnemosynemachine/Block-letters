import {DurableObject} from 'cloudflare:workers';
import words from '../docs/Block-Letters-Words.txt';
import {Hub,allowed,reply} from './hub.mjs';
// Search exact lines in the bundled immutable lexicon; avoid parsing 184k entries on cold start.
const house='\n'+words.trimEnd()+'\n';
const lexicon=kind=>kind==='BL'?word=>/^[A-Z]{2,15}$/.test(word)&&house.includes('\n'+word+'\n'):null;
export class GameHub extends DurableObject {
 constructor(ctx,env){super(ctx,env);this.hub=new Hub(ctx,env,lexicon)}
 fetch(req){return this.hub.fetch(req)}
 alarm(){return this.hub.alarm()}
 webSocketMessage(ws,message){return this.hub.webSocketMessage(ws,message)}
 webSocketClose(ws,code,reason){return this.hub.webSocketClose(ws,code,reason)}
 webSocketError(ws){return this.hub.webSocketError(ws)}
}
export default {async fetch(req,env){try{if(!allowed(req,env))return reply(req,env,403,{error:'Origin denied.'});const path=new URL(req.url).pathname;if(!['/game','/healthz','/ws'].includes(path))return reply(req,env,404,{error:'Not found.'});if(req.method==='OPTIONS')return reply(req,env,204,null);return await env.HUB.get(env.HUB.idFromName('block-letters-v1')).fetch(req)}catch{return reply(req,env,503,{error:'Service unavailable. Retry shortly.'})}}};
