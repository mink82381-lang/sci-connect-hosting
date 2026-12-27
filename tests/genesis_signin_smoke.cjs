/** SCI Connect V3 — deterministic graphics-engine wiring test.
 * A WebGL API mock verifies geometry buffer allocation, renderer initialization,
 * particle budget, GPU draw commands, skip/pause controls,
 * and unmount cleanup. This is NOT visual proof of GPU rendering. */
const vm=require('vm'),fs=require('fs'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/../static/hero3d.js','utf8');
let nextProgram=0,draws=[],bufferLengths=[],deleted=0;
const G={
 VERTEX_SHADER:35633,FRAGMENT_SHADER:35632,COMPILE_STATUS:35713,LINK_STATUS:35714,ARRAY_BUFFER:34962,STATIC_DRAW:35044,FLOAT:5126,
 TRIANGLES:4,POINTS:0,DEPTH_TEST:2929,CULL_FACE:2884,COLOR_BUFFER_BIT:16384,DEPTH_BUFFER_BIT:256,LEQUAL:515,BLEND:3042,SRC_ALPHA:770,ONE_MINUS_SRC_ALPHA:771,
 createShader:(type)=>({type}),shaderSource(){},compileShader(){},getShaderParameter:()=>true,getShaderInfoLog:()=>'',deleteShader(){},
 createProgram:()=>({id:++nextProgram}),attachShader(){},linkProgram(){},getProgramParameter:()=>true,getProgramInfoLog:()=>'',deleteProgram(){deleted++},
 createBuffer:()=>({}),bindBuffer(_target,b){this._current=b},bufferData(_target,data){bufferLengths.push(data.length)},deleteBuffer(){deleted++},
 getAttribLocation:(_p,name)=>({aPosition:0,aNormal:1,aColor:2,aStart:0,aTarget:1,aSeed:3})[name]??-1,
 enableVertexAttribArray(){},vertexAttribPointer(){},getUniformLocation:(_p,name)=>name,useProgram(){},uniform1f(){},enable(){},disable(){},depthFunc(){},clearColor(){},viewport(){},clear(){},blendFunc(){},depthMask(){},
 drawArrays(type,_first,count){draws.push({type,count})}
};
function el(){return {listeners:{},hidden:false,dataset:{},style:{setProperty(){}},classList:{add(){},remove(){},toggle(){}},setAttribute(){},addEventListener(name,fn){this.listeners[name]=fn},removeEventListener(name){delete this.listeners[name]},querySelector(s){if(s==='span')return {textContent:''};return null},getBoundingClientRect:()=>({width:480,height:480,left:0,top:0})}}
const host=el(),canvas=el(),toggle=el(),skip=el(),replay=el(),status=el();canvas.closest=()=>host;host.dataset.genesisContext='signin';canvas.getContext=()=>G;
const elements={'sci-3d-canvas':canvas,'sci-motion-toggle':toggle,'sci-intro-skip':skip,'sci-intro-replay':replay,'sci-genesis-status':status};
let callbacks=[],canceled=new Set(),lastRaf=0;const storage=new Map();
const ctx={console,Float32Array,Float64Array,Math,window:{innerWidth:1440,devicePixelRatio:1,matchMedia:()=>({matches:false}),SCI3D:null},navigator:{hardwareConcurrency:8},document:{getElementById:k=>elements[k],hidden:false,addEventListener(){},removeEventListener(){}},sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},
 performance:{now:()=>500},requestAnimationFrame:fn=>{callbacks.push({id:++lastRaf,fn});return lastRaf},cancelAnimationFrame:id=>canceled.add(id),IntersectionObserver:class{constructor(fn){this.callback=fn}observe(){this.callback([{isIntersecting:true}])}disconnect(){}},AbortController,
};
vm.runInNewContext(src,ctx);
ctx.window.SCI3D.mount();let diag=ctx.window.SCI3D.status();
assert.strictEqual(diag.mode,'webgl');assert.strictEqual(diag.particleCount,18500);assert.ok(bufferLengths.some(x=>x===18500*3),'real point buffer missing');
function frames(n){for(let i=0;i<n;i++){let f=callbacks.shift();if(!f)break;if(!canceled.has(f.id))f.fn((i+1)*16)}}
frames(30);assert.ok(draws.some(x=>x.type===G.POINTS&&x.count===18500),'no GPU point draw call');
assert.ok(typeof skip.listeners.click==='function','skip control missing');skip.listeners.click();diag=ctx.window.SCI3D.status();assert.strictEqual(diag.phase,'complete');
assert.ok(!replay.listeners.click,'Replay Reveal button should not be wired in V3.2');
toggle.listeners.click();assert.strictEqual(ctx.window.SCI3D.status().phase,'paused');
ctx.window.SCI3D.unmount();assert.ok(deleted>=6,'buffer/program cleanup missing');
ctx.window.SCI3D.mount();assert.strictEqual(ctx.window.SCI3D.status().phase,'assembly','New page mount must restart particle reconstruction');ctx.window.SCI3D.unmount();
console.log('Sign-in 3D engine mock passed: separate intro, GPU particles, refresh-safe controls and cleanup');
