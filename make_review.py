from pathlib import Path
from html import escape
import csv
root=Path(__file__).resolve().parent
words=(root/'docs/Block-Letters-Words.txt').read_text().split()
pending=sorted((r['word'] for r in csv.DictReader((root/'review.csv').open())),key=lambda s:(len(s),s))
licenses='\n'.join((root/'docs'/name).read_text() for name in ['SCOWL-LICENSE','WORDNET-LICENSE'])
template="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>₿lock Letters · Word desk</title><style>
body{background:#111517;color:#f8f1df;font:17px/1.5 system-ui;margin:5vh auto;padding:0 5vw;max-width:720px}
b,summary{color:#ffae50}header{font-size:22px;font-weight:800}h1{font-size:clamp(32px,7vw,48px);line-height:1.1;letter-spacing:-1.6px;margin-bottom:14px}
p,small,footer{color:#b6c2c2}input,button{font:inherit;border:1px solid #405153;border-radius:10px;background:#202a2c;color:inherit;padding:10px 14px}
input{width:100%;box-sizing:border-box;font-size:24px;text-transform:uppercase;letter-spacing:2px}button,summary{cursor:pointer}
button:hover,button:focus,input:focus{border-color:#ffae50;outline:2px solid #ffae50}
output{display:block;font-weight:700;margin:16px 0;min-height:52px}nav,section{display:flex;flex-wrap:wrap;gap:8px}
section button{font:700 16px monospace;letter-spacing:1px}nav{margin:22px 0}nav button{background:#ffae50;color:#111517;font-weight:700}
footer{margin-top:34px;border-top:1px solid #405153;padding:16px 0;font-size:14px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style><header><b>₿</b>lock Letters</header>
<h1>Check a word</h1><p>@COUNT playable · @PENDING awaiting review<br>Independent house dictionary · No NWL rulings</p>
<input id="q" aria-label="Word" placeholder="Try QI" autocomplete="off" spellcheck="false" maxlength="30">
<output id="result" aria-live="polite"></output>
<nav><button id="play">Playable</button><button id="review">Awaiting review</button><button id="more">Next 20 →</button></nav>
<p id="caption"></p><section id="list"></section>
<footer>Type a prefix to narrow the results. Tap a word to check its status. Candidates can include names, abbreviations and sensitive language. Everything runs offline.
<details><summary>Sources and notices</summary>ENABLE1, SCOWL, Princeton WordNet and house edits.<pre>@LICENSES</pre></details></footer>
<script>
const by=id=>document.getElementById(id), q=by('q')
const playable='@WORDS'.split(' '), review='@QUEUE'.split(' ')
const yes=new Set(playable), maybe=new Set(review)
let pool=review,start=0
function show(){
 const w=q.value.trim().toUpperCase()
 const valid=/^[A-Z]{0,15}$/.test(w)
 by('result').textContent=!valid?'Use up to 15 letters from A to Z.':w.length<2?'Enter 2–15 letters to check a word.':w+' · '+(yes.has(w)?'Playable':maybe.has(w)?'Awaiting review · Out of play':'Absent from both lists')
 const hits=w?pool.filter(s=>s.startsWith(w)):pool
 if(start>=hits.length)start=0
 by('caption').textContent=(pool===review?'Awaiting review':'Playable')+' · '+(hits.length?(start+1)+'–'+Math.min(start+20,hits.length)+' of '+hits.length.toLocaleString():'No matches')
 by('more').disabled=hits.length<=20
 by('list').replaceChildren()
 for(const word of hits.slice(start,start+20)){
 const btn=document.createElement('button');btn.textContent=word
 btn.onclick=()=>{q.value=word;start=0;show()};by('list').append(btn)
 }
}
by('play').onclick=()=>{pool=playable;start=0;show()}
by('review').onclick=()=>{pool=review;start=0;show()}
by('more').onclick=()=>{start+=20;show()}
q.oninput=()=>{start=0;show()};show()
</script></html>"""
(root/'Word-Desk.html').write_text(template.replace('@COUNT',f'{len(words):,}').replace('@PENDING',f'{len(pending):,}').replace('@WORDS',' '.join(words)).replace('@QUEUE',' '.join(pending)).replace('@LICENSES',escape(licenses)))
