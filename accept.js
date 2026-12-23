// The font's read-out (ss08) gives each character a width that spells a number. The last digit says how the character is marked:
// 1 struck, 2 questioned, 3 space to close up, 4 missing comma, 5 hyphen to a space, 6 thousands comma. The rest is an entry in READ.
const FILLER=/^(just|actually|very|really|basically|simply|truly|literally|definitely|quite)$/i;
function marksOf(t,codes,READ){const out=[];let a=-1;
 for(let i=0;i<t.length;i++){const c=codes[i]||0,d=c%10,r=READ[(c-d)/10-1];
  if(d===1||d===2){if(a<0)a=i;if(r){out.push({a,z:i+1,kind:r[0],group:r[1],to:r[2]});a=-1}continue}
  a=-1;
  if(d===3)out.push({a:i,z:i+1,kind:'close',group:7,to:''});
  if(d===4)out.push({a:i,z:i+1,kind:'comma',group:8,to:', '});
  if(d===5)out.push({a:i,z:i+1,kind:'fix',group:3,to:' '});
  if(d===6){let b=i,z=i+1;while(/\d/.test(t[b-1]||''))b--;while(/\d/.test(t[z]||''))z++;out.push({a:b,z,at:i,kind:'fix',group:2,to:t.slice(b,i+1)+','+t.slice(i+1,z)})}}
 // a dash with a space on each side is one mark
 for(let i=0;i<out.length;i++){const m=out[i],n=out[i+1],o=out[i+2];if(m.kind!=='close')continue;
  if(n?.kind==='close'&&n.a===m.z+1&&t[m.z]==='—')out.splice(i,2,{a:m.a,z:n.z,kind:'fix',group:7,to:'—'});
  else if(n?.to==='—'&&n.a===m.z&&o?.kind==='close'&&o.a===n.z)out.splice(i,3,{a:m.a,z:o.z,kind:'fix',group:7,to:'—'})}
 return out}
const isFix=m=>m.kind!=='ask'&&m.kind!=='comma';
// what accepting a mark does to the text: replace a..z with s. null when the font only asks.
function editOf(t,m){let{a,z,to}=m;const word=t.slice(a,z);
 if(m.kind==='ask'){if(!FILLER.test(word))return null;if(t[z]!==' ')return t[a-1]===' '?[a-1,z,'']:[a,z,'']}
 if(m.kind==='cut'||m.kind==='cap'||m.kind==='ask'){if(t[z]===' ')z++;const up=m.kind==='cap'||(m.kind==='ask'&&/^[A-Z]/.test(word));return up&&/[a-z]/.test(t[z]||'')?[a,z+1,t[z].toUpperCase()]:[a,z,'']}
 return[a,z,word.includes('"')?to.replace('”','"'):to]}
// right to left, so earlier positions stay true and a cut can capitalize a word that was itself just fixed
const acceptAll=(t,marks,which=isFix)=>marks.filter(which).reduceRight((s,m)=>{const[a,z,x]=editOf(s,m);return s.slice(0,a)+x+s.slice(z)},t);
// letting a mark stand puts an invisible character in front of it. Phrases can overlap ("in the example above", "the example above"),
// so look again and cover whatever is still marked inside the same words. Returns the new text.
const JOIN='\u2060';
function standIn(t,m,read){let a=m.at??m.a,z=m.z;for(let n=0;n<5;n++){t=t.slice(0,a)+JOIN+t.slice(a);z++;const x=read(t).find(x=>x.a>=m.a&&x.z<=z&&(x.kind===m.kind||n));if(!x)break;a=x.at??x.a}return t}
