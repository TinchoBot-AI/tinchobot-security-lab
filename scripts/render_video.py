"""Render the original Spanish tutorial locally. No network, music or AI API.

Authoring requirements: Python + Pillow, ffmpeg/ffprobe. macOS `say` for
narration; on other systems provide matching .wav/.aiff clips in output/.
Only generated illustration cards; never records the user's desktop.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import textwrap
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
W,H=1920,1080
BG='#101C27';INK='#F4FAFC';MUTED='#A9C0CA';CYAN='#02CDF5';PANEL='#1B2B39';BORDER='#294354'
def font(size,bold=False,mono=False):
 candidates=([r'C:/Windows/Fonts/consola.ttf','/System/Library/Fonts/Supplemental/Courier New.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'] if mono else ([r'C:/Windows/Fonts/arialbd.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']if bold else[r'C:/Windows/Fonts/arial.ttf','/System/Library/Fonts/Supplemental/Arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']))
 for c in candidates:
  if Path(c).exists():return ImageFont.truetype(c,size)
 raise RuntimeError('Install Arial or DejaVu Sans fonts.')
def label(d,xy,text,size=32,fill=INK,bold=False,mono=False):d.text(xy,text,font=font(size,bold,mono),fill=fill,spacing=16)
def card(d,box,fill=PANEL):d.rounded_rectangle(box,radius=26,fill=fill,outline=BORDER,width=2)
def frame(scene,i,total):
 im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
 # Original TinchoBot symbol and wordmark, no external artwork.
 d.rounded_rectangle((94,64,158,128),radius=17,fill=INK)
 d.rounded_rectangle((110,82,120,109),radius=5,fill=CYAN);d.rounded_rectangle((134,82,144,109),radius=5,fill=CYAN)
 label(d,(179,70),'TinchoBot',46,bold=True);label(d,(432,81),'SECURITY LAB',24,fill=MUTED)
 label(d,(1380,88),'GUÍA · DATOS FICTICIOS',23,fill=MUTED)
 label(d,(96,190),scene['step'],25,fill=CYAN,bold=True)
 label(d,(92,244),scene['title'],72,bold=True)
 label(d,(96,446),scene['subtitle'],30,fill=MUTED)
 kind=scene['kind'];items=scene['items']
 if kind=='code':
  card(d,(96,530,1824,915));label(d,(128,550),'TERMINAL',20,fill=CYAN,bold=True)
  for j,line in enumerate(items):label(d,(132,608+j*66),line,27,mono=True)
 elif kind in ('demo','results','contracts'):
  for j,line in enumerate(items):
   y=526+j*94;card(d,(96,y,1824,y+78));label(d,(126,y+21),str(j+1).zfill(2),26,fill=CYAN,bold=True);label(d,(198,y+18),line,32,bold=j==0)
 else:
  for j,line in enumerate(items):
   y=536+j*88;d.ellipse((100,y+12,112,y+24),fill=CYAN);label(d,(141,y),line,34,bold=(kind in ('intro','finish')))
 d.line((96,1007,1824,1007),fill=BORDER,width=3)
 d.line((96,1007,96+1728*(i+1)/total,1007),fill=CYAN,width=4)
 label(d,(96,1025),'Solo lectura · Sin formularios · Sin credenciales en el informe',20,fill=MUTED)
 label(d,(1685,1023),f'{i+1:02d} / {total:02d}',22,fill=CYAN)
 return im
def timestamp(seconds):
 ms=round(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
 return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'artifacts/video'));p.add_argument('--voice',default='Mónica');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 scenes=json.loads((ROOT/'docs/video/scenes.json').read_text());subs=[];offset=0;number=1;clips=[];chapters=[]
 for i,scene in enumerate(scenes):
  stem=out/f'{i+1:02d}';png=stem.with_suffix('.png');audio=stem.with_suffix('.aiff');mp4=stem.with_suffix('.mp4');text=stem.with_suffix('.txt')
  frame(scene,i,len(scenes)).save(png);text.write_text(scene['narration'])
  if not audio.exists():
   if not shutil.which('say'):raise RuntimeError('Provide narration clips, or render on macOS with say.')
   subprocess.run(['say','-v',a.voice,'-r','166','-f',str(text),'-o',str(audio)],check=True)
  duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(audio)]))+1
  chapters.append({'start_seconds':round(offset,2),'title':scene['step']})
  words=scene['narration'].split();chunks=[' '.join(words[j:j+14]) for j in range(0,len(words),14)];speech=duration-1
  for j,chunk in enumerate(chunks):
   start=offset+j*speech/len(chunks);end=offset+(j+1)*speech/len(chunks)
   subs.append(f'{number}\n{timestamp(start)} --> {timestamp(end)}\n'+textwrap.fill(chunk,62)+'\n');number+=1
  # Readable stills with restrained fades. Audio is offline system speech.
  vf=f'fps=24,format=yuv420p,fade=t=in:st=0:d=0.25,fade=t=out:st={duration-.3}:d=0.3'
  subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-i',str(png),'-i',str(audio),'-vf',vf,'-af','apad','-t',str(duration),'-c:v','libx264','-preset','veryfast','-tune','stillimage','-crf','22','-threads','2','-c:a','aac','-b:a','128k','-movflags','+faststart',str(mp4)],check=True)
  clips.append(mp4);offset+=duration;print(f'Rendered {i+1}/{len(scenes)}',flush=True)
 srt=out/'tinchobot-security-lab-tutorial.srt';srt.write_text('\n'.join(subs))
 listing=out/'concat.txt';listing.write_text('\n'.join("file '"+p.name+"'"for p in clips)+'\n')
 combined=out/'combined.mp4';subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy',str(combined)],check=True)
 final=out/'tinchobot-security-lab-tutorial.mp4'
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(combined),'-i',str(srt),'-map','0:v','-map','0:a','-map','1:0','-c:v','copy','-c:a','copy','-c:s','mov_text','-metadata:s:s:0','language=spa','-metadata','title=TinchoBot Security Lab - Instalación y verificación','-movflags','+faststart',str(final)],check=True)
 (out/'chapters.json').write_text(json.dumps(chapters,ensure_ascii=False,indent=2))
 (ROOT/'docs/video/TRANSCRIPT.md').write_text('# Tutorial · transcripción\n\n'+'\n\n'.join('## '+s['step']+'\n\n'+s['narration']for s in scenes)+'\n')
 print(json.dumps({'video':str(final),'duration_seconds':round(offset,2),'paid_model_calls':0,'music':False}),flush=True)
if __name__=='__main__':main()
