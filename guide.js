const el=id=>document.getElementById(id);
const root=document.documentElement,params=new URLSearchParams(location.search);
let en=params.get('lang')==='en',dark=params.get('theme')==='dark',timer;
const paris=root.dataset.store==='paris';
const fmt=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0');
const today=new Date();
el('month').value=fmt(new Date(today.getFullYear(),today.getMonth()+(paris&&today.getDate()>25?1:0),1));
function range(){
  const m=el('month').value,valid=/^20\d\d-(0[1-9]|1[0-2])$/.test(m);
  document.querySelectorAll('[data-q]').forEach(node=>{
    node.textContent=valid?node.dataset.q.replace('{m}',m):(en?'Choose a valid period':'请先选择有效账期');
    node.nextElementSibling.disabled=!valid;
  });
  el('dates').textContent='';el('range').textContent='';
  if(!valid)return;
  const [y,n]=m.split('-').map(Number),end=new Date(y,n,0);
  el('dates').textContent=paris?fmt(new Date(y,n-2,1))+'-26 → '+m+'-25':m+'-01 → '+m+'-'+end.getDate();
  el('range').textContent=paris?(en?'Put receipts dated ':'请把 ')+m+'-26'+(en?' in period ':' 的单据归到 ')+fmt(new Date(y,n,1))+(en?'.':'。'):(en?'Match the calendar month on the document.':'按自然月归档，先对一遍单据日期。');
}
function apply(){
  root.lang=en?'en':'zh-CN';root.dataset.theme=dark?'dark':'light';
  el('lang').textContent=en?'中文':'EN';el('theme').textContent=dark?'LIGHT':'DARK';
  el('back').href='index.html?lang='+(en?'en':'zh')+'&theme='+(dark?'dark':'light');
  range();
}
el('lang').onclick=()=>{en=!en;apply()};
el('theme').onclick=()=>{dark=!dark;apply()};
el('month').oninput=()=>{document.querySelectorAll('#list input').forEach(c=>c.checked=false);range()};
el('print').onclick=()=>window.print();
let opened=[];
window.onbeforeprint=()=>{opened=[...document.querySelectorAll('details:not([open])')];opened.forEach(d=>d.open=true)};
window.onafterprint=()=>opened.forEach(d=>d.open=false);
document.querySelectorAll('.copy').forEach(btn=>btn.onclick=async()=>{
  const node=btn.previousElementSibling;
  let ok=false;
  try{await navigator.clipboard.writeText(node.textContent);ok=true}catch{
    const sel=getSelection();sel.selectAllChildren(node);
    try{ok=document.execCommand('copy')}catch{}
  }
  el('status').textContent=ok?(en?'Copied. Paste in the store assistant.':'已复制，请粘贴到门店助手'):(en?'Select the message and copy it.':'请选中问句手动复制');
  clearTimeout(timer);timer=setTimeout(()=>el('status').textContent='',2500);
});
apply();
