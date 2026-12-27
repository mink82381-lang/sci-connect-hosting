/**
 * SCI Connect V3 — Particle Genesis / true WebGL particles-to-mesh.
 * Zero runtime dependencies. Uses the same authored extrusion geometry as V2,
 * samples real triangle faces by area, and draws one buffer-backed point cloud.
 * The final lit 3D mesh occupies the exact same model coordinates.
 * No bitmap cross-fade is used in the WebGL reveal.
 */
(() => {
 'use strict';
 let cleanup=null;
 const vertexSource=`
 attribute vec3 aPosition;attribute vec3 aNormal;attribute vec3 aColor;
 uniform float uYaw,uPitch,uAspect;varying vec3 vNormal,vColor,vPosition;
 void main(){
 float cy=cos(uYaw),sy=sin(uYaw),cx=cos(uPitch),sx=sin(uPitch);
 mat3 rx=mat3(1.,0.,0.,0.,cx,sx,0.,-sx,cx);
 mat3 ry=mat3(cy,0.,-sy,0.,1.,0.,sy,0.,cy);
 mat3 r=ry*rx;vec3 pos=r*aPosition;
 vPosition=pos;vNormal=normalize(r*aNormal);vColor=aColor;
 float z=pos.z-6.8;float f=2.65;
 gl_Position=vec4(pos.x*f/uAspect,pos.y*f,-1.001*z-.2,-z);
 }`;
 const fragmentSource=`
 precision mediump float;varying vec3 vNormal,vColor,vPosition;uniform float uReveal;
 void main(){
 vec3 n=normalize(vNormal),l1=normalize(vec3(-.4,.8,1.)),l2=normalize(vec3(.9,-.4,.7));
 float light=max(0.,dot(n,l1)),secondary=max(0.,dot(n,l2));
 vec3 viewDir=normalize(vec3(0.,0.,6.8)-vPosition),halfway=normalize(l1+viewDir);
 float spec=pow(max(dot(n,halfway),0.),36.)*.56;
 float rim=pow(1.-max(0.,dot(n,viewDir)),3.);
 vec3 col=vColor*(.48+.46*light+.16*secondary)+vec3(.52,.90,.65)*spec+vec3(.23,.66,.45)*rim*.26;
 gl_FragColor=vec4(pow(col,vec3(.87)),uReveal);
 }`;
 const pointVertex=`
 attribute vec3 aStart,aTarget,aColor,aSeed;
 uniform float uProgress,uTime,uYaw,uPitch,uAspect,uDpr;
 varying vec3 vColor;varying float vAlpha;
 void main(){
 float arrival=clamp((uProgress-.10-aSeed.x*.25)/.68,0.,1.);
 float eased=arrival*arrival*(3.-2.*arrival);
 vec3 pos=mix(aStart,aTarget,eased);
 float turbulence=(1.-eased)*(.07+.16*aSeed.y);
 pos+=turbulence*vec3(sin(uTime*.0015+aSeed.z*11.+aTarget.y*3.),cos(uTime*.0012+aSeed.x*8.),sin(uTime*.0011+aSeed.y*13.));
 float cy=cos(uYaw),sy=sin(uYaw),cx=cos(uPitch),sx=sin(uPitch);
 mat3 rx=mat3(1.,0.,0.,0.,cx,sx,0.,-sx,cx);
 mat3 ry=mat3(cy,0.,-sy,0.,1.,0.,sy,0.,cy);
 vec3 p=ry*rx*pos;float z=p.z-6.8;
 gl_Position=vec4(p.x*2.65/uAspect,p.y*2.65,-1.001*z-.2,-z);
 gl_PointSize=clamp((1.5+aSeed.y*1.9)*uDpr*(6.8/max(3.,-z)),1.1,7.5);
 vColor=mix(aColor,vec3(.70,1.,.82),.24+.32*aSeed.y);
 float ignition=smoothstep(0.,.18,uProgress)*smoothstep(0.,.13,uProgress+aSeed.z*.12);
 float dissolve=1.-smoothstep(.76,.97,uProgress);
 vAlpha=ignition*dissolve*(.63+.37*aSeed.z);
 }`;
 const pointFragment=`
 precision mediump float;varying vec3 vColor;varying float vAlpha;
 void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(d>1.)discard;
 float core=pow(1.-d,1.65);gl_FragColor=vec4(vColor,vAlpha*core);
 }`;
  function mesh(){
    const vertices=[],normals=[],colors=[];
    const src=(x,y,z)=>[(x-300)/135,(300-y)/135,z];
    function triangle(a,b,c,n,color){for(const p of [a,b,c]){vertices.push(...p);normals.push(...n);colors.push(...color)}}
    function face(a,b,c,d,n,color){triangle(a,b,c,n,color);triangle(a,c,d,n,color)}
    function extrudePolygon(points,front,side,thick=0.2){
      const center=points.reduce((acc,p)=>[acc[0]+p[0]/points.length,acc[1]+p[1]/points.length],[0,0]);
      const inner=points.map(p=>[center[0]+(p[0]-center[0])*0.955,center[1]+(p[1]-center[1])*0.955]);
      const frontPts=inner.map(([x,y])=>src(x,y,thick+0.06));
      const edgePts=points.map(([x,y])=>src(x,y,thick));
      const backPts=points.map(([x,y])=>src(x,y,-thick));
      for(let i=1;i<frontPts.length-1;i++)triangle(frontPts[0],frontPts[i],frontPts[i+1],[0,0,1],front);
      for(let i=1;i<backPts.length-1;i++)triangle(backPts[0],backPts[i+1],backPts[i],[0,0,-1],side.map(c=>c*0.66));
      for(let i=0;i<points.length;i++){
        const j=(i+1)%points.length;
        const p=edgePts[i], q=edgePts[j], normal=[q[1]-p[1],p[0]-q[0],0];
        const mag=Math.hypot(...normal)||1;
        face(p,backPts[i],backPts[j],q,normal.map(v=>v/mag),side);
        face(frontPts[i],p,q,frontPts[j],[0,0.2,0.98],front.map(c=>Math.min(1,c*1.12)));
      }
    }
    // Ordered anti-clockwise in model coordinates; outlines match the original green strokes.
    extrudePolygon([[115,355],[211,355],[392,52],[289,52]],[.34,.78,.37],[.10,.34,.20]);
    extrudePolygon([[189,566],[286,566],[467,254],[359,254]],[.08,.65,.30],[.04,.29,.16]);
    function annulus(cx,cy,outer,inner,color,side){
      const steps=64,front=.26,back=-.16;
      for(let k=0;k<steps;k++){
        const a=(k/steps)*Math.PI*2,b=((k+1)/steps)*Math.PI*2;
        const o1=src(cx+outer*Math.cos(a),cy+outer*Math.sin(a),front),o2=src(cx+outer*Math.cos(b),cy+outer*Math.sin(b),front);
        const i1=src(cx+inner*Math.cos(a),cy+inner*Math.sin(a),front),i2=src(cx+inner*Math.cos(b),cy+inner*Math.sin(b),front);
        const ob1=src(cx+outer*Math.cos(a),cy+outer*Math.sin(a),back),ob2=src(cx+outer*Math.cos(b),cy+outer*Math.sin(b),back);
        const ib1=src(cx+inner*Math.cos(a),cy+inner*Math.sin(a),back),ib2=src(cx+inner*Math.cos(b),cy+inner*Math.sin(b),back);
        face(o1,i1,i2,o2,[0,0,1],color);
        face(ob1,ob2,ib2,ib1,[0,0,-1],side);
        face(o1,o2,ob2,ob1,[Math.cos((a+b)/2),Math.sin((a+b)/2),0],side);
        face(i2,i1,ib1,ib2,[-Math.cos((a+b)/2),-Math.sin((a+b)/2),0],side);
      }
    }
    annulus(414,520,49,12,[.13,.22,.23],[.06,.12,.12]);
    annulus(437,452,22,0,[.65,.88,.62],[.17,.47,.28]);
    return {vertices:new Float32Array(vertices),normals:new Float32Array(normals),colors:new Float32Array(colors)};
  }
 function shader(gl,type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){const message=gl.getShaderInfoLog(s);gl.deleteShader(s);throw Error(message)}return s}
 function program(gl,vert,frag){const v=shader(gl,gl.VERTEX_SHADER,vert),f=shader(gl,gl.FRAGMENT_SHADER,frag),p=gl.createProgram();gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);gl.deleteShader(v);gl.deleteShader(f);if(!gl.getProgramParameter(p,gl.LINK_STATUS)){const message=gl.getProgramInfoLog(p);gl.deleteProgram(p);throw Error(message)}return p}
 function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
 function sampledPoints(model,n){
  const random=rng(0x5C12026),tr=model.vertices,colors=model.colors;
  const cumulative=new Float64Array(tr.length/9);let sum=0;
  for(let t=0;t<cumulative.length;t++){
   const o=t*9,ax=tr[o+3]-tr[o],ay=tr[o+4]-tr[o+1],az=tr[o+5]-tr[o+2],bx=tr[o+6]-tr[o],by=tr[o+7]-tr[o+1],bz=tr[o+8]-tr[o+2];
   sum+=Math.max(1e-8,.5*Math.hypot(ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx));cumulative[t]=sum;
  }
  const start=new Float32Array(n*3),target=new Float32Array(n*3),color=new Float32Array(n*3),seeds=new Float32Array(n*3);
  for(let i=0;i<n;i++){
   const pick=random()*sum;let lo=0,hi=cumulative.length-1;
   while(lo<hi){const mid=(lo+hi)>>1;if(cumulative[mid]<pick)lo=mid+1;else hi=mid}
   const o=lo*9,r1=Math.sqrt(random()),r2=random(),w0=1-r1,w1=r1*(1-r2),w2=r1*r2;
   for(let d=0;d<3;d++){
    target[i*3+d]=tr[o+d]*w0+tr[o+3+d]*w1+tr[o+6+d]*w2;
    color[i*3+d]=colors[o+d]*w0+colors[o+3+d]*w1+colors[o+6+d]*w2;
   }
   const angle=random()*Math.PI*2,phi=Math.acos(2*random()-1),radius=2.1+random()*2.5;
   // A 3D shell rather than flat screen-space confetti.
   start[i*3]=Math.cos(angle)*Math.sin(phi)*radius;
   start[i*3+1]=Math.sin(angle)*Math.sin(phi)*radius*.82;
   start[i*3+2]=Math.cos(phi)*radius*.74;
   seeds[i*3]=random();seeds[i*3+1]=random();seeds[i*3+2]=random();
  }
  return {start,target,color,seeds,count:n};
 }
 const DURATION=6600;
 function mount(){
  const canvas=document.getElementById('sci-3d-canvas');if(!canvas)return;
  const host=canvas.closest('.logo-reveal');if(!host)return;
  const signin=host.dataset.genesisContext==='signin';
  const duration=signin?5000:DURATION;
  const toggle=document.getElementById('sci-motion-toggle'),skip=document.getElementById('sci-intro-skip'),status=document.getElementById('sci-genesis-status');
  const signalController=new AbortController(),signal=signalController.signal;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let paused=reduced,playing=!reduced,completed=reduced,elapsed=completed?duration:0,prevTime=0,angle=-.22,pitch=.055,targetPitch=.055,drag=false,dragAt=0,dragAngle=0,raf=0,visible=true,alive=true;
  let gl=null,progMesh=null,progPoints=null,buffers=[],drawCount=0,particleCount=0,observer=null;
  const diag={mode:'fallback',particleCount:0,phase:completed?'complete':'initial',ready:false,paused,frames:0};
  window.SCI3D.status=()=>({...diag});
  const setStatus=s=>{diag.phase=s;host.dataset.genesisState=s;if(status)status.textContent=s==='complete'?'3D emblem formed':s==='fallback'?'SCI logo ready':s==='paused'?'Motion paused':s==='assembly'?'SCI emblem assembling':'Preparing SCI emblem';};
  const setControls=()=>{if(toggle){toggle.setAttribute('aria-pressed',String(!paused));const label=toggle.querySelector('span');if(label)label.textContent=paused?'Resume motion':'Pause motion'}if(skip)skip.hidden=completed;};
  let fallbackImage=null;
  const fallback=()=>{
    diag.mode='fallback';diag.ready=true;completed=true;playing=false;host.classList.remove('webgl-ready');host.classList.add('genesis-fallback');setStatus('fallback');setControls();
    fallbackImage=host.querySelector('.sci-logo-fallback');
  };
  const isSlow=()=>window.innerWidth<600||navigator.hardwareConcurrency&&navigator.hardwareConcurrency<=4;
  try{gl=canvas.getContext('webgl',{alpha:true,antialias:true,premultipliedAlpha:false,powerPreference:'high-performance'});if(!gl)throw Error('WebGL unavailable');
    progMesh=program(gl,vertexSource,fragmentSource);progPoints=program(gl,pointVertex,pointFragment);
    const model=mesh();drawCount=model.vertices.length/3;
    const isMobile=window.innerWidth<700,isTablet=window.innerWidth<1120;
    particleCount=reduced?0:isMobile?(isSlow()?3000:6500):isTablet?10000:18500;
    const pts=sampledPoints(model,Math.max(1,particleCount));
    function bindAttribute(prog,name,data){const loc=gl.getAttribLocation(prog,name);if(loc<0)return;const buf=gl.createBuffer();buffers.push(buf);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,0,0)}
    gl.useProgram(progMesh);bindAttribute(progMesh,'aPosition',model.vertices);bindAttribute(progMesh,'aNormal',model.normals);bindAttribute(progMesh,'aColor',model.colors);
    // Attribute arrays are program-specific and must be explicitly rebound when switching programs.
    // Use the saved buffer objects to avoid reallocating large point arrays each frame.
    const meshBuffers=buffers.slice();const pointBuffers=[];
    for(const [name,data] of [['aStart',pts.start],['aTarget',pts.target],['aColor',pts.color],['aSeed',pts.seeds]]){
      const buf=gl.createBuffer();buffers.push(buf);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);pointBuffers.push([name,buf]);
    }
    function attach(prog,list,names){gl.useProgram(prog);for(let i=0;i<list.length;i++){
      const name=names?names[i]:list[i][0],buf=names?list[i]:list[i][1];const loc=gl.getAttribLocation(prog,name);
      if(loc<0)continue;gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,0,0);
    }}
    const mu={yaw:gl.getUniformLocation(progMesh,'uYaw'),pitch:gl.getUniformLocation(progMesh,'uPitch'),aspect:gl.getUniformLocation(progMesh,'uAspect'),reveal:gl.getUniformLocation(progMesh,'uReveal')};
    const pu={yaw:gl.getUniformLocation(progPoints,'uYaw'),pitch:gl.getUniformLocation(progPoints,'uPitch'),aspect:gl.getUniformLocation(progPoints,'uAspect'),progress:gl.getUniformLocation(progPoints,'uProgress'),time:gl.getUniformLocation(progPoints,'uTime'),dpr:gl.getUniformLocation(progPoints,'uDpr')};
    gl.clearColor(0,0,0,0);gl.disable(gl.CULL_FACE);
    function resize(){let r=canvas.getBoundingClientRect();if(!r.width||!r.height)return 1;let dpr=Math.min(window.devicePixelRatio||1,isMobile?1.25:1.6);let w=Math.round(r.width*dpr),h=Math.round(r.height*dpr);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}gl.viewport(0,0,w,h);return dpr}
    function draw(t){const dpr=resize(),aspect=canvas.width/Math.max(1,canvas.height),progress=Math.min(1,elapsed/duration);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      if(progress<.99){
        gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
        attach(progPoints,pointBuffers);gl.uniform1f(pu.yaw,angle);gl.uniform1f(pu.pitch,pitch);gl.uniform1f(pu.aspect,aspect);gl.uniform1f(pu.progress,progress);gl.uniform1f(pu.time,t);gl.uniform1f(pu.dpr,dpr);gl.drawArrays(gl.POINTS,0,pts.count);
      }
      if(progress>.72){
        gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.depthMask(progress>.98);
        gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
        attach(progMesh,meshBuffers,['aPosition','aNormal','aColor']);
        gl.uniform1f(mu.yaw,angle);gl.uniform1f(mu.pitch,pitch);gl.uniform1f(mu.aspect,aspect);gl.uniform1f(mu.reveal,Math.min(1,Math.max(0,(progress-.72)/.24)));gl.drawArrays(gl.TRIANGLES,0,drawCount);gl.depthMask(true);
      }
    }
    function tick(t){raf=0;if(!alive||!visible||document.hidden)return;const dt=prevTime?Math.min(50,t-prevTime):16;prevTime=t;
      if(!paused){if(playing){elapsed=Math.min(duration,elapsed+dt);if(elapsed>=duration){playing=false;completed=true;setControls();setStatus('complete');}}
        if(completed&&!drag)angle+=dt*.00018;pitch+=(targetPitch-pitch)*.065;
      }
      diag.frames++;diag.paused=paused;draw(t);if(!paused)raf=requestAnimationFrame(tick);
    }
    const begin=()=>{if(!alive||!visible||document.hidden||paused)return;if(raf)cancelAnimationFrame(raf);prevTime=0;raf=requestAnimationFrame(tick)};
    const drawOnce=()=>{if(raf)cancelAnimationFrame(raf);raf=0;draw(performance.now())};
    function skipReveal(){elapsed=duration;completed=true;playing=false;setStatus('complete');setControls();drawOnce();begin();}
    function toggleMotion(){paused=!paused;if(paused){cancelAnimationFrame(raf);raf=0;drawOnce();setStatus('paused')}else{setStatus(completed?'complete':'assembly');begin()}setControls();}
    skip?.addEventListener('click',skipReveal,{signal});toggle?.addEventListener('click',toggleMotion,{signal});
    host.addEventListener('pointerdown',e=>{if(e.target.closest('button,a'))return;drag=true;dragAt=e.clientX;dragAngle=angle;host.setPointerCapture?.(e.pointerId)},{signal});
    host.addEventListener('pointermove',e=>{const r=host.getBoundingClientRect();const x=(e.clientX-r.left)/Math.max(r.width,1)-.5,y=(e.clientY-r.top)/Math.max(r.height,1)-.5;targetPitch=Math.max(-.16,Math.min(.2,y*.32));if(drag){angle=dragAngle+(e.clientX-dragAt)*.006;drawOnce();}host.style.setProperty('--pointer-x',String(x*2));host.style.setProperty('--pointer-y',String(y*2))},{signal});
    host.addEventListener('pointerup',()=>drag=false,{signal});host.addEventListener('pointercancel',()=>drag=false,{signal});host.addEventListener('pointerleave',()=>{if(!drag)targetPitch=.055},{signal});
    observer=new IntersectionObserver(e=>{visible=e[0]?.isIntersecting??false;if(!visible){cancelAnimationFrame(raf);raf=0}else begin()},{threshold:.03});observer.observe(canvas);
    document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelAnimationFrame(raf);raf=0}else begin()},{signal});
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();cancelAnimationFrame(raf);raf=0;fallback()},{signal});
    host.classList.add('webgl-ready');diag.mode='webgl';diag.particleCount=particleCount;diag.ready=true;setStatus(completed?'complete':'assembly');setControls();drawOnce();begin();
    cleanup=()=>{alive=false;cancelAnimationFrame(raf);signalController.abort();observer?.disconnect();for(const b of buffers)gl.deleteBuffer(b);if(progMesh)gl.deleteProgram(progMesh);if(progPoints)gl.deleteProgram(progPoints);host.classList.remove('webgl-ready');};
  }catch(err){console.warn('SCI Genesis — running accessible fallback:',err);fallback();
    skip?.addEventListener('click',()=>{host.classList.add('fallback-finished')},{signal});
    toggle?.addEventListener('click',()=>{paused=!paused;diag.paused=paused;host.classList.toggle('motion-paused',paused);setControls()},{signal});
    cleanup=()=>{alive=false;signalController.abort();observer?.disconnect();for(const b of buffers)gl?.deleteBuffer(b);if(progMesh)gl?.deleteProgram(progMesh);if(progPoints)gl?.deleteProgram(progPoints)};
  }
 }
 window.SCI3D={mount(){this.unmount();mount()},unmount(){if(cleanup)cleanup();cleanup=null},status:()=>({mode:'not-mounted',particleCount:0,ready:false})};
})();
