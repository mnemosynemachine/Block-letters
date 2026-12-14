// Node's real SQLite engine implements the subset of the Durable Object storage API used by Hub.
// This is an adapter test, not workerd. Actual runtime tests run separately.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {Hub} from './hub.mjs';
export const env={CLIENT_ORIGIN:'https://mnemosynemachine.github.io'};
const house='\n'+readFileSync(new URL('../docs/Block-Letters-Words.txt',import.meta.url),'utf8').trimEnd()+'\n';
export const lexicon=kind=>kind==='BL'?w=>/^[A-Z]{2,15}$/.test(w)&&house.includes('\n'+w+'\n'):null;
export function makeHub(path=':memory:'){
 const db=new DatabaseSync(path),sockets=[];let alarm=null;
 const ctx={storage:{sql:{exec(q,...v){const rows=db.prepare(q).all(...v);return{toArray:()=>rows}}},transactionSync(fn){db.exec('BEGIN');try{const out=fn();db.exec('COMMIT');return out}catch(e){db.exec('ROLLBACK');throw e}},async setAlarm(t){alarm=t},async deleteAlarm(){alarm=null}},getWebSockets:()=>sockets,acceptWebSocket:ws=>sockets.push(ws)};
 return {hub:new Hub(ctx,env,lexicon),db,sockets,alarm:()=>alarm,close:()=>db.close()}
}
