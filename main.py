"""Положите рядом с minicraft_3d_full_update.py и запустите один раз."""
import os, shutil
folder=os.path.dirname(os.path.abspath(__file__))
game=os.path.join(folder,'minicraft_3d_full_update.py')
NEW=r'''# ----- Модели персонажей и анимация -----
def box(out,pos,head,o,s,col,pitch_a=0.,pivot=None,roll=0.,decal=False):
 """Блок модели: поворот вокруг сустава, затем по направлению взгляда."""
 ox,oy,oz=o;hx,hy,hz=s[0]/2,s[1]/2,s[2]/2
 ch,sh=math.cos(head),math.sin(head);ca,sa=math.cos(pitch_a),math.sin(pitch_a);cr,sr=math.cos(roll),math.sin(roll)
 def tr(x,y,z):
  if pivot:
   ax,ay,az=pivot;dx,dy,dz=x-ax,y-ay,z-az
   dx,dy=dx*cr-dy*sr,dx*sr+dy*cr
   dy,dz=dy*ca+dz*sa,dz*ca-dy*sa
   x,y,z=ax+dx,ay+dy,az+dz
  return pos[0]+x*ch+z*sh,pos[1]+y,pos[2]-x*sh+z*ch
 v=[tr(ox+i*hx,oy+j*hy,oz+k*hz) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
 mid=tr(ox,oy,oz)
 ids=((0,1,2,3),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,2,6,7),(0,1,5,4))
 for n,(q,sd) in enumerate(zip(ids,(.72,.82,.76,.86,1.0,.58))):
  if decal and n!=1:continue
  c=[sum(v[i][k] for i in q)/4 for k in range(3)]
  if sum((c[k]-mid[k])*(cam[k]-c[k]) for k in range(3))<=0:continue
  face=project_face([v[i] for i in q])
  if face:out.append((face[0]-(.2 if decal else 0),face[1],tuple(int(a*sd) for a in col)))

def animate(st,x,z,head):
 """Фаза шага растёт с пройденным путём; стоя конечности плавно опускаются."""
 dx,dz=x-st.get('lx',x),z-st.get('lz',z);d=math.hypot(dx,dz)
 if d>1:d=0  # телепорт
 st['lx'],st['lz']=x,z
 moving=d>.002
 st['amp']=st.get('amp',0)*.75+(.25 if moving else 0)
 st['walk']=st.get('walk',0)+d*4.5
 if head is None:
  head=st.get('head',0)
  if moving:head=math.atan2(dx,dz)
 st['head']=head
 return math.sin(st['walk'])*st['amp']*.7,head

player_anim={}
def draw_player():
 """Герой в третьем лице: руки и ноги качаются при ходьбе."""
 if not third_person:return []
 s,head=animate(player_anim,px,pz,yaw)
 out=[];pos=(px,py-1.6,pz)
 def b(o,sz,col,**k):box(out,pos,head,o,sz,col,**k)
 skin=(190,143,105);shirt=(35,145,165);hair=(75,43,25)
 for side in (-1,1):
  leg=dict(pitch_a=s*side,pivot=(side*.16,.82,0))
  b((side*.16,.50,0),(.28,.64,.29),(48,91,170),**leg)
  b((side*.16,.09,.02),(.29,.18,.34),(60,55,55),**leg)
  arm=dict(pitch_a=-s*side,pivot=(side*.43,1.55,0))
  b((side*.43,1.40,0),(.23,.32,.27),shirt,**arm)
  b((side*.43,1.03,0),(.22,.42,.25),skin,**arm)
 b((0,1.22,0),(.62,.78,.34),shirt)
 b((0,1.87,0),(.50,.50,.50),skin)
 b((0,2.16,-.01),(.53,.12,.53),hair)
 b((0,1.92,-.24),(.53,.40,.06),hair)
 for ex in (-.12,.12):
  b((ex,1.92,.26),(.11,.07,0),(245,245,245),decal=True)
  b((ex*.85,1.92,.262),(.055,.07,0),(45,65,150),decal=True)
 b((0,1.73,.263),(.18,.05,0),(115,55,45),decal=True)
 return out

def draw_mobs(world_faces):
 """Блочные модели персонажей с анимацией."""
 out=list(world_faces);t=pygame.time.get_ticks()/1000
 for m in mobs:
  if math.hypot(m['x']-cam[0],m['z']-cam[2])>14:continue
  kind=m['type'];s,head=animate(m,m['x'],m['z'],None)
  pos=(m['x'],m['y'],m['z'])
  def b(x,y,z,w,h,d,col,**k):box(out,pos,head,(x,y,z),(w,h,d),col,**k)
  def dot(x,y,z,w,h,col):b(x,y,z,w,h,0,col,decal=True)
  def limb(x,top,z,w,ln,col,a,foot=None):
   k=dict(pitch_a=a,pivot=(x,top,z))
   b(x,top-ln/2,z,w,ln,w,col,**k)
   if foot:b(x,top-ln+.07,z,w+.02,.14,w+.02,foot,**k)
  black=(20,20,20);white=(240,240,240)
  if kind=='zombie':
   g=(75,140,75)
   for i in (-1,1):
    limb(i*.16,.75,0,.27,.75,(55,55,130),s*i,(70,70,70))
    limb(i*.43,1.42,0,.22,.70,g,1.45+s*i*.2)  # руки вытянуты вперёд
   b(0,1.11,0,.62,.72,.34,(40,135,140));dot(.12,.95,.18,.18,.16,g)
   b(0,1.73,0,.50,.50,.50,g)
   for i in (-1,1):dot(i*.12,1.76,.26,.11,.07,black)
   dot(0,1.60,.261,.20,.06,(40,70,40))
  elif kind=='skeleton':
   bone=(215,215,200)
   for i in (-1,1):
    limb(i*.13,.78,0,.13,.78,bone,s*i)
    limb(i*.34,1.42,0,.12,.70,bone,1.2 if i>0 else -s)
   b(0,.82,0,.42,.12,.20,bone);b(0,1.12,-.02,.11,.55,.11,bone)
   for y in (1.02,1.19,1.36):b(0,y,0,.48,.08,.24,bone)
   b(0,1.73,0,.48,.48,.48,bone)
   for i in (-1,1):dot(i*.11,1.77,.25,.11,.10,black)
   dot(0,1.60,.251,.24,.04,(70,70,70))
   b(.34,1.20,.70,.05,.85,.06,(120,80,40))  # лук
  elif kind=='villager':
   skin=(190,140,105);robe=(115,75,50)
   for i in (-1,1):limb(i*.14,.55,0,.24,.55,(70,50,40),s*i)
   b(0,.95,0,.62,.95,.40,robe);b(0,1.15,.24,.70,.22,.22,(95,62,42))
   b(0,1.15,.36,.22,.18,.04,skin);b(0,1.72,0,.50,.58,.48,skin)
   dot(0,1.84,.25,.36,.06,(60,40,25))
   for i in (-1,1):dot(i*.11,1.77,.251,.09,.07,(40,120,60))
   b(0,1.62,.31,.13,.28,.14,(165,115,85))
  elif kind=='enderman':
   c=(30,22,42)
   for i in (-1,1):
    limb(i*.14,1.45,0,.13,1.45,c,s*i*.8)
    limb(i*.33,2.20,0,.11,1.35,c,-s*i*.8)
   b(0,1.83,0,.48,.75,.26,c);b(0,2.45,0,.48,.45,.45,c)
   for i in (-1,1):dot(i*.13,2.44,.235,.17,.07,(225,110,245))
  elif kind=='golem':
   c=(185,185,175)
   for i in (-1,1):
    limb(i*.25,.85,0,.32,.85,(150,150,145),s*i*.6)
    limb(i*.66,1.90,0,.27,1.35,c,-s*i*.6)
   b(0,.95,0,.55,.30,.40,(140,135,130));b(0,1.55,0,1.02,.90,.55,c)
   b(0,2.23,.05,.50,.52,.46,c);b(0,2.10,.34,.13,.30,.14,(160,140,120))
   for i in (-1,1):dot(i*.12,2.28,.29,.10,.07,(170,40,30))
   for x,y in ((-.3,1.75),(-.22,1.55),(.28,1.30)):dot(x,y,.285,.10,.26,(75,125,55))
  elif kind=='creeper':
   g=(60,170,60)
   for i in (-1,1):
    for j in (-1,1):limb(i*.18,.45,j*.24,.28,.45,(40,120,45),s*i*j)
   b(0,.87,0,.52,.86,.32,g);b(0,1.55,0,.55,.52,.52,g)
   for x,y in ((-.14,1.05),(.12,.75),(-.05,.55)):dot(x,y,.17,.14,.14,(120,205,95))
   for i in (-1,1):
    dot(i*.13,1.63,.265,.13,.13,black);dot(i*.09,1.37,.265,.08,.14,black)
   dot(0,1.44,.266,.11,.19,black)
  elif kind=='dragon':
   c=(70,30,85);dark=(45,20,55);flap=math.sin(t*3)*.4
   for i in (-1,1):
    for z in (-.55,.55):limb(i*.42,.80,z,.28,.80,dark,s*i*(1 if z>0 else -1),(30,15,35))
    k=dict(pivot=(i*.5,1.45,0),roll=i*flap)
    b(i*1.15,1.45,0,1.30,.10,1.00,(115,45,110),**k);b(i*2.10,1.45,-.15,.65,.07,.65,(140,60,125),**k)
    b(i*1.45,1.52,.48,1.90,.10,.10,dark,**k)
   b(0,1.10,0,1.05,.75,1.70,c);b(0,1.40,1.10,.48,.48,.70,c)
   b(0,1.60,1.70,.66,.50,.65,c);b(0,1.45,2.15,.45,.25,.35,dark)
   for n in range(4):b(math.sin(t*2+n)*.07*n,1.10-n*.07,-1.10-n*.45,.48-n*.09,.40-n*.07,.50,c)
   for z in (-.5,0,.5):b(0,1.56,z,.10,.20,.20,(200,190,170))
   for i in (-1,1):
    b(i*.22,1.95,1.55,.10,.28,.12,(215,205,180));dot(i*.18,1.68,2.03,.15,.09,(255,120,235))
  else:  # животные
   col={'sheep':(235,232,220),'pig':(235,150,165),'cow':(100,70,52),'wolf':(165,165,170),
        'tamed_wolf':(175,180,190),'horse':(145,92,55)}[kind]
   leg={'horse':.75,'cow':.55,'sheep':.48,'pig':.35}.get(kind,.45)
   ln={'horse':1.15,'cow':1.10,'sheep':.90,'pig':.90}.get(kind,.85)
   wd=.46 if 'wolf' in kind else .68;hb=.45 if 'wolf' in kind else .60
   face=(205,170,145) if kind=='sheep' else col
   for i in (-1,1):
    for j in (-1,1):
     limb(i*wd*.33,leg,j*ln*.37,.17,leg,face,s*i*j,(60,45,40) if kind!='wolf' else None)
   mid=leg+hb/2-.03;b(0,mid,0,wd,hb,ln,col)
   hy=mid+(.55 if kind=='horse' else .25);hz=ln/2+.18
   if kind=='horse':b(0,mid+.33,ln/2,.26,.60,.30,col)
   b(0,hy,hz,.42,.42,.40,face)
   eye=hz+.205
   for i in (-1,1):
    dot(i*.12,hy+.08,eye,.09,.07,white);dot(i*.10,hy+.08,eye+.002,.045,.07,black)
    b(i*.16,hy+.25,hz-.05,.11,.14,.08,(235,230,210) if kind=='cow' else col)  # уши/рога
   wag=math.sin(t*6)*.25
   if kind=='pig':
    b(0,hy-.07,hz+.25,.24,.17,.10,(245,180,190))
    for i in (-1,1):b(i*.05,hy-.07,hz+.305,.04,.06,.01,(140,65,85))
    b(wag*.2,mid+.1,-ln/2-.07,.07,.07,.14,col)
   else:
    b(0,hy-.10,hz+.26,.24,.18,.16,(220,185,170) if kind=='cow' else face)
    dot(0,hy-.05,hz+.345,.10,.06,black)
   if kind=='cow':
    for i in (-1,1):b(i*(wd/2+.006),mid+.08,i*.18,.01,.28,.36,white)
    b(0,leg-.08,-.2,.30,.12,.28,(240,165,170))
   if kind=='sheep':
    b(0,hy+.20,hz-.04,.46,.16,.40,col);b(0,mid+.1,-ln/2-.06,.22,.22,.14,col)
   if 'wolf' in kind:b(wag*.3,mid+.12,-ln/2-.22,.13,.13,.45,col,pitch_a=-.35,pivot=(0,mid+.12,-ln/2))
   if kind=='tamed_wolf':b(0,hy-.19,hz-.12,.46,.09,.14,(200,40,40))
   if kind=='horse':
    b(0,mid+.55,ln/2-.19,.10,.65,.12,(55,32,20));b(wag*.2,mid-.1,-ln/2-.10,.16,.60,.16,(55,32,20))
  # Полоска здоровья
  if kind in ('dragon','enderman','creeper','golem') or m['hp']<m['max_hp']:
   top={'dragon':2.6,'enderman':2.95,'golem':2.75,'horse':2.2}.get(kind,2.15)
   p=project((m['x'],m['y']+top,m['z']))
   if p:
    sx,sy,depth=p;w=max(8,int(FOV/depth*.75));ratio=max(0,min(1,m['hp']/m['max_hp']))
    for n,(wid,col) in enumerate(((w,(45,35,35)),(int(w*ratio),(190,45,45)))):
     l=sx-w//2;out.append((depth-.001*(n+1),[(l,sy),(l+wid,sy),(l+wid,sy+4),(l,sy+4)],col))
 out.sort(key=lambda i:i[0],reverse=True)
 for _,pts,col in out:
  pygame.draw.polygon(screen,col,pts)
  pygame.draw.polygon(screen,(25,25,25),pts,1)


'''
text=open(game,encoding='utf-8-sig').read()
a=text.index('def draw_mobs(');b=text.index('def draw_weather():')
result=text[:a]+NEW+text[b:]
compile(result,game,'exec')
shutil.copyfile(game,game+'.backup')
open(game,'w',encoding='utf8').write(result)
print('Готово! Теперь запустите игру.')
