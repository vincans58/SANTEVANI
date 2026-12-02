(() => {
  'use strict';
  const $=id=>document.getElementById(id), inbox=$('interest-inbox');
  const labels={club:'Interés en Santevani CLUB',consulta:'Consulta de evento',espera:'Apertura del Coffee Cart'};
  const events={social:'Celebración privada',boda:'Boda',empresa:'Evento de empresa',otro:'Otro'};
  let enabled=false,loading=false;
  function paragraph(parent,text,css){const p=document.createElement('p');p.textContent=text;if(css)p.className=css;parent.append(p);}
  async function load(){
    if(!enabled||loading)return;
    loading=true;$('interest-refresh').disabled=true;
    try{
      const response=await fetch('/api/interes');
      if(response.status===401||response.status===403){inbox.hidden=true;return;}
      if(!response.ok)throw new Error('Abre de nuevo el panel para consultar los registros locales.');
      inbox.hidden=false;
      const entries=await response.json();
      $('interest-count').textContent=entries.length;
      $('interest-entries').replaceChildren();
      for(const entry of entries){
        const card=document.createElement('article');card.className='interest-entry';
        paragraph(card,labels[entry.tipo],'interest-entry-meta');
        const heading=document.createElement('h3');heading.textContent=entry.nombre;card.append(heading);
        paragraph(card,entry.email);
        if(entry.tipo==='consulta'){
          paragraph(card,[events[entry.evento],entry.ciudad,entry.fecha||'Fecha por definir',entry.invitados?`${entry.invitados} invitados`:''].filter(Boolean).join(' · '));
          if(entry.nota)paragraph(card,entry.nota,'interest-entry-note');
        }
        paragraph(card,new Date(entry.created_at).toLocaleString('es-MX',{timeZone:'America/Los_Angeles'}),'interest-entry-meta');
        $('interest-entries').append(card);
      }
      $('interest-inbox-status').textContent=entries.length?'Actualizado · Solo datos locales':'Todavía no hay consultas guardadas.';
    }catch(failure){$('interest-inbox-status').textContent=failure.message;}
    finally{loading=false;$('interest-refresh').disabled=false;}
  }
  $('interest-refresh').addEventListener('click',load);
  inbox.addEventListener('toggle',()=>{if(inbox.open)load();});
  (async()=>{try{enabled=(await(await fetch('/api/modo')).json()).recorrido===true;}catch{}if(enabled)load();})();
  setInterval(()=>{if(inbox.open&&!document.hidden)load();},15000);
})();
