(()=>{
 'use strict';
 const film=document.getElementById('aurum-film');
 const stage=document.getElementById('aurum-film-stage');
 const copy=document.getElementById('aurum-film-copy');
 const title=document.getElementById('aurum-film-title');
 const tagline=document.getElementById('aurum-film-tagline');
 const button=document.getElementById('aurum-film-toggle');
 const replay=document.getElementById('aurum-film-replay');
 const progress=document.getElementById('aurum-film-progress');
 const counter=document.getElementById('aurum-film-index');
 const mobile=matchMedia('(max-width:740px) and (max-aspect-ratio:3/4)');
 const motion=matchMedia('(prefers-reduced-motion:reduce)');
 let scene=2,ready=false,failed=false,staticView=true,finished=false,userPaused=false,visible=true,raf=0,pendingTime=0,wantPlay=false;
 const source=()=>mobile.matches?'assets/aurum-apertura-mobile.mp4':'assets/aurum-apertura-desktop.mp4';
 film.muted=true;film.defaultMuted=true;film.loop=false;
 function showScene(n){
  if(n===scene)return;scene=n;copy.dataset.scene=String(n);
  title.innerHTML=n===0?'You didn’t<br>start this.':n===1?'You inherited it.':'SANTEVANI';
  tagline.hidden=n!==2;counter.textContent='0'+(n+1)+' / 03';
 }
 function controls(){
  const playing=!film.paused&&!film.ended&&!staticView;
  button.dataset.playing=String(playing);
  button.setAttribute('aria-label',playing?'Pausar animación de apertura':'Reproducir animación de apertura');
  button.title=playing?'Pausar':'Reproducir';
 }
 function sync(){
  if(staticView)return;
  const time=Math.min(6,Math.max(0,film.currentTime||0));
  showScene(time<1.5?0:time<3?1:2);progress.style.transform='scaleX('+(time/6)+')';
 }
 function tick(){sync();if(!film.paused&&!film.ended)raf=requestAnimationFrame(tick);}
 function poster(){
  film.pause();cancelAnimationFrame(raf);staticView=true;stage.dataset.videoVisible='false';
  showScene(2);progress.style.transform='scaleX(1)';controls();
 }
 async function play(){
  if(!visible||document.hidden)return;
  wantPlay=false;
  try{await film.play();staticView=false;stage.dataset.videoVisible='true';sync();controls();}
  catch(error){poster();}
 }
 function load(playAfter,time){
  film.pause();cancelAnimationFrame(raf);ready=false;failed=false;wantPlay=playAfter;pendingTime=time||0;
  staticView=true;stage.dataset.videoVisible='false';
  film.poster=mobile.matches?'assets/poster-mobile.webp':'assets/poster-desktop.webp';
  film.src=source();film.load();controls();
 }
 function restart(){
  finished=false;userPaused=false;
  if(!ready||failed||film.getAttribute('src')!==source()){load(true,0);return;}
  film.currentTime=0;play();
 }
 film.addEventListener('loadedmetadata',()=>{
  if(pendingTime>0)film.currentTime=Math.min(pendingTime,Math.max(0,film.duration-.05));
 });
 film.addEventListener('loadeddata',()=>{
  ready=true;
  if(wantPlay)play();
  else if(!motion.matches&&!finished){staticView=false;stage.dataset.videoVisible='true';sync();}
  controls();
 });
 film.addEventListener('playing',()=>{
  staticView=false;stage.dataset.videoVisible='true';cancelAnimationFrame(raf);sync();controls();raf=requestAnimationFrame(tick);
 });
 film.addEventListener('pause',()=>{cancelAnimationFrame(raf);sync();controls();});
 film.addEventListener('timeupdate',sync);film.addEventListener('seeked',sync);
 film.addEventListener('ended',()=>{finished=true;cancelAnimationFrame(raf);showScene(2);progress.style.transform='scaleX(1)';controls();});
 film.addEventListener('error',()=>{failed=true;ready=false;poster();});
 button.addEventListener('click',()=>{
  if(!film.paused&&!film.ended&&!staticView){userPaused=true;film.pause();return;}
  userPaused=false;
  if(finished||staticView||!ready||failed){restart();return;}play();
 });
 replay.addEventListener('click',restart);
 mobile.addEventListener('change',()=>{
  const time=film.currentTime;const active=!film.paused&&!finished&&!userPaused;
  film.poster=mobile.matches?'assets/poster-mobile.webp':'assets/poster-desktop.webp';
  if(finished||motion.matches){ready=false;poster();return;}
  load(active,time);
 });
 motion.addEventListener('change',()=>{if(motion.matches){wantPlay=false;poster();}});
 if('IntersectionObserver' in window){
  new IntersectionObserver(entries=>{
   visible=entries[0].isIntersecting;
   if(!visible){film.pause();return;}
   if(ready&&!finished&&!userPaused&&!motion.matches)play();
  },{threshold:.12}).observe(stage);
 }
 document.addEventListener('visibilitychange',()=>{
  if(document.hidden)film.pause();
  else if(visible&&ready&&!finished&&!userPaused&&!motion.matches)play();
 });
 if(motion.matches)poster();else load(true,0);
})();

