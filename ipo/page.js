const $=i=>document.getElementById(i),B=document.body.dataset;
const ist=()=>new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),today=ist();
const roll=()=>{if(ist()!==today&&!/INPUT|SELECT/.test(document.activeElement.tagName))location.reload()};
setInterval(roll,6e4);addEventListener('visibilitychange',roll);
const gap=d=>Math.round((Date.parse(d)-Date.parse(today))/864e5),days=n=>n===1?'1 day':n+' days';
const long=d=>new Date(d+'T12:00:00').toLocaleDateString('en-IN',{weekday:'long',day:'numeric',month:'long'});
function now(){const o=B.open,c=B.close,a=B.allot,l=B.list;let st='Closed',t,big,d='';
 if(today<o){st='Upcoming';t='Applications open in';big=days(gap(o));d=long(o)}
 else if(today<=c){st='Open';t='Applications close';big=gap(c)?'in '+days(gap(c)):'today';d=long(c)}
 else if(a&&today<=a){t='Allotment';big=gap(a)?'in '+days(gap(a)):'today';d=long(a)}
 else if(l&&(today<l||(today===l&&!B.gain))){t='Listing';big=gap(l)?'in '+days(gap(l)):'today';d=long(l)}
 else if(l){st='Listed';t='Listing result';big=B.gain?(+B.gain>0?'+':'')+B.gain+'%':'Listed';d=B.gain?'Against the issue price, on '+long(l):'Listed on '+long(l)}
 else{t='Applications';big='Closed';d='Listing date is not announced yet'}
 $('st').textContent=st;$('st').className=st==='Open'?'live':'';$('when').textContent=t;$('big').textContent=big;$('date').textContent=d;
 document.querySelectorAll('.tl li[data-d]').forEach(li=>li.classList.toggle('done',li.dataset.d<=today))}
if(B.open)now();
const one=+B.one,lot=+B.lot,min=+B.min,sme=B.sme==='1',big=+B.big;
if($('n')){const set=v=>{const n=Math.min(500,Math.max(min,Math.floor(+v)||min));$('n').value=n;$('amt').textContent='\u20b9'+(n*one).toLocaleString('en-IN');
 $('info').textContent=n+(n>1?' lots, ':' lot, ')+(n*lot).toLocaleString('en-IN')+' shares'+(B.trust==='1'?'':', '+((n*one<=200000&&!sme)||(sme&&n===min)?'Retail':n<big?'Small HNI':'Big HNI'))};
 $('less').onclick=()=>set(+$('n').value-1);$('more').onclick=()=>set(+$('n').value+1);$('n').onchange=e=>set(e.target.value)}
addEventListener('click',e=>{const tip=e.target.closest('[data-tip]'),m=e.target.closest('[data-mode]');document.querySelector('.tip')?.remove();
 if(tip){const p=document.createElement('p');p.className='tip';p.setAttribute('role','status');p.textContent=tip.dataset.tip;document.body.append(p)}
 if(m){document.documentElement.dataset.theme=m.dataset.mode;try{localStorage.setItem('ipowise.theme',m.dataset.mode)}catch(x){}mode()}});
addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelector('.tip')?.remove()});
function mode(){document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===document.documentElement.dataset.theme))}
mode();
