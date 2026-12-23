// stdin: [{t, codes, clean, score}]. Runs the page's own accept.js on what the font reported.
const fs=require('fs');const X=new Function(fs.readFileSync('accept.js','utf8')+';return{marksOf,editOf,acceptAll,isFix,JOIN}')();
const{READ,rows}=JSON.parse(fs.readFileSync(0,'utf8'));const flat=s=>s.replace(/[”"]/g,'"');
process.stdout.write(JSON.stringify(rows.map(r=>{const m=X.marksOf(r.t,r.codes,READ);return{same:flat(X.acceptAll(r.t,m,x=>x.kind!=='ask'))===flat(r.clean),got:X.acceptAll(r.t,m),red:m.filter(X.isFix).length,blue:m.filter(x=>!X.isFix(x)).length,marks:m.map(x=>({...x,at:x.at??x.a,edit:X.editOf(r.t,x)}))}})));
