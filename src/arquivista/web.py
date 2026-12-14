"""Interface: arquivo público antigo — estantes, caixas e fichas."""
PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 499 Arquivista Web</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#2e2419;font-family:Georgia,'Times New Roman',serif;color:#3d2c1c}
.sala{max-width:1060px;margin:0 auto;padding:26px 18px 60px;
 background:linear-gradient(#e9dcbf,#e2d0ab);min-height:100vh;
 box-shadow:0 0 60px #000a}
.placa{text-align:center;border:3px double #6b4f2a;padding:16px 10px 12px;margin-bottom:8px}
.placa small{letter-spacing:.35em;font-size:11px;color:#7a5c33}
.placa h1{margin:4px 0 2px;font-size:40px;font-variant:small-caps;letter-spacing:.04em}
.placa p{margin:0;font-style:italic;color:#6b4f2a}
.aviso{border:1px dashed #8a6d3b;background:#f6eeda;padding:9px 14px;font-size:14px;margin:14px 0}
.balcao{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:18px 0}
@media(max-width:760px){.balcao{grid-template-columns:1fr}}
.ficha{background:#fdf8ea;border:1px solid #c9b183;padding:16px 18px;position:relative;
 background-image:repeating-linear-gradient(#fdf8ea,#fdf8ea 27px,#e7d9b8 28px)}
.ficha h2{margin:0 0 10px;font-size:17px;font-variant:small-caps;letter-spacing:.08em}
.ficha label{font-size:13px;color:#6b4f2a}
input[type=url],input[type=text],textarea{width:100%;font-family:inherit;font-size:15px;
 padding:8px;border:1px solid #a98d5f;background:#fffdf4;color:#3d2c1c;margin:4px 0 10px}
button{font-family:inherit;font-variant:small-caps;letter-spacing:.06em;cursor:pointer;
 background:#6b4f2a;color:#f6eeda;border:2px outset #a98d5f;padding:8px 18px;font-size:15px}
button:active{border-style:inset}
.carimbo{position:absolute;top:10px;right:12px;transform:rotate(-8deg);
 border:3px double #a33;color:#a33;font-family:'Courier New',monospace;font-weight:bold;
 padding:3px 9px;font-size:12px;letter-spacing:.12em;opacity:.85;border-radius:3px}
h2.estante{font-variant:small-caps;letter-spacing:.1em;border-bottom:2px solid #6b4f2a;
 padding-bottom:4px;margin:26px 0 0}
.prateleira{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px;
 padding:16px 12px 10px;background:linear-gradient(#7c5c33,#6b4f2a);
 border-bottom:14px solid #4e3820;box-shadow:inset 0 10px 18px #0006}
.caixa{background:linear-gradient(#cbb27f,#b99c63);border:1px solid #8a6d3b;
 padding:26px 12px 12px;position:relative;cursor:pointer;min-height:150px}
.caixa:before{content:"";position:absolute;top:8px;left:50%;transform:translateX(-50%);
 width:64px;height:12px;border:2px solid #6b4f2a;border-radius:6px;background:#a98d5f}
.etiqueta{background:#fdf8ea;border:1px solid #8a6d3b;padding:8px 10px;text-align:center}
.etiqueta b{display:block;font-size:14px;line-height:1.25}
.etiqueta span{font-family:'Courier New',monospace;font-size:11px;color:#6b4f2a;word-break:break-all}
.caixa .data{position:absolute;bottom:8px;right:10px;transform:rotate(-6deg);
 border:2px solid #35507a;color:#35507a;font-family:'Courier New',monospace;
 font-size:11px;font-weight:bold;padding:1px 6px;opacity:.85}
#leitura{display:none;margin-top:22px;background:#fffdf4;border:1px solid #c9b183;
 padding:22px 30px;line-height:1.65}
#leitura h3{margin-top:0}
#leitura .meta{font-family:'Courier New',monospace;font-size:12px;color:#6b4f2a;
 border-bottom:3px double #8a6d3b;padding-bottom:8px;word-break:break-all}
#resultado{font-family:'Courier New',monospace;font-size:13px;white-space:pre-wrap;margin-top:10px}
.rodape{text-align:center;color:#7a5c33;font-size:13px;margin-top:34px;font-style:italic}
</style></head><body><div class="sala">
<div class="placa"><small>ARQUIVO PÚBLICO · SALA DE PRESERVAÇÃO</small>
<h1>Arquivista Web</h1><p>A página de hoje, guardada para sempre.</p></div>
<div class="aviso"><strong>Como funciona:</strong> você indica uma URL e só então
esta máquina busca a página — uma única vez, para guardar no seu acervo local.
Nada é enviado para nuvem. Também dá para importar um arquivo HTML do disco.</div>

<div class="balcao">
<section class="ficha"><div class="carimbo">ENTRADA</div>
<h2>Ficha de arquivamento</h2>
<label>URL que você quer preservar</label>
<input type="url" id="url" placeholder="https://exemplo.org/pagina">
<button id="arquivar">Arquivar no acervo</button>
<label style="display:block;margin-top:14px">…ou cole/importe um HTML local</label>
<textarea id="html" rows="3" placeholder="&lt;html&gt;…&lt;/html&gt;"></textarea>
<button id="importar">Importar HTML</button>
<div id="resultado" aria-live="polite"></div></section>

<section class="ficha"><div class="carimbo">CONSULTA</div>
<h2>Fichário de busca</h2>
<label>Termo no acervo local</label>
<input type="text" id="termo" placeholder="biblioteca">
<button id="buscar">Buscar nas caixas</button>
<div id="achados" aria-live="polite"></div></section>
</div>

<h2 class="estante">Estante do acervo</h2>
<div class="prateleira" id="estante"><p style="color:#f6eeda">Carregando caixas…</p></div>
<article id="leitura"></article>
<p class="rodape">ARA 499 · acervo 100% local em 127.0.0.1:4990 · cada caixa guarda
título, texto limpo, links, imagens e o SHA-256 do original.</p>
</div>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(caminho,opcoes){const r=await fetch(caminho,opcoes);const d=await r.json();
 if(!r.ok)throw new Error(d.erro||('HTTP '+r.status));return d;}
async function estante(){
 try{const d=await api('/api/listar');
  $('estante').innerHTML=d.snapshots.length?d.snapshots.map(s=>
   `<div class="caixa" data-id="${s.id}" tabindex="0"><div class="etiqueta">
    <b>${esc(s.titulo)}</b><span>${esc(s.fonte)}</span><br>
    <span>${s.palavras} palavras · ${s.bytes} bytes</span></div>
    <span class="data">${esc(s.capturado_em.slice(0,10))}</span></div>`).join('')
   :'<p style="color:#f6eeda">Estante vazia — arquive a primeira página na ficha acima.</p>';
  document.querySelectorAll('.caixa').forEach(c=>c.onclick=()=>ler(c.dataset.id));
 }catch(e){$('estante').textContent='Erro: '+e.message;}}
async function ler(id){
 const s=await api('/api/snapshot?id='+encodeURIComponent(id));
 const l=$('leitura');l.style.display='block';
 l.innerHTML=`<h3>${esc(s.titulo)}</h3><p class="meta">Fonte: ${esc(s.fonte)}<br>
  Capturado em: ${esc(s.capturado_em)} · SHA-256: ${s.sha256}<br>
  ${s.links.length} links · ${s.imagens.length} imagens referenciadas ·
  <a href="/api/exportar?id=${s.id}&formato=html">exportar HTML</a> ·
  <a href="/api/exportar?id=${s.id}&formato=texto">texto</a> ·
  <a href="/api/exportar?id=${s.id}&formato=json">JSON</a></p>`+
  s.texto.split('\\n\\n').map(p=>`<p>${esc(p)}</p>`).join('');
 l.scrollIntoView({behavior:'smooth'});}
$('arquivar').onclick=async()=>{try{$('resultado').textContent='Buscando a URL indicada…';
 const s=await api('/api/arquivar',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({url:$('url').value})});
 $('resultado').textContent='Arquivado: '+s.titulo+' ('+s.id+')';estante();}
 catch(e){$('resultado').textContent='Erro: '+e.message;}};
$('importar').onclick=async()=>{try{
 const s=await api('/api/arquivar',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({html:$('html').value,fonte:'arquivo local importado'})});
 $('resultado').textContent='Importado: '+s.titulo+' ('+s.id+')';estante();}
 catch(e){$('resultado').textContent='Erro: '+e.message;}};
$('buscar').onclick=async()=>{try{
 const d=await api('/api/buscar?q='+encodeURIComponent($('termo').value));
 $('achados').innerHTML=d.achados.length?d.achados.map(a=>
  `<p><a href="#" data-id="${a.id}">${esc(a.titulo)}</a> — ${a.ocorrencias} ocorrência(s)<br>
   <small>${esc(a.trecho)}</small></p>`).join(''):'<p>Nada nas caixas com esse termo.</p>';
 document.querySelectorAll('#achados a').forEach(a=>a.onclick=ev=>{ev.preventDefault();ler(a.dataset.id);});}
 catch(e){$('achados').textContent='Erro: '+e.message;}};
estante();
</script></body></html>
"""
