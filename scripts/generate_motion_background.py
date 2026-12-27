"""Generate a seamless original SCI Signal background. No external assets or network calls.
Requires numpy, opencv-python, ffmpeg for BUILD only (not Windows runtime).
The generated MP4 is bundled with SCI Connect and plays without Python/canvas animation.
"""
import math, subprocess
from pathlib import Path
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'static/assets/motion'
OUT.mkdir(parents=True,exist_ok=True)
W,H,FPS,SEC=960,540,20,8
N=FPS*SEC
rng=np.random.default_rng(73642)
xx,yy=np.meshgrid(np.linspace(0,1,W,dtype=np.float32),np.linspace(0,1,H,dtype=np.float32))
# Indigo-free dark SCI evergreen environment (BGR for OpenCV).
base=np.zeros((H,W,3),np.float32)
base[:,:,0]=9 + 7*(1-yy)       # blue channel
base[:,:,1]=22 + 9*(1-yy)      # green channel
base[:,:,2]=8 + 4*(1-yy)       # red channel
# Vignetting and restrained mint/forest light, mostly in the edges.
for cx,cy,sx,sy,color,amp in [(0.15,.48,.35,.40,(24,77,27),1.0),(.86,.34,.34,.42,(30,90,26),.96),(.49,.49,.34,.35,(15,48,12),.33)]:
 g=np.exp(-((xx-cx)/sx)**2-((yy-cy)/sy)**2).astype(np.float32)*amp
 for c in range(3):base[:,:,c]+=g*color[c]
vig=np.clip((1-0.65*((xx-.50)**2+((yy-.48)*1.1)**2)),.55,1)
base*=vig[:,:,None]
base=np.clip(base,0,255).astype(np.uint8)

# Ancient-circuit traces: distributed around the edge, with a quiet logo zone.
traces=[]
for j in range(16):
 side=0 if j%2==0 else 1
 spread=(j//2)%8
 y0=int((.13+.09*spread)*H)
 x0=int((.005 if not side else .995)*W)
 elbow=int((.12 + ((spread*11)%19)/100)*W) if not side else int((.88-((spread*9)%18)/100)*W)
 end=int((.28+((j*7)%9)/100)*W) if not side else int((.72-((j*11)%9)/100)*W)
 y1=int((.16+.075*spread)*H)
 traces.append(np.array([(x0,y0),(elbow,y0),(elbow,y1),(end,y1)],np.int32))
# Curved fiber data streams; periodic pulses ride these lines.
streams=[]
for j in range(12):
 ybase=(.12+j*.062)*H
 amp=8+j%3*4
 pts=[]
 for x in range(0,W+10,10):
  y=ybase+amp*math.sin((x/W)*2*math.pi*1.2+j*.65)+4*math.sin((x/W)*2*math.pi*2+j*.2)
  pts.append([x,int(y)])
 streams.append(np.array(pts,np.int32))

static=base.copy()
for t in traces:
 cv2.polylines(static,[t],False,(35,89,43),1,cv2.LINE_AA)
 cv2.circle(static,tuple(t[-1]),2,(70,160,80),-1,cv2.LINE_AA)
for pts in streams:
 cv2.polylines(static,[pts],False,(25,52,29),1,cv2.LINE_AA)
# Engineering grid along lower edge (perspective, unobtrusive).
for i in range(15):
 x=int(i*(W/14)); cv2.line(static,(x,H),(int(W*.51+(x-W*.51)*.39),int(H*.56)),(23,52,28),1,cv2.LINE_AA)
for y in [.63,.69,.77,.88,.97]:
 cv2.line(static,(0,int(H*y)),(W,int(H*y)),(21,46,25),1,cv2.LINE_AA)

p=OUT/'sci-signal-loop.mp4'
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','medium','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(p)]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
poster=None
for i in range(N):
 phase=2*math.pi*i/N
 frame=static.copy()
 light=np.zeros_like(frame)
 # Sprite particles: local data-pulse clusters along SCI circuit paths.
 for k,pts in enumerate(streams):
  # integer cycle makes first/last frame adjacent in time; no jump in modulo wrap
  progress=((i/N)*(1+(k%3)) + k*.113)%1
  ix=int(progress*(len(pts)-1)); x,y=map(int,pts[ix]);
  # small green glowing pulses travel on the exact stream path
  cv2.circle(light,(x,y),4,(88,231,119),-1,cv2.LINE_AA)
  cv2.circle(frame,(x,y),2,(109,249,164),-1,cv2.LINE_AA)
  for off in (9,18):
   b=max(0,ix-off);cv2.circle(light,tuple(pts[b]),1,(28,101,54),-1,cv2.LINE_AA)
 # A few floating circuit nodes pulse in time, using periodic offsets.
 for t,pts in enumerate(traces):
  x,y=map(int,pts[-1]); opacity=(math.sin(phase*(1+t%3)+t*.76)+1)*.5
  r=2+int(opacity*2)
  cv2.circle(light,(x,y),r,(30+int(opacity*40),100+int(opacity*130),50+int(opacity*60)),-1,cv2.LINE_AA)
 # Floating dust around the periphery, not behind central emblem
 for j in range(31):
  side=j%2
  xbase=.05+(j%7)*.033 if side==0 else .95-(j%7)*.033
  ybase=.12+((j*37)%79)/100
  x=int((xbase+.016*math.sin(phase*(1+(j%2))+j*.7))*W)
  y=int((ybase+.014*math.cos(phase*(1+(j%3))+j*.3))*H)%H
  intensity=.4+.6*(.5+.5*math.sin(phase*(1+(j%3))+j*2.3))
  cv2.circle(light,(x,y),1+(j%3==0),(int(42*intensity),int(132*intensity),int(60*intensity)),-1,cv2.LINE_AA)
 # Bloom applied solely to emissive mask; no massive full-screen GPU postprocess needed.
 bloom=cv2.GaussianBlur(light,(0,0),sigmaX=10,sigmaY=10)
 frame=cv2.addWeighted(frame,.98,bloom,.95,0)
 frame=cv2.addWeighted(frame,1,light,.78,0)
 # Tiny global 'breathe' at exactly cyclic frequency.
 center=(.5+.5*math.sin(phase))*.055
 frame=np.clip(frame.astype(np.float32)*(1+center),0,255).astype(np.uint8)
 if i==int(N*.2):poster=frame.copy()
 try:proc.stdin.write(frame.tobytes())
 except BrokenPipeError:raise RuntimeError('ffmpeg pipe ended early')
proc.stdin.close()
code=proc.wait()
if code:raise RuntimeError(f'ffmpeg failure: {code}')
cv2.imwrite(str(OUT/'sci-signal-poster.jpg'),poster,[cv2.IMWRITE_JPEG_QUALITY,90])
print('Generated',p, p.stat().st_size,'bytes, poster', (OUT/'sci-signal-poster.jpg').stat().st_size,'bytes')
