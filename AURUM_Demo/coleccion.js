
(()=>{
const $=id=>document.getElementById(id);
// Menú de lanzamiento V4. «products» son las tarjetas; «skus» son las combinaciones que se cobran
// (versión y tamaño), con la misma clave que usa el servidor.
const products={mont:{name:'Mont Blanc',index:'SIGNATURE Nº 01',flavor:'Espresso · chocolate oscuro · crema Santevani',img:'assets/foto-mont-blanc.jpg'},
 saffron:{name:'Saffron Latte',index:'SIGNATURE Nº 02',flavor:'Espresso · azafrán natural · miel de azahar · leche',img:'assets/foto-saffron-latte.jpg'},
 einsp:{name:'Einspanner',index:'SIGNATURE Nº 03',flavor:'Espresso · café frío · crema Santevani',img:'assets/foto-einspanner.jpg'},
 chai:{name:'Masala Chai',index:'THE OTHER RITUAL',flavor:'Dos interpretaciones de nuestro chai especiado.',img:'assets/foto-masala-chai.jpg',versions:[['mex','Mexican'],['coco','Coconut']],sizes:['12','16']},
 latte:{name:'Iced Latte',index:'COFFEE',flavor:'Espresso · leche',img:'assets/foto-iced-latte.jpg',sizes:['12','16']},
 americano:{name:'Americano',index:'COFFEE',flavor:'Espresso · agua',img:'assets/foto-americano.jpg'}};
const versionFlavor={mex:'Canela · toque de cacao',coco:'Coco · especias'};
const skus={};
for(const [pid,p] of Object.entries(products)){for(const [v,label] of (p.versions||[[null,null]])){for(const size of (p.sizes||[null])){
 const id=[pid,v,size].filter(Boolean).join('-');
 skus[id]={product:pid,name:label?p.name+' '+label:p.name,index:p.index,flavor:v?versionFlavor[v]:p.flavor,img:p.img,size:(size||'12')+' oz'};}}}
const data=skus;
let choice={version:null,size:null};
function currentSku(){return [chosen,choice.version,choice.size].filter(Boolean).join('-');}
window.AurumColeccion={products,skus,current:()=>currentSku()};
function renderVariants(){
 const box=$('detail-variants'),p=products[chosen];box.replaceChildren();box.hidden=!(p.versions||p.sizes);
 const group=(legend,name,options,value,set)=>{const fs=document.createElement('fieldset');fs.className='aps-variant';const lg=document.createElement('legend');lg.textContent=legend;fs.append(lg);
  for(const [val,label,hint] of options){const l=document.createElement('label');l.className='aps-variant-option';const i=document.createElement('input');i.type='radio';i.name=name;i.value=val;i.checked=val===value;
   i.addEventListener('change',()=>{set(val);window.dispatchEvent(new CustomEvent('aurum:sku-changed',{detail:{sku:currentSku()}}));});
   const t=document.createElement('span');t.textContent=label;l.append(i,t);if(hint){const h=document.createElement('small');h.textContent=hint;l.append(h);}fs.append(l);}
  box.append(fs);};
 if(p.versions)group('Versión','aps-version',p.versions.map(([v,l])=>[v,l,versionFlavor[v]]),choice.version,v=>{choice.version=v;});
 if(p.sizes)group('Tamaño','aps-size',p.sizes.map(s=>[s,s+' oz']),choice.size,s=>{choice.size=s;});
}
// Generate an odd number of centered scallops for any viewport width.
function scallops(){const svg=$('scallop-svg');if(!svg)return;const w=Math.max(280,innerWidth),height=31,target=innerWidth<720?84:105;const n=Math.max(5,2*Math.round(w/(target*2))+1),step=w/n,y=7,b=29;let forward=`M0 ${y}`,reverse='';for(let k=0;k<n;k++){let x=k*step;forward+=` C${x+step*.14} ${y} ${x+step*.18} ${b} ${x+step*.5} ${b} C${x+step*.82} ${b} ${x+step*.86} ${y} ${x+step} ${y}`;}for(let k=n-1;k>=0;k--){let x=(k+1)*step;reverse+=` C${x-step*.14} ${y} ${x-step*.18} ${b} ${x-step*.5} ${b} C${x-step*.82} ${b} ${x-step*.86} ${y} ${x-step} ${y}`;}svg.setAttribute('viewBox',`0 0 ${w} ${height}`);$('scallop-fabric').setAttribute('d',`M0 0 H${w} V${y}${reverse} Z`);$('scallop-piping').setAttribute('d',forward)}
window.addEventListener('resize',scallops,{passive:true});scallops();
const cartKey='aurum.customer.cart.v1';
function savedCart(){try{const value=JSON.parse(localStorage.getItem(cartKey)||'{}');return Object.fromEntries(Object.entries(value||{}).filter(([id,n])=>Object.hasOwn(data,id)&&Number.isInteger(n)&&n>=1&&n<=8));}catch{return {};}}
let chosen='mont',qty=1,orders=savedCart();choice={version:null,size:null};
const panels=[$('detail'),$('bag')];let lastTrigger=null;
panels.forEach(p=>{p.inert=true;});$('mobile-nav').inert=true;
const maxPerDrink=8;
function close(){panels.forEach(p=>{p.classList.remove('on');p.inert=true;});$('scrim').classList.remove('on');document.body.classList.remove('lock');if(lastTrigger?.isConnected)lastTrigger.focus({preventScroll:true});}
function open(p){panels.forEach(q=>{q.classList.remove('on');q.inert=true;});p.inert=false;$('scrim').classList.remove('on');lastTrigger=p.id==='bag' ? $('openbag') : document.activeElement;p.classList.add('on');$('scrim').classList.add('on');document.body.classList.add('lock');p.querySelector('.close')?.focus({preventScroll:true});}
function pad(n){return String(n).padStart(2,'0');}
function totalCups(){return Object.values(orders).reduce((sum,n)=>sum+n,0);}
function updateCount(){try{localStorage.setItem(cartKey,JSON.stringify(orders));}catch{}const n=totalCups();window.dispatchEvent(new CustomEvent('aurum:selection-updated',{detail:{total:n}}));$('count').textContent=n;$('count').classList.toggle('has',n>0);$('openbag').setAttribute('aria-label',n?`Revisar ${n} ${n===1?'bebida elegida':'bebidas elegidas'}`:'Ver bebidas elegidas');}
function updateDetailQty(){$('qtyvalue').textContent=qty;$('qtyminus').disabled=qty<=1;$('qtyplus').disabled=qty>=maxPerDrink;}
function renderBag(){
 const list=$('bag-list');list.replaceChildren();const n=totalCups();$('bag-total').textContent=pad(n);$('bag-lines').textContent=pad(n)+(n===1?' BEBIDA':' BEBIDAS');
 $('bag-summary-head').textContent=n?(n===1?'Una bebida elegida.':n+' bebidas elegidas.'):'Empieza por descubrir una bebida.';
 $('bag-total-row').hidden=n===0;
 if(n===0){const empty=document.createElement('div');empty.className='aof-empty';empty.innerHTML='<span class="aof-empty-mark" aria-hidden="true">✳</span><p>No hay bebidas seleccionadas.</p><span>Explora la colección para empezar.</span>';list.append(empty);return;}
 Object.entries(orders).forEach(([id,count],i)=>{
  const d=data[id],row=document.createElement('article');row.className='aof-item';row.dataset.drink=id;
  const figure=document.createElement('figure');figure.className='aof-item-photo';const img=document.createElement('img');img.src=d.img;img.alt=d.name+' · fotografía pendiente';img.loading='lazy';figure.append(img);
  const content=document.createElement('div');content.className='aof-item-content';
  const code=document.createElement('span');code.className='aof-item-index';code.textContent=pad(i+1)+' / '+d.index;
  const h=document.createElement('h3');h.textContent=d.name;
  const flavor=document.createElement('p');flavor.className='aof-flavor';const sizeTag=document.createElement('span');sizeTag.className='aof-size';sizeTag.textContent=d.size;const flavorText=document.createElement('span');flavorText.textContent=d.flavor;flavor.append(sizeTag,document.createTextNode(' · '),flavorText);
  const recipe=document.createElement('span');recipe.className='aof-recipe';recipe.textContent='RECETA ORIGINAL';
  const controls=document.createElement('div');controls.className='aof-controls';
  const step=document.createElement('div');step.className='aof-stepper';step.setAttribute('aria-label','Cantidad de '+d.name);
  const minus=document.createElement('button');minus.type='button';minus.textContent='−';minus.setAttribute('aria-label','Quitar una unidad de '+d.name);minus.disabled=count<=1;minus.addEventListener('click',()=>{orders[id]=Math.max(1,orders[id]-1);renderBag();updateCount();list.querySelector('[data-drink="'+id+'"] .aof-stepper button')?.focus();});
  const current=document.createElement('output');current.textContent=pad(count);current.setAttribute('aria-label','Cantidad '+count);
  const plus=document.createElement('button');plus.type='button';plus.textContent='+';plus.setAttribute('aria-label','Añadir una unidad de '+d.name);plus.disabled=count>=maxPerDrink;plus.addEventListener('click',()=>{orders[id]=Math.min(maxPerDrink,orders[id]+1);renderBag();updateCount();list.querySelector('[data-drink="'+id+'"] .aof-stepper button:last-child')?.focus();});
  step.append(minus,current,plus);
  const remove=document.createElement('button');remove.className='aof-remove';remove.type='button';remove.textContent='Quitar';remove.setAttribute('aria-label','Eliminar '+d.name+' de la selección');remove.addEventListener('click',()=>{delete orders[id];renderBag();updateCount();});
  controls.append(step,remove);content.append(code,h,flavor,recipe,controls);row.append(figure,content);list.append(row);
 });
}
function openBag(){renderBag();open($('bag'));}
document.querySelectorAll('[data-id]').forEach(el=>el.addEventListener('click',()=>{chosen=el.dataset.id;qty=1;const p=products[chosen];choice={version:p.versions?p.versions[0][0]:null,size:p.sizes?p.sizes[0]:null};$('detailimage').src=p.img;$('detailindex').textContent=p.index;$('detailname').textContent=p.name;$('detailflavor').textContent=p.flavor;renderVariants();updateDetailQty();open($('detail'));window.dispatchEvent(new CustomEvent('aurum:sku-changed',{detail:{sku:currentSku()}}));}));
$('qtyminus').addEventListener('click',()=>{qty=Math.max(1,qty-1);updateDetailQty()});
$('qtyplus').addEventListener('click',()=>{qty=Math.min(maxPerDrink,qty+1);updateDetailQty()});
$('add').addEventListener('click',()=>{const sku=currentSku();orders[sku]=Math.min(maxPerDrink,(orders[sku]||0)+qty);updateCount();openBag();});
$('openbag').addEventListener('click',openBag);
$('scrim').addEventListener('click',close);$('closedetail').addEventListener('click',close);$('closebag').addEventListener('click',close);
$('explore').addEventListener('click',()=>{close();$('bebidas').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});});
$('nav-open').addEventListener('click',()=>{$('mobile-nav').inert=false;$('mobile-nav').classList.add('on');document.body.classList.add('lock');});
$('nav-close').addEventListener('click',()=>{$('mobile-nav').inert=true;$('mobile-nav').classList.remove('on');document.body.classList.remove('lock');});
document.querySelectorAll('#mobile-nav a').forEach(a=>a.addEventListener('click',()=>{$('mobile-nav').inert=true;$('mobile-nav').classList.remove('on');document.body.classList.remove('lock');}));
document.addEventListener('keydown',e=>{if(e.key==='Escape'){close();$('mobile-nav').inert=true;$('mobile-nav').classList.remove('on');document.body.classList.remove('lock');}});
$('eventlink').addEventListener('click',()=>document.getElementById('waitlist-dialog').showModal());
window.addEventListener('storage',e=>{if(e.key===cartKey){orders=savedCart();renderBag();updateCount();}});
updateDetailQty();updateCount();
if(location.hash==='#bolsa')openBag();
})();

(()=>{
 const track=document.getElementById('drink-track');
 const slides=[...track.querySelectorAll('.drink-slide')];
 const indicator=document.getElementById('slide-status');
 const progress=document.getElementById('slide-progress');
 let active=0,raf=0;
 function update(){
   const rect=track.getBoundingClientRect();const midpoint=rect.left+8;
   let best=0,dist=Infinity;
   slides.forEach((card,i)=>{const d=Math.abs(card.getBoundingClientRect().left-midpoint);if(d<dist){dist=d;best=i}});
   active=best;
   indicator.textContent=String(best+1).padStart(2,'0')+' / '+String(slides.length).padStart(2,'0');
   progress.style.transform='translateX('+best*100+'%)';
 }
 function goto(n){ const i=Math.min(slides.length-1,Math.max(0,n)); track.scrollTo({left:slides[i].offsetLeft-slides[0].offsetLeft,behavior:'smooth'});active=i;indicator.textContent=String(i+1).padStart(2,'0')+' / 04';progress.style.transform='translateX('+i*100+'%)'; }
 document.getElementById('slide-prev').addEventListener('click',()=>goto(active-1));
 document.getElementById('slide-next').addEventListener('click',()=>goto(active+1));
 track.addEventListener('scroll',()=>{if(raf)cancelAnimationFrame(raf);raf=requestAnimationFrame(update)},{passive:true});
 track.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();goto(active+1)}if(e.key==='ArrowLeft'){e.preventDefault();goto(active-1)}});
 // Si las cuatro bebidas caben a la vez, no hay nada que deslizar: se ocultan flechas, pista y contador.
 const section=track.closest('.collection');
 function fits(){section.classList.toggle('collection-all-visible',track.scrollWidth<=track.clientWidth+2);}
 addEventListener('resize',()=>requestAnimationFrame(fits),{passive:true});
 // Use actual native touch gestures; no hijacking vertical scrolling.
 update();fits();
})();


(()=>{
  const dialog=document.getElementById('waitlist-dialog');
  const opener=document.getElementById('eventlink');
  document.getElementById('waitlist-close').addEventListener('click',()=>dialog.close());
  dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
  dialog.addEventListener('close',()=>opener.focus({preventScroll:true}));
})();


(()=>{
 const $=id=>document.getElementById(id);
 const dragZone=$('aurum-drag-zone'),done=$('aurum-confirmed'),track=$('aurum-drag-track'),thumb=$('aurum-drag-handle'),fill=$('aurum-drag-progress'),label=track.querySelector('.aurum-drag-text');
 if(!dragZone || !track || !thumb)return;
 let total=0,confirmed=false,activePointer=null,fraction=0;
 const limit=(x,min,max)=>Math.max(min,Math.min(max,x));
 const maximum=()=>Math.max(1,track.clientWidth-thumb.offsetWidth-10);
 function draw(n){
   fraction=limit(n,0,1);
   const x=maximum()*fraction;
   thumb.style.transform=`translateX(${x}px)`;
   fill.style.width=`${x+thumb.offsetWidth+5}px`;
   thumb.setAttribute('aria-valuenow',String(Math.round(fraction*100)));
   thumb.setAttribute('aria-valuetext',fraction>=.88?'Listo para confirmar':Math.round(fraction*100)+' por ciento');
   label.style.opacity=String(Math.max(.25,1-fraction));
 }
 function reset(){
   confirmed=false;done.hidden=true;dragZone.hidden=total<1;
   thumb.disabled=total<1;draw(0);
 }
 function completed(){
   if(total<1||confirmed)return;
   confirmed=true;draw(1);dragZone.hidden=true;done.hidden=false;
   $('aurum-confirmed-sub').textContent=total===1?'1 bebida revisada. Todavía no se ha enviado ningún pedido.':`${total} bebidas revisadas. Todavía no se ha enviado ningún pedido.`;
 }
 window.addEventListener('aurum:selection-updated',e=>{total=e.detail.total;reset()});
 // Respond to both mouse and touch via pointer events, with capture on the knob.
 thumb.addEventListener('pointerdown',e=>{
   if(confirmed||total<1||e.button>0)return;
   activePointer=e.pointerId;
   thumb.setPointerCapture(e.pointerId);
   draw((e.clientX-track.getBoundingClientRect().left-5-thumb.offsetWidth/2)/maximum());
   e.preventDefault();
 });
 thumb.addEventListener('pointermove',e=>{
   if(e.pointerId!==activePointer)return;
   draw((e.clientX-track.getBoundingClientRect().left-5-thumb.offsetWidth/2)/maximum());
 });
 function release(e){
   if(e.pointerId!==activePointer)return;
   const shouldConfirm=fraction>=.88;
   activePointer=null;
   if(thumb.hasPointerCapture(e.pointerId))thumb.releasePointerCapture(e.pointerId);
   if(shouldConfirm)completed();else draw(0);
 }
 thumb.addEventListener('pointerup',release);
 thumb.addEventListener('pointercancel',e=>{if(e.pointerId===activePointer){activePointer=null;draw(0)}});
 thumb.addEventListener('keydown',e=>{
   if(e.key==='ArrowRight'||e.key==='ArrowUp'){e.preventDefault();draw(fraction+.25);if(fraction>=1)completed()}
   if(e.key==='ArrowLeft'||e.key==='ArrowDown'){e.preventDefault();draw(fraction-.25)}
   if(e.key==='End'){e.preventDefault();completed()}
   if(e.key==='Home'){e.preventDefault();draw(0)}
 });
 $('aurum-confirm-tap').addEventListener('click',completed);
 $('aurum-confirm-edit').addEventListener('click',reset);
 total=Number($('bag-total').textContent)||0;reset();
 window.addEventListener('resize',()=>{if(!confirmed)draw(fraction)},{passive:true});
})();


(()=>{
 const itemLabels=Object.fromEntries(Object.entries(window.AurumColeccion.skus).map(([k,v])=>[k,v.name+' '+v.size]));
 const bag=document.getElementById('bag'),detail=document.getElementById('detail'),nav=document.getElementById('mobile-nav');
 const copy=document.getElementById('aurum-copy-selection');
 const status=document.getElementById('aurum-copy-feedback');
 let activeModal=null;
 const modalControls=[bag,detail,nav];
 // Prevent focus from escaping active drawers; native waitlist <dialog> handles its own focus.
 document.addEventListener('focusin',e=>{
   const current=modalControls.find(p=>p.classList.contains('on'));
   if(!current || (document.getElementById('waitlist-dialog').open || document.getElementById('club-dialog')?.open))return;
   if(!current.contains(e.target) && !e.target.classList.contains('aurum-skip')){
      const first=current.querySelector('button:not([disabled]),a[href],input:not([disabled])');
      first?.focus({preventScroll:true});
   }
 });
 document.addEventListener('keydown',e=>{
   if(e.key!=='Tab' || (document.getElementById('waitlist-dialog').open || document.getElementById('club-dialog')?.open))return;
   const current=modalControls.find(p=>p.classList.contains('on'));
   if(!current)return;
   const list=[...current.querySelectorAll('a[href],button:not(:disabled),input:not(:disabled),[tabindex="0"]')].filter(x=>x.getClientRects().length>0);
   if(!list.length)return;
   const first=list[0],last=list[list.length-1];
   if(e.shiftKey && document.activeElement===first){e.preventDefault();last.focus();}
   else if(!e.shiftKey && document.activeElement===last){e.preventDefault();first.focus();}
 });
 // A text-only copy of the non-binding selection; no data is submitted or saved remotely.
 copy.addEventListener('click',async()=>{
   const items=[...bag.querySelectorAll('.aof-item')].map(row=>{
     const id=row.dataset.drink;
     return {name:itemLabels[id]||row.querySelector('h3')?.textContent||'Bebida',qty:row.querySelector('output')?.textContent||'1'};
   });
   if(!items.length){status.textContent='Primero elige una bebida.';return;}
   const text='SANTEVANI — selección de bebidas (vista previa)\n'+items.map(x=>`${parseInt(x.qty,10)} × ${x.name}`).join('\n')+'\nNo es un pedido ni una reserva.';
   try{
     if(navigator.clipboard?.writeText)await navigator.clipboard.writeText(text);
     else{
       const input=document.createElement('textarea');input.value=text;input.setAttribute('readonly','');input.style.position='fixed';input.style.opacity='0';document.body.append(input);input.select();
       const copied=document.execCommand('copy');input.remove();if(!copied)throw new Error('copy unsupported');
     }
     status.textContent='Selección copiada. No se ha realizado ningún pedido.';
   }catch(err){status.textContent='No se pudo copiar automáticamente. Puedes revisar la selección aquí.';}
 });
 window.addEventListener('aurum:selection-updated',()=>{status.textContent='';});
 // Labels communicate that these are previews and not live order actions.
 document.getElementById('eventlink').setAttribute('aria-label','Consultar mi evento');
})();
