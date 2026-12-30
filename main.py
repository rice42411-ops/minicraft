"""MiniCraft 3D — Ultimate
Python 3 + pygame. Mobile-friendly controls; desktop keyboard/mouse also supported.
Run: python minicraft_3d_full_update.py
"""
import pygame, math, random, json, os, copy
from collections import deque

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
INFO = pygame.display.Info()
W, H = max(800, INFO.current_w), max(480, INFO.current_h)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
pygame.display.set_caption('MiniCraft 3D — Ultimate')
clock = pygame.time.Clock()

# ----- Startup splash screen -----
def show_splash():
    """Показывает splash.png перед главным меню."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "splash.png")
    try:
        image = pygame.image.load(path).convert()
        image = pygame.transform.smoothscale(image, (W, H))
    except (pygame.error, OSError) as exc:
        print("Заставка не загружена:", exc)
        return

    started = pygame.time.get_ticks()
    while pygame.time.get_ticks() - started < 4000:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise SystemExit
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN,
                              pygame.FINGERDOWN):
                return
        screen.blit(image, (0, 0))
        pygame.display.flip()
        clock.tick(30)


FONT = pygame.font.Font(None, max(20, int(min(W,H)*.027)))
SMALL = pygame.font.Font(None, max(16, int(min(W,H)*.021)))

# ----- Blocks and items -----
COLORS = {
 'grass':(77,166,66),'dirt':(125,80,48),'stone':(125,132,140),'wood':(112,75,43),
 'planks':(178,133,76),'leaves':(42,126,55),'sand':(225,207,139),'water':(42,111,210),
 'coal':(42,43,47),'iron':(190,150,120),'gold':(235,190,45),'diamond':(45,225,220),
 'glass':(145,215,235),'brick':(165,76,59),'snow':(235,245,255),'cactus':(50,145,70),
 'farmland':(115,77,45),'wheat':(220,185,55),'torch':(255,185,65),'chest':(145,90,40),
 'coral':(235,105,145),'ice':(155,220,245),'obsidian':(48,32,75),'portal':(145,60,220),'emerald':(45,205,105),'bread':(205,165,85)
}
PASSABLE={'water','portal','wheat','torch'}
ITEMS=['dirt','stone','wood','coal','iron','gold','diamond','planks','sticks','glass','brick','sword','pickaxe','axe','shovel','armor','shield','door','portal','meat','snow','cactus','chest','wheat','seeds','fish','torch','obsidian','emerald','bread','sand']
NAMES={'dirt':'Земля','stone':'Камень','wood':'Дерево','coal':'Уголь','iron':'Железо','gold':'Золото','diamond':'Алмаз','planks':'Доски','sticks':'Палки','glass':'Стекло','brick':'Кирпич','sword':'Меч','pickaxe':'Кирка','axe':'Топор','shovel':'Лопата','armor':'Броня','shield':'Щит','door':'Дверь','portal':'Портал','meat':'Мясо','snow':'Снег','cactus':'Кактус','chest':'Сундук','wheat':'Пшеница','seeds':'Семена','fish':'Рыба','torch':'Факел','obsidian':'Обсидиан','emerald':'Изумруд','bread':'Хлеб','sand':'Песок'}
RECIPES={
 'planks':('wood',1,4),'sticks':('planks',2,4),'glass':('sand',2,1),'brick':('stone',2,2),
 'sword':('iron',2,1),'pickaxe':('iron',3,1),'axe':('iron',3,1),'shovel':('iron',1,1),
 'armor':('iron',5,1),'shield':('wood',3,1),'door':('planks',2,1),'chest':('planks',8,1),
 'torch':('coal',1,4),'portal':('diamond',3,1),'obsidian':('stone',5,1)
}
inv={i:0 for i in ITEMS}; inv.update(wood=5, dirt=20, stone=12, sword=1, seeds=4, emerald=0, bread=0)
selected='dirt'; page=0
HOTBAR=[i for i in ITEMS if i in COLORS]
PAGES=(len(HOTBAR)+7)//8

# ----- World generation -----
random.seed(12)
world={}
def terrain(x,z):
    h=4+int(1.7*math.sin(x*.16)+1.5*math.cos(z*.18)+math.sin((x+z)*.11))
    if x>68: biome='desert'; h=max(2,h-1)
    elif z>70: biome='snow'
    elif x<28 and z>28: biome='jungle'
    elif x<18 and z<18: biome='ocean'
    else: biome='plains'
    return max(2,h),biome
for x in range(96):
 for z in range(96):
    h,b=terrain(x,z)
    for y in range(h): world[x,y,z]=('sand' if b=='desert' else 'snow' if b=='snow' else 'grass') if y==h-1 else ('stone' if y<2 else 'dirt')
    if b=='ocean' and h<5:
        for y in range(h,h+3): world[x,y,z]='water'
# ore deposits
for _ in range(420):
 x,z=random.randrange(3,93),random.randrange(3,93); y=random.randrange(1,3)
 if world.get((x,y,z))=='stone': world[x,y,z]=random.choices(['coal','iron','gold','diamond'],[48,30,16,6])[0]
# trees and jungle growth
for _ in range(145):
 x,z=random.randrange(3,92),random.randrange(3,92); h,b=terrain(x,z); ground=world.get((x,h-1,z))
 if ground!='grass': continue
 trunk=random.randint(3,5 if b=='jungle' else 4)
 for y in range(h,h+trunk): world[x,y,z]='wood'
 for dx in range(-2,3):
  for dz in range(-2,3):
   for dy in range(-1,2):
    if abs(dx)+abs(dz)+abs(dy)<5: world.setdefault((x+dx,h+trunk-1+dy,z+dz),'leaves')
# coral patches
for _ in range(70):
 x,z=random.randrange(2,22),random.randrange(2,22); h,b=terrain(x,z)
 if world.get((x,h,z))=='water': world[x,h-1,z]='coral'

def top_y(x,z):
 for y in range(31,-1,-1):
  if (x,y,z) in world and world[x,y,z] not in PASSABLE:return y
 return -1

# ----- Player, progression and save -----
px,pz=8.0,8.0; py=top_y(8,8)+2.6; yaw=0.; pitch=0.; vy=0.
health=100.; hunger=100.; xp=0; level=1; day=0.; weather='clear'; weather_timer=0.
portal_dimension='overworld'; chest_storage={}; achievements=set(); fish_cooldown=0
creative_mode=False; graphics_quality='high'; show_minimap=True
SAVE='minicraft_full_save.json'; last_save=0; message='Добро пожаловать в MiniCraft 3D!'; message_until=6000

def notify(s):
 global message,message_until
 message=s; message_until=pygame.time.get_ticks()+2600

def add_xp(n):
 global xp,level
 xp+=n
 while xp>=level*20:
  xp-=level*20; level+=1; notify(f'Новый уровень: {level}!')

def save_game():
 try:
  data={'world':[[x,y,z,b] for (x,y,z),b in world.items()],'inv':inv,'player':[px,py,pz,yaw,pitch],
        'health':health,'hunger':hunger,'xp':xp,'level':level,'day':day,'weather':weather,
        'mobs':mobs,'dimension':portal_dimension,'chest':chest_storage,'achievements':list(achievements),'creative_mode':creative_mode,'graphics_quality':graphics_quality,'show_minimap':show_minimap}
  tmp=SAVE+'.tmp'
  with open(tmp,'w',encoding='utf8') as f: json.dump(data,f,ensure_ascii=False,separators=(',',':'))
  os.replace(tmp,SAVE)
 except Exception as e: print('Save error:',e)

def load_game():
 global world,px,py,pz,yaw,pitch,health,hunger,xp,level,day,weather,mobs,portal_dimension,chest_storage,achievements,creative_mode,graphics_quality,show_minimap
 if not os.path.exists(SAVE):return
 try:
  with open(SAVE,encoding='utf8') as f:d=json.load(f)
  w={}
  for row in d.get('world',[]):
   if len(row)==4:
    x,y,z,b=row
    if b in COLORS and all(isinstance(v,int) for v in (x,y,z)) and 0<=x<96 and 0<=z<96 and 0<=y<32:w[x,y,z]=b
  if w:world=w
  for k,v in d.get('inv',{}).items():
   if k in inv:inv[k]=max(0,min(9999,int(v)))
  p=d.get('player',[])
  if len(p)==5 and all(math.isfinite(float(v)) for v in p):px,py,pz,yaw,pitch=map(float,p)
  health=max(1,min(100,float(d.get('health',100)))); hunger=max(0,min(100,float(d.get('hunger',100))))
  xp=max(0,int(d.get('xp',0))); level=max(1,int(d.get('level',1))); day=max(0,float(d.get('day',0)))
  weather=d.get('weather','clear') if d.get('weather') in ('clear','rain','snow','storm') else 'clear'
  known={'zombie','skeleton','sheep','pig','cow','wolf','tamed_wolf','creeper','enderman','horse','dragon','golem','villager'}
  mobs=[m for m in d.get('mobs',[]) if isinstance(m,dict) and m.get('type') in known and all(k in m for k in ('x','z','hp'))]
  portal_dimension=d.get('dimension','overworld'); chest_storage=d.get('chest',{}) if isinstance(d.get('chest',{}),dict) else {}
  achievements=set(d.get('achievements',[])); creative_mode=bool(d.get('creative_mode',False)); graphics_quality=d.get('graphics_quality','high') if d.get('graphics_quality') in ('low','medium','high') else 'high'; show_minimap=bool(d.get('show_minimap',True)); notify('Сохранение загружено')
 except Exception as e: print('Load error:',e); notify('Сохранение повреждено — создан новый мир')

# ----- Mobs -----
mobs=[]
def spawn(kind,x=None,z=None):
 x=float(x if x is not None else random.randint(5,90)); z=float(z if z is not None else random.randint(5,90))
 hp={'zombie':4,'skeleton':3,'sheep':3,'pig':3,'cow':5,'wolf':4,'tamed_wolf':5,'creeper':4,'enderman':12,'horse':8,'dragon':55,'golem':90,'villager':12}.get(kind,3)
 mobs.append({'type':kind,'x':x,'z':z,'y':max(0,top_y(int(x),int(z))+1),'hp':hp,'max_hp':hp,'cool':0.,'phase':random.random()*math.tau})
for kind,count in [('zombie',8),('skeleton',4),('sheep',7),('pig',5),('cow',4),('wolf',3),('creeper',3),('enderman',2),('horse',2),('villager',5),('golem',1)]:
 for _ in range(count):spawn(kind)
spawn('dragon',48,48)
initial=(copy.deepcopy(world),copy.deepcopy(inv),copy.deepcopy(mobs))
load_game()

# ----- Collision and actions -----
def solid(x,y,z):return world.get((x,y,z)) is not None and world[(x,y,z)] not in PASSABLE
def free(x,feet,z):
 for bx in range(math.floor(x-.24),math.floor(x+.25)+1):
  for by in range(math.floor(feet+.02),math.floor(feet+1.75)+1):
   for bz in range(math.floor(z-.24),math.floor(z+.25)+1):
    if solid(bx,by,bz):return False
 return True
def ground(x,z):return top_y(math.floor(x),math.floor(z))+1

def ray_target(maxdist=7):
 dx,dy,dz=math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)
 prev=None
 for i in range(1,int(maxdist*10)):
  p=(math.floor(px+dx*i*.1),math.floor(py+dy*i*.1),math.floor(pz+dz*i*.1))
  if p in world:return p,prev
  prev=p
 return None,prev

def mine():
 global chest_storage
 p,_=ray_target()
 if not p:return
 b=world[p]
 if p[1]<=0:notify('Нижний слой неразрушим');return
 drop='seeds' if b=='wheat' else 'dirt' if b=='grass' else b
 if drop in inv:inv[drop]+=1
 del world[p]; add_xp(1)
 if b=='chest':
  for k,v in chest_storage.items():inv[k]=inv.get(k,0)+v
  chest_storage={}

def place():
 p,prev=ray_target()
 if p is None and prev and selected in COLORS:p=None
 if prev and selected in COLORS and (creative_mode or inv.get(selected,0)>0):
  x,y,z=prev
  if 0<=x<96 and 0<=z<96 and 0<=y<32 and (x,y,z) not in world:
   if (x,y,z) not in player_cells():
    world[x,y,z]=selected
    if not creative_mode: inv[selected]-=1

def player_cells():
 for x in range(math.floor(px-.25),math.floor(px+.26)):
  for y in range(math.floor(py-1.58),math.floor(py+.2)):
   for z in range(math.floor(pz-.25),math.floor(pz+.26)):yield x,y,z

def attack():
 candidates=[(math.hypot(m['x']-px,m['z']-pz),m) for m in mobs if math.hypot(m['x']-px,m['z']-pz)<3]
 if not candidates: return
 _,m=min(candidates,key=lambda q:q[0]); dmg=7 if inv['sword'] else 2
 if inv['pickaxe'] and m['type'] in ('enderman','dragon'):dmg+=1
 m['hp']-=dmg
 if m['hp']<=0:
  kind=m['type'];mobs.remove(m);add_xp(8 if kind=='dragon' else 3)
  if kind in ('pig','cow','sheep'):inv['meat']+=2
  elif kind in ('zombie','skeleton','creeper','enderman'):inv['coal']+=2
  elif kind in ('dragon','golem'):
   inv['diamond']+=8 if kind=='dragon' else 4;achievements.add('boss');notify('Босс повержен! Награда получена')

def craft(item):
 if item not in RECIPES:notify('Нет рецепта');return
 src,need,out=RECIPES[item]
 if not creative_mode and inv[src]<need:notify(f'Нужно {NAMES[src]} x{need}');return
 if not creative_mode: inv[src]-=need
 inv[item]+=out;add_xp(2);notify('Создано: '+NAMES[item])

def eat():
 global hunger
 if inv['meat']>0 and hunger<96:inv['meat']-=1;hunger=min(100,hunger+32)
 elif inv['fish']>0 and hunger<96:inv['fish']-=1;hunger=min(100,hunger+24)
 elif inv['bread']>0 and hunger<96:inv['bread']-=1;hunger=min(100,hunger+20)
 else:notify('Нужна еда или ты уже сыт')

def fish():
 global fish_cooldown
 if fish_cooldown>0:notify('Подожди немного');return
 target,_=ray_target(9)
 if target and world.get(target)=='water':
  fish_cooldown=2.5
  if random.random()<.72:inv['fish']+=1;add_xp(2);notify('Поймана рыба!')
  else:notify('Рыба сорвалась')
 else:notify('Смотри на воду и нажми РЫБАЛКА')

def interact():
 global px,py,pz,portal_dimension,world
 villager=next((m for m in mobs if m['type']=='villager' and math.hypot(m['x']-px,m['z']-pz)<3.2),None)
 if villager:
  if inv['coal']>=3:
   inv['coal']-=3;inv['emerald']+=1;notify('Торговля: 3 угля → 1 изумруд')
  elif inv['emerald']>=1:
   inv['emerald']-=1;inv['bread']+=2;notify('Торговля: 1 изумруд → 2 хлеба')
  else: notify('Житель: 3 угля = 1 изумруд; 1 изумруд = 2 хлеба')
  return
 target,_=ray_target(5)
 if target and world.get(target)=='portal':
  portal_dimension='ether' if portal_dimension=='overworld' else 'overworld'
  if portal_dimension=='ether':
   px,pz=48.0,48.0
   for x in range(40,57):
    for z in range(40,57):
     for y in range(0,5):
      world.setdefault((x,y,z),'obsidian' if y==0 else 'stone')
   notify('Ты вошёл в Измерение Эфира!')
  else:px,pz=8.0,8.0;notify('Возвращение в обычный мир')
  py=ground(px,pz)+1.6
 elif target and world.get(target)=='chest':
  chest_storage['coal']=chest_storage.get('coal',0)+min(1,inv['coal']);inv['coal']=max(0,inv['coal']-1);notify('Сундук: положен 1 уголь')
 elif target and world.get(target)=='wheat':inv['wheat']+=1;world[target]='farmland';inv['seeds']+=1
 elif target and world.get(target)=='farmland' and inv['seeds']>0:inv['seeds']-=1;world[target]='wheat'
 elif target and world.get(target) in ('dirt','grass') and inv['seeds']>0:world[target]='farmland';notify('Грядка готова')
 else:notify('Нечего использовать')

# ----- 3D projection and rendering -----
FOV=510
FACES=[((0,0,-1),[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]),((0,0,1),[(0,0,1),(0,1,1),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,1,0),(0,1,1),(0,0,1)]),((1,0,0),[(1,0,0),(1,0,1),(1,1,1),(1,1,0)]),((0,1,0),[(0,1,0),(1,1,0),(1,1,1),(0,1,1)]),((0,-1,0),[(0,0,0),(0,0,1),(1,0,1),(1,0,0)])]
cam=(px,py,pz)
def project(point):
 dx,dy,dz=point[0]-cam[0],point[1]-cam[1],point[2]-cam[2]
 sy,cy=math.sin(yaw),math.cos(yaw);sp,cp=math.sin(pitch),math.cos(pitch)
 h=dx*sy+dz*cy;depth=h*cp+dy*sp
 if depth<=.15:return None
 side=dx*cy-dz*sy;vertical=dy*cp-h*sp
 return (int(W/2+side*FOV/depth),int(H/2-vertical*FOV/depth),depth)

def sky():
 phase=(day%150)/150; light=max(.10,(math.sin(phase*math.tau-math.pi/2)+1)/2)
 screen.fill((int(13+105*light),int(20+165*light),int(45+200*light)))
 # sun/moon and stars
 if light<.45:
  rng=random.Random(7)
  for _ in range(65):pygame.draw.circle(screen,(220,225,245),(rng.randrange(W),rng.randrange(int(H*.55))),1)
 else:pygame.draw.circle(screen,(255,235,150),(int(W*.78),int(H*.17)),max(12,int(min(W,H)*.025)))
 return light

def draw_world():
 faces=[];cx,cz=math.floor(cam[0]),math.floor(cam[2]);r={'low':7,'medium':9,'high':11}[graphics_quality]
 for x in range(max(0,cx-r),min(96,cx+r+1)):
  for z in range(max(0,cz-r),min(96,cz+r+1)):
   for y in range(max(0,math.floor(cam[1])-10),min(32,math.floor(cam[1])+11)):
    b=world.get((x,y,z))
    if not b:continue
    for (nx,ny,nz),verts in FACES:
     nb=world.get((x+nx,y+ny,z+nz))
     if nb and (nb not in PASSABLE or b in PASSABLE):continue
     if nx*(cam[0]-x-.5-nx*.5)+ny*(cam[1]-y-.5-ny*.5)+nz*(cam[2]-z-.5-nz*.5)<=0:continue
     pts=[project((x+a,y+c,z+d)) for a,c,d in verts]
     if any(q is None for q in pts):continue
     shade=.66+ny*.23
     if nx:shade*=.82
     col=tuple(max(0,min(255,int(v*shade))) for v in COLORS[b])
     faces.append((sum(q[2] for q in pts)/4,[q[:2] for q in pts],col))
 faces.sort(key=lambda f:f[0],reverse=True)
 for _,pts,col in faces:pygame.draw.polygon(screen,col,pts);pygame.draw.polygon(screen,(30,35,35),pts,1)

def draw_mobs():
 palette={'zombie':(55,145,65),'skeleton':(220,220,205),'sheep':(235,235,225),'pig':(235,135,155),'cow':(105,75,55),'wolf':(145,145,155),'tamed_wolf':(90,170,235),'creeper':(40,165,65),'enderman':(35,25,55),'horse':(145,95,65),'dragon':(110,25,40),'golem':(155,165,170),'villager':(185,135,95)}
 for m in sorted(mobs,key=lambda a:-math.hypot(a['x']-cam[0],a['z']-cam[2])):
  if math.hypot(m['x']-cam[0],m['z']-cam[2])>12:continue
  scale=1.8 if m['type']=='dragon' else 1.0
  p=project((m['x'],m['y']+.8*scale,m['z']))
  if not p:continue
  sx,sy,d=p;u=max(2,int(FOV/d*.55*scale));c=palette[m['type']]
  pygame.draw.rect(screen,c,(sx-u//2,sy-u,u, int(u*1.4)))
  pygame.draw.rect(screen,(25,25,25),(sx-u//2,sy-u,u,int(u*1.4)),1)
  if m['type'] in ('creeper','dragon','enderman'):
   pygame.draw.rect(screen,(20,20,20),(sx-u//4,sy-u//2,max(2,u//7),max(2,u//7)))
  if m['type'] in ('dragon','enderman','creeper'):
   pygame.draw.rect(screen,(180,35,35),(sx-u//2,sy-u-8,int(u*max(0,m['hp']/m['max_hp'])),4))

def draw_weather():
 if weather=='clear':return
 rng=random.Random(int(pygame.time.get_ticks()/80))
 for _ in range((35 if graphics_quality=='low' else 75) if weather=='storm' else (18 if graphics_quality=='low' else 42)):
  x,y=rng.randrange(W),rng.randrange(H)
  if weather=='snow':pygame.draw.circle(screen,(245,250,255),(x,y),2)
  else:pygame.draw.line(screen,(130,180,235),(x,y),(x-4,y+14),2)

def label(s,pos,color=(255,255,255),center=False):
 surf=SMALL.render(str(s),True,color);screen.blit(surf,surf.get_rect(center=pos) if center else pos)

# ----- Gameplay updates -----
def move_player(f):
 global px,py,pz,vy
 keys=pygame.key.get_pressed();mx=my=0.
 if keys[pygame.K_w] or keys[pygame.K_UP]:my+=1
 if keys[pygame.K_s] or keys[pygame.K_DOWN]:my-=1
 if keys[pygame.K_a]:mx-=1
 if keys[pygame.K_d]:mx+=1
 mx+=joy[0];my+=joy[1]
 length=max(1,math.hypot(mx,my));mx/=length;my/=length
 speed=.12*f*(1.65 if keys[pygame.K_LSHIFT] or 'sprint' in held else 1)
 dx=(math.sin(yaw)*my+math.cos(yaw)*mx)*speed;dz=(math.cos(yaw)*my-math.sin(yaw)*mx)*speed
 feet=py-1.6
 # если персонаж застрял в блоке, поднять его наверх
 while feet<32 and not free(px,feet,pz):feet=math.floor(feet)+1
 for ax,az in ((dx,0),(0,dz)):
  nx=max(1,min(94,px+ax));nz=max(1,min(94,pz+az))
  if free(nx,feet,nz):px,pz=nx,nz
  elif not free(px,feet-.06,pz):
   # авто-шаг на ступеньку в один блок
   step=math.floor(feet+.02)+1
   if free(px,step,pz) and free(nx,step,nz):px,pz,feet=nx,nz,step
 grounded=not free(px,feet-.06,pz)
 if creative_mode:
  if keys[pygame.K_SPACE] or 'jump' in held: feet += .16*f
  if keys[pygame.K_LCTRL] or 'down' in held: feet -= .16*f
  vy=0
 else:
  if grounded and (keys[pygame.K_SPACE] or 'jump' in held):vy=.22
  vy=max(-.42,vy-.013*f);nf=feet+vy*f
  if free(px,nf,pz):feet=nf
  else:
   if vy<0:feet=math.floor(feet+.01)
   vy=0
 py=feet+1.6
 if feet<-8:respawn()

def respawn():
 global px,py,pz,health,hunger,vy
 px,pz=8.,8.;py=ground(px,pz)+1.6;health=100;hunger=80;vy=0;notify('Ты возродился')

def update_mobs(dt):
 global health
 for m in mobs[:]:
  m['cool']=max(0,m['cool']-dt);dx,dz=px-m['x'],pz-m['z'];dist=math.hypot(dx,dz);kind=m['type']
  hostile=kind in ('zombie','skeleton','creeper','enderman','dragon','golem')
  if hostile and dist< (20 if kind=='dragon' else 11) and dist>.3:
   sp={'dragon':.035,'golem':.022,'enderman':.06,'creeper':.055,'zombie':.035,'skeleton':.025}[kind]
   nx=m['x']+dx/dist*sp*dt*40;nz=m['z']+dz/dist*sp*dt*40
   if 1<nx<94 and 1<nz<94:m['x'],m['z']=nx,nz;m['y']=ground(nx,nz)
  elif kind=='tamed_wolf' and dist>2 and dist>0:
   m['x']+=dx/dist*.06*dt*40;m['z']+=dz/dist*.06*dt*40
  else:
   m['phase']+=dt*.7;m['x']+=math.cos(m['phase'])*.006*dt*40;m['z']+=math.sin(m['phase'])*.006*dt*40
  if hostile and dist<1.5 and m['cool']<=0 and not creative_mode:
   if kind=='creeper' and dist<2.3:m['hp']=0;health=max(0,health-24)
   else:health=max(0,health-({'dragon':20,'golem':16,'enderman':12,'zombie':8,'skeleton':6,'creeper':10}[kind]))
   m['cool']=1.4
   if not creative_mode and health<=0:respawn()
  if m['hp']<=0 and m in mobs:mobs.remove(m)

def update_world(dt):
 global day,weather,weather_timer,hunger,health,fish_cooldown
 day+=dt;weather_timer+=dt;fish_cooldown=max(0,fish_cooldown-dt)
 if weather_timer>45:weather_timer=0;weather=random.choice(['clear','clear','rain','snow','storm'])
 if not creative_mode: hunger=max(0,hunger-dt*.22)
 if not creative_mode and hunger<=0:health=max(0,health-dt*2)
 elif not creative_mode and hunger>75:health=min(100,health+dt*.7)
 if not creative_mode and health<=0:respawn()
 if int(day)%150==0 and random.random()<.002 and len([m for m in mobs if m['type'] in ('zombie','skeleton')])<12:
  a=random.random()*math.tau;spawn(random.choice(['zombie','skeleton','creeper']),px+math.cos(a)*10,pz+math.sin(a)*10)


def draw_minimap():
 if not show_minimap: return
 size_map=150 if graphics_quality!='low' else 105
 x0=W-size_map-18; y0=H-size_map-95
 panel=pygame.Surface((size_map,size_map),pygame.SRCALPHA);panel.fill((10,18,24,190))
 scale=size_map/24
 for dx in range(-12,12):
  for dz in range(-12,12):
   wx,wz=int(px)+dx,int(pz)+dz
   if 0<=wx<96 and 0<=wz<96:
    b=world.get((wx,top_y(wx,wz),wz),'grass')
    c=COLORS.get(b,(70,120,70))
    pygame.draw.rect(panel,c,(int((dx+12)*scale),int((dz+12)*scale),max(2,int(scale)+1),max(2,int(scale)+1)))
 for m in mobs:
  if abs(m['x']-px)<12 and abs(m['z']-pz)<12:
   col=(255,70,65) if m['type'] not in ('villager','sheep','pig','cow','horse') else (245,220,100)
   pygame.draw.circle(panel,col,(int((m['x']-px+12)*scale),int((m['z']-pz+12)*scale)),3)
 pygame.draw.circle(panel,(255,255,255),(size_map//2,size_map//2),4)
 screen.blit(panel,(x0,y0));pygame.draw.rect(screen,(220,230,235),(x0,y0,size_map,size_map),2)

def cycle_graphics():
 global graphics_quality
 graphics_quality={'low':'medium','medium':'high','high':'low'}[graphics_quality]
 notify('Графика: '+graphics_quality.upper())

# ----- Touch UI -----
size=max(48,int(min(W,H)*.075));bw=int(size*1.45);bh=int(size*.82);gap=7
def rect_at(col,row):return pygame.Rect(W-12-(3-col)*(bw+gap),H-12-(row+1)*(bh+gap),bw,bh)
buttons={'attack':rect_at(0,0),'jump':rect_at(1,0),'sprint':rect_at(2,0),'mine':rect_at(0,1),'place':rect_at(1,1),'use':rect_at(2,1),'eat':rect_at(0,2),'fish':rect_at(1,2),'craft':rect_at(2,2),'view':rect_at(0,3),'map':pygame.Rect(W-120, H//2-24, 108, 42),'mode':pygame.Rect(W-120, H//2+24, 108, 42),'gfx':pygame.Rect(W-120, H//2+72, 108, 42)}
BUTTON_LABEL={'attack':'УДАР','jump':'ПРЫЖОК','sprint':'БЕГ','mine':'КОПАТЬ','place':'СТАВИТЬ','use':'ИСПОЛЬЗ.','eat':'ЕСТЬ','fish':'РЫБАЛКА','craft':'КРАФТ','view':'ВИД','map':'КАРТА','mode':'РЕЖИМ','gfx':'ГРАФИКА'}
joy_center=(int(W*.12),int(H*.78));joy_radius=max(45,int(min(W,H)*.08));joy=[0.,0.];held=set();finger_map={};mouse_kind=None;last_mouse=None
menu_rect=pygame.Rect(W//2-55,8,110,38)

def set_joy(pos):
 dx=(pos[0]-joy_center[0])/joy_radius;dy=(joy_center[1]-pos[1])/joy_radius;ln=max(1,math.hypot(dx,dy));joy[:]=[dx/ln,dy/ln]
def look(a,b):
 global yaw,pitch
 yaw+=(b[0]-a[0])*.004;pitch=max(-1.05,min(1.05,pitch-(b[1]-a[1])*.004))

def camera():
 global cam
 if third_person:
  dx=-math.sin(yaw)*4;dz=-math.cos(yaw)*4;dy=1.2
  best=(px,py,pz)
  for i in range(1,25):
   q=(px+dx*i/24,py+dy*i/24,pz+dz*i/24)
   if solid(math.floor(q[0]),math.floor(q[1]),math.floor(q[2])):break
   best=q
  cam=best
 else:cam=(px,py,pz)

def do_button(name):
 global screen_mode
 if name=='mine':mine()
 elif name=='place':place()
 elif name=='attack':attack()
 elif name=='eat':eat()
 elif name=='fish':fish()
 elif name=='use':interact()
 elif name=='craft':screen_mode='craft'
 elif name=='view':
  global third_person
  third_person=not third_person
 elif name=='map':
  global show_minimap
  show_minimap=not show_minimap
 elif name=='mode':
  global creative_mode
  creative_mode=not creative_mode
  notify('Творческий режим' if creative_mode else 'Режим выживания')
 elif name=='gfx': cycle_graphics()

def event_press(pos):
 global screen_mode,selected,page
 if screen_mode!='game':
  if screen_mode=='menu':
   if menu_items[0].collidepoint(pos):screen_mode='game'
   elif menu_items[1].collidepoint(pos):reset_world();screen_mode='game'
   elif menu_items[2].collidepoint(pos):return 'quit'
  elif screen_mode=='craft':
   for item,r in craft_rects:
    if r.collidepoint(pos):craft(item);return 'ui'
   if close_rect.collidepoint(pos):screen_mode='game'
  return 'ui'
 if menu_rect.collidepoint(pos):screen_mode='menu';save_game();return 'ui'
 if pygame.Rect(W//2-5*43,H-57,39,42).collidepoint(pos):
  page=(page+1)%PAGES;return 'ui'
 for i,item in enumerate(HOTBAR[page*8:page*8+8]):
  hot=pygame.Rect(W//2-4*43+i*43,H-57,39,42)
  if hot.collidepoint(pos):
   selected=item;notify('Выбрано: '+NAMES[item]);return 'ui'
 for name,r in buttons.items():
  if r.collidepoint(pos):
   if name in ('jump','sprint'):held.add(name);return name
   do_button(name);return 'ui'
 if math.dist(pos,joy_center)<joy_radius*1.6:set_joy(pos);return 'joy'
 return 'look'

# ----- Menus, crafting and reset -----
menu_items=[pygame.Rect(W//2-145,H//2-85,290,55),pygame.Rect(W//2-145,H//2-15,290,55),pygame.Rect(W//2-145,H//2+55,290,55)]
craft_rects=[];close_rect=pygame.Rect(W//2-85,H-75,170,48);screen_mode='menu';third_person=True
def reset_world():
 global world,inv,mobs,px,py,pz,health,hunger,day,xp,level,weather,portal_dimension,chest_storage,achievements,creative_mode,graphics_quality,show_minimap
 world,inv,mobs=copy.deepcopy(initial);px,pz=8.,8.;py=ground(px,pz)+1.6;health=hunger=100.;day=xp=0.;level=1;weather='clear';portal_dimension='overworld';chest_storage={};achievements=set();creative_mode=False;graphics_quality='high';show_minimap=True
 if os.path.exists(SAVE):
  try:os.replace(SAVE,SAVE+'.old')
  except OSError:pass
 notify('Создан новый мир')

def draw_ui():
 # compact HUD
 pygame.draw.rect(screen,(20,25,30),(12,12,250,62),border_radius=9)
 label(f'HP {int(health)}   ЕДА {int(hunger)}',(22,18),(255,255,255))
 label(('ТВОРЧЕСТВО' if creative_mode else 'ВЫЖИВАНИЕ')+' | ГРАФИКА '+graphics_quality.upper(),(22,62),(180,225,255))
 label(f'УРОВЕНЬ {level}   XP {xp}/{level*20}',(22,44),(245,220,120))
 for name,r in buttons.items():
  pygame.draw.rect(screen,(65,100,125) if name not in held else (110,160,180),r,border_radius=10)
  label(BUTTON_LABEL[name],r.center,center=True)
 pygame.draw.circle(screen,(210,220,230),joy_center,joy_radius,3)
 pygame.draw.circle(screen,(105,140,165),(int(joy_center[0]+joy[0]*joy_radius),int(joy_center[1]-joy[1]*joy_radius)),int(joy_radius*.4))
 pygame.draw.rect(screen,(35,50,65),menu_rect,border_radius=7);label('МЕНЮ',menu_rect.center,center=True)
 phase=(day%150)/150;label('НОЧЬ' if math.sin(phase*math.tau-math.pi/2)<-.15 else 'ДЕНЬ',(W-90,14),(255,240,170),True)
 label('ПОГОДА: '+weather.upper(),(W-170,40))
 biome='ОКЕАН' if px<22 and pz<22 else 'ПУСТЫНЯ' if px>68 else 'СНЕГ' if pz>70 else 'ДЖУНГЛИ' if px<28 and pz>28 else 'РАВНИНЫ'
 label('БИОМ: '+biome,(W-170,64))
 # hotbar
 more=pygame.Rect(W//2-5*43,H-57,39,42);pygame.draw.rect(screen,(65,100,125),more,border_radius=5);label(f'{page+1}/{PAGES}',more.center,center=True)
 for i,item in enumerate(HOTBAR[page*8:page*8+8]):
  r=pygame.Rect(W//2-4*43+i*43,H-57,39,42);pygame.draw.rect(screen,(45,55,65),r,border_radius=5)
  pygame.draw.rect(screen,COLORS.get(item,(180,180,180)),r.inflate(-13,-13))
  if item==selected:pygame.draw.rect(screen,(255,220,70),r,3,border_radius=5)
  label(str(inv[item]),(r.x+3,r.y+2))
 draw_minimap()
 if pygame.time.get_ticks()<message_until:label(message,(W//2,H//2+90),(255,255,180),True)

def draw_menu():
 shade=pygame.Surface((W,H),pygame.SRCALPHA);shade.fill((0,0,0,185));screen.blit(shade,(0,0))
 title=FONT.render('MINICRAFT 3D — ULTIMATE',True,(255,255,255));screen.blit(title,title.get_rect(center=(W//2,H//2-145)))
 for r,s in zip(menu_items,['ПРОДОЛЖИТЬ','НОВЫЙ МИР','ВЫХОД']):pygame.draw.rect(screen,(55,110,85),r,border_radius=10);label(s,r.center,center=True)

def draw_craft():
 shade=pygame.Surface((W,H),pygame.SRCALPHA);shade.fill((0,0,0,190));screen.blit(shade,(0,0));label('МАСТЕРСКАЯ — НАЖМИ НА РЕЦЕПТ',(W//2,24),center=True)
 craft_rects.clear();width=min(330,W//2-20);height=44
 for i,(item,(src,need,out)) in enumerate(RECIPES.items()):
  col=i%2;row=i//2;r=pygame.Rect(W//2-width-5+col*(width+10),58+row*51,width,height)
  craft_rects.append((item,r));ready=inv[src]>=need
  pygame.draw.rect(screen,(50,115,75) if ready else (80,55,55),r,border_radius=7)
  label(f'{NAMES[item]} x{out}  |  {NAMES[src]} {inv[src]}/{need}',r.center,center=True)
 pygame.draw.rect(screen,(60,85,105),close_rect,border_radius=8);label('ЗАКРЫТЬ',close_rect.center,center=True)

# ----- Main loop -----
show_splash()
running=True
while running:
 dt=min(clock.tick({'low':30,'medium':40,'high':50}[graphics_quality])/1000,.05);f=dt*40
 for e in pygame.event.get():
  if e.type==pygame.QUIT:running=False
  elif e.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP,pygame.MOUSEMOTION) and getattr(e,'touch',False):continue
  elif e.type==pygame.KEYDOWN:
   if e.key==pygame.K_ESCAPE:screen_mode='menu' if screen_mode=='game' else 'game'
   elif e.key==pygame.K_SPACE:held.add('jump')
   elif e.key==pygame.K_e:interact()
   elif e.key==pygame.K_f:fish()
   elif e.key==pygame.K_v:third_person=not third_person
   elif e.key==pygame.K_c:creative_mode=not creative_mode;notify('Творческий режим' if creative_mode else 'Выживание')
   elif e.key==pygame.K_m:show_minimap=not show_minimap
   elif e.key==pygame.K_g:cycle_graphics()
   elif e.key==pygame.K_1:selected='dirt'
   elif e.key==pygame.K_2:selected='stone'
   elif e.key==pygame.K_3:selected='wood'
  elif e.type==pygame.KEYUP:
   if e.key==pygame.K_SPACE:held.discard('jump')
  elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
   pos=e.pos;mouse_kind=event_press(pos);last_mouse=pos
   if mouse_kind=='quit':running=False
  elif e.type==pygame.MOUSEBUTTONUP and e.button==1:
   if mouse_kind=='joy':joy[:]=[0.,0.]
   if mouse_kind in ('jump','sprint'):held.discard(mouse_kind)
   mouse_kind=None
  elif e.type==pygame.MOUSEMOTION:
   if mouse_kind=='joy':set_joy(e.pos)
   elif mouse_kind=='look' and last_mouse:look(last_mouse,e.pos)
   last_mouse=e.pos
  elif e.type==pygame.FINGERDOWN:
   pos=(int(e.x*W),int(e.y*H));kind=event_press(pos);finger_map[e.finger_id]=[kind,pos]
   if kind=='quit':running=False
  elif e.type==pygame.FINGERMOTION and e.finger_id in finger_map:
   pos=(int(e.x*W),int(e.y*H));kind,old=finger_map[e.finger_id]
   if kind=='joy':set_joy(pos)
   elif kind=='look':look(old,pos)
   finger_map[e.finger_id][1]=pos
  elif e.type==pygame.FINGERUP and e.finger_id in finger_map:
   kind,_=finger_map.pop(e.finger_id)
   if kind=='joy':joy[:]=[0.,0.]
   if kind in ('jump','sprint'):held.discard(kind)
 if screen_mode=='game':
  move_player(f);update_world(dt);update_mobs(dt)
  if px<22 and pz<22 and 'ocean' not in achievements:achievements.add('ocean');notify('Достижение: исследователь океана!')
  if inv['diamond']>=1 and 'diamond' not in achievements:achievements.add('diamond');notify('Достижение: первый алмаз!')
 camera();light=sky();draw_world();draw_mobs();draw_weather()
 if third_person:
  p=project((px,py-.65,pz))
  if p:pygame.draw.rect(screen,(30,150,170),(p[0]-max(2,int(250/p[2])),p[1]-max(3,int(500/p[2])),max(4,int(500/p[2])),max(6,int(850/p[2]))))
 draw_ui()
 if screen_mode=='menu':draw_menu()
 elif screen_mode=='craft':draw_craft()
 pygame.display.flip()
 if pygame.time.get_ticks()-last_save>30000:save_game();last_save=pygame.time.get_ticks()
save_game();pygame.quit()
