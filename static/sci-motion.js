/* SCI Signal — route-bound, silent SCI motion background and subtle reveal choreography.
   No network dependency, no external tracking, no canvas background render loop. */
(()=>{'use strict';
 const VIDEO='/static/assets/motion/sci-signal-loop.mp4';
 const POSTER='/static/assets/motion/sci-signal-poster.jpg';
 const USER_KEY='sci-connect-ambient-paused';
 const still=window.matchMedia?.('(prefers-reduced-motion: reduce)');
 const lowData=()=>Boolean(navigator.connection?.saveData);
 const narrow=()=>window.matchMedia?.('(max-width: 600px)').matches;
 let videos=[],watcher=null,revealer=null,route='',gen=0,ambientPaused=false;
 try{ambientPaused=localStorage.getItem(USER_KEY)==='1'}catch{}
 const mediaAllowed=()=>!ambientPaused&&!still?.matches&&!lowData()&&!narrow()&&!document.hidden;
 const createLayer=()=>{
  const layer=document.createElement('div');layer.className='sci-signal-layer';layer.setAttribute('aria-hidden','true');
  const poster=document.createElement('div');poster.className='sci-signal-poster';
  const tint=document.createElement('div');tint.className='sci-signal-tint';
  layer.append(poster,tint);return layer;
 };
 const updateButtons=()=>{
  for(const b of document.querySelectorAll('.sci-ambient-toggle')){
   const systemStill=Boolean(still?.matches)||lowData()||narrow();
   const paused=ambientPaused||systemStill;
   b.textContent=still?.matches?'Reduced motion on':lowData()?'Data Saver on':narrow()?'Still background':paused?'Play background':'Pause background';
   b.setAttribute('aria-pressed',String(!paused));
   b.setAttribute('aria-label',paused?'Play SCI video background':'Pause SCI video background');
   b.disabled=systemStill;
   b.title=still?.matches?'System reduced-motion setting is enabled':lowData()?'Data Saver uses a static background':narrow()?'Mobile uses a lightweight poster':'Click to toggle moving SCI video';
  }
 };
 function playback(){
  document.documentElement.classList.toggle('sci-ambient-paused',ambientPaused||Boolean(still?.matches));
  for(const item of videos){
   const {video,layer}=item;
   if(!mediaAllowed()||!item.visible){video.pause();layer.classList.remove('sci-video-active');continue}
   if(!video.src){video.src=VIDEO;video.load()}
   const promise=video.play();if(promise?.catch)promise.catch(()=>{layer.classList.remove('sci-video-active')});
  }
  updateButtons();
 }
 function connectLayer(layer){
  if(!layer)return;
  // Keep the video element out of the DOM until a capable viewport requests it.
  const video=document.createElement('video');video.className='sci-signal-video';video.autoplay=true;video.loop=true;video.muted=true;video.defaultMuted=true;video.playsInline=true;video.preload='none';video.poster=POSTER;video.setAttribute('aria-hidden','true');video.setAttribute('tabindex','-1');video.disablePictureInPicture=true;
  layer.insertBefore(video,layer.querySelector('.sci-signal-tint'));
  const item={video,layer,visible:true};videos.push(item);
  video.addEventListener('playing',()=>{if(mediaAllowed())layer.classList.add('sci-video-active')});
  video.addEventListener('error',()=>{layer.classList.remove('sci-video-active');video.pause()});
  if(watcher)watcher.observe(layer);
 }
 function bindButtons(){for(const button of document.querySelectorAll('.sci-ambient-toggle')){
  button.addEventListener('click',()=>{if(still?.matches)return;ambientPaused=!ambientPaused;try{localStorage.setItem(USER_KEY,ambientPaused?'1':'0')}catch{};playback()});
 }}
 function initReveals(){
  if(still?.matches||typeof IntersectionObserver==='undefined')return;
  const nodes=[...document.querySelectorAll('.editorial-intro,.premium-activity-grid > *, .threezero-tiles > *, .clubs-editorial .club-card,.genesis-field-notes .field-notes-top,.manifesto-panel,.sci-signal-ribbon,.v3-app-heading')].slice(0,45);
  if(!nodes.length)return;
  revealer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){entry.target.classList.add('sci-revealed');revealer?.unobserve(entry.target)}}},{rootMargin:'0px 0px -35px 0px',threshold:.08});
  nodes.forEach((node,i)=>{node.classList.add('sci-reveal');node.style.setProperty('--sci-delay',Math.min(i%4*65,195)+'ms');revealer.observe(node)});
  document.documentElement.classList.add('sci-motion-ready');
 }
 function initHoverLights(){if(still?.matches)return;for(const el of document.querySelectorAll('.activity-card,.club-card,.zero-tile')){
  el.classList.add('sci-hover-light');el.addEventListener('pointermove',e=>{if(e.pointerType==='touch')return;const r=el.getBoundingClientRect();el.style.setProperty('--sci-mx',`${e.clientX-r.x}px`);el.style.setProperty('--sci-my',`${e.clientY-r.y}px`)},{passive:true});
 }}
 function beforeRender(){
  ++gen;document.documentElement.classList.remove('sci-motion-ready');
  if(watcher){watcher.disconnect();watcher=null}if(revealer){revealer.disconnect();revealer=null}
  for(const {video} of videos){video.pause();video.removeAttribute('src');video.load()}
  videos=[];
 }
 function afterRender(path){route=path;
  if(typeof IntersectionObserver!=='undefined'){watcher=new IntersectionObserver(entries=>{for(const entry of entries){const item=videos.find(x=>x.layer===entry.target);if(item)item.visible=entry.isIntersecting}playback()},{threshold:.05})}
  for(const layer of document.querySelectorAll('.sci-signal-layer')){
   if(!layer.querySelector('.sci-signal-tint')){const tint=document.createElement('div');tint.className='sci-signal-tint';layer.append(tint)}
   connectLayer(layer);
  }
  const header=document.querySelector('.v3-public-heading');
  if(header&&!header.querySelector('.sci-signal-layer')){const layer=createLayer();header.prepend(layer);connectLayer(layer);
   const button=document.createElement('button');button.type='button';button.className='sci-public-ambient-control sci-ambient-toggle';header.append(button);
  }
  bindButtons();initReveals();initHoverLights();playback();
 }
 document.addEventListener('visibilitychange',playback);
 still?.addEventListener?.('change',playback);
 navigator.connection?.addEventListener?.('change',playback);
 window.addEventListener('resize',playback,{passive:true});
 window.addEventListener('pagehide',()=>{for(const {video} of videos)video.pause()});
 window.SCI_MOTION={beforeRender,afterRender,status:()=>({route,activeVideoCount:videos.filter(x=>!x.video.paused).length,ambientPaused,reduceMotion:Boolean(still?.matches),dataSaver:lowData(),mobilePosterOnly:narrow()})};
})();
