const $ = id => document.getElementById(id);
let lastEvidence = null;
let activeQuestion = '';
const text = (tag, value, className) => { const el = document.createElement(tag); el.textContent = value; if(className) el.className=className; return el; };
const format = value => typeof value === 'number' ? value.toLocaleString('en-US', {maximumFractionDigits:2}) : value ?? 'NULL';

async function run(edited=false) {
  const question = edited ? activeQuestion : $('question').value.trim();
  if(!question) return;
  if(edited && !activeQuestion) return;
  $('run').disabled=true; $('validate').disabled=true; $('export').disabled=true;
  $('status').textContent='Running'; $('status').className='status neutral';
  $('checks').replaceChildren(); $('result').replaceChildren();
  $('answer').replaceChildren(text('p','Resolving the metric and checking the query…','muted'));
  try {
    const body={question,mode:$('mode').value};
    if(edited) body.candidate_sql=$('sql').value;
    const response=await fetch('/api/query',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const data=await response.json();
    if(!response.ok) throw new Error(data.error || 'Request failed.');
    activeQuestion=question; lastEvidence={question,...data};
    $('status').textContent=data.status; $('status').className='status '+data.status;
    $('answer').replaceChildren(text('h2',data.title || (data.status==='clarify'?'A little more precision.':'Query stopped.')),text('p',data.message,'muted'));
    for(const c of data.checks || []) {
      const row=text('div','','check'); row.append(text('span',c.status==='pass'?'✓':'×',c.status));
      const copy=text('div',c.name);copy.append(text('small',c.detail));row.append(copy);$('checks').append(row);
    }
    if(data.sql) { $('sql').value=data.sql; $('reference').textContent=data.reference_sql || 'No result contract executed.'; }
    else { $('sql').value=''; $('reference').textContent='No reviewed contract selected.'; }
    if(data.status==='verified') renderResult(data);
    if(data.assumptions) {const list=text('ul','');for(const a of data.assumptions)list.append(text('li',a));$('result').append(list);}
    if(data.elapsed_ms!=null)$('result').append(text('p',`End to end ${format(data.elapsed_ms)} ms · SQL ${format(data.execution_ms)} ms · ${data.mode==='baseline'?'Deterministic baseline':'Local LLM'} · ${data.tables.join(', ')}`,'timing'));
    $('export').disabled=false;
  } catch(error) {
    $('status').textContent='Error';$('status').className='status error';$('answer').replaceChildren(text('p',error.message,'error-copy'));
  } finally { $('run').disabled=false;$('validate').disabled=false; }
}
function renderResult(data) {
  const {columns,rows}=data;
  if(rows.length===1 && columns.length===1) {
    $('result').append(text('div',format(rows[0][0]),'metric'),text('div',columns[0].replaceAll('_',' '),'unit'));
  } else {
    if(data.chart==='bar' && rows.length<=20 && rows.every(r=>typeof r[1]==='number' && r[1]>=0)) {
      const chart=text('div','','bars');chart.setAttribute('role','img');chart.setAttribute('aria-label',columns[1].replaceAll('_',' ')+' by '+columns[0]);
      const max=Math.max(...rows.map(r=>r[1]),1);
      for(const row of rows) {const line=text('div','','bar-row');const track=text('div','','track');const bar=text('div','','bar');bar.style.setProperty('--amount',`${100*row[1]/max}%`);track.append(bar);line.append(text('span',row[0]),track,text('span',format(row[1]),'bar-value'));chart.append(line);}
      $('result').append(chart);
    }
    const wrapper=text('div','','table-wrap'),table=document.createElement('table'),head=document.createElement('thead'),tr=document.createElement('tr');
    columns.forEach(c=>{const th=text('th',c.replaceAll('_',' '));th.scope='col';tr.append(th);});head.append(tr);table.append(head);
    const tbody=document.createElement('tbody');rows.forEach(row=>{const tr=document.createElement('tr');row.forEach(v=>tr.append(text('td',format(v))));tbody.append(tr);});table.append(tbody);wrapper.append(table);$('result').append(wrapper);
  }
}
$('query-form').addEventListener('submit',e=>{e.preventDefault();run();});
$('validate').addEventListener('click',()=>run(true));
$('export').addEventListener('click',()=>{if(!lastEvidence)return;const url=URL.createObjectURL(new Blob([JSON.stringify(lastEvidence,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='queryguard-evidence.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
async function initialize(){
  try {
    const meta=await fetch('/api/meta').then(r=>r.json());$('schema').textContent=meta.schema;$('dataset-hash').textContent='Dataset SHA-256: '+meta.dataset_sha256;
    for(const example of meta.examples){const b=text('button',example);b.type='button';b.addEventListener('click',()=>{$('question').value=example;run();});$('examples').append(b);}
    const report=await fetch('/api/evaluation').then(r=>r.json());$('eval-details').textContent=JSON.stringify(report,null,2);
    if(report.summary)for(const group of report.summary){const tile=text('div','','eval-stat');tile.append(text('b',`${group.passed}/${group.total}`),text('span',group.label));$('eval-summary').append(tile);}
    else $('eval-summary').append(text('p','Run python evaluate.py to generate the development report.'));
  }catch(error){$('answer').replaceChildren(text('p','Cannot reach the local server: '+error.message,'error-copy'));}
}
initialize();
