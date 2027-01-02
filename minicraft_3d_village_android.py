"""MiniCraft 3D — Ultimate
Python 3 + pygame. Mobile-friendly controls; desktop keyboard/mouse also supported.
Run: python minicraft_3d_full_update.py
"""
import pygame, math, random, json, os, copy, array
from collections import deque

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
INFO = pygame.display.Info()
ANDROID = 'ANDROID_ARGUMENT' in os.environ or 'ANDROID_ROOT' in os.environ
long_side = max(INFO.current_w, INFO.current_h)
short_side = max(1, min(INFO.current_w, INFO.current_h))
if ANDROID:
    H = 540
    W = max(800, int(H * long_side / short_side))
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.SCALED)
else:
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

# ----- Sounds (generated, no files needed) -----
SOUNDS={}
try:
 rate,_,channels=pygame.mixer.get_init()
 for name,freq,dur,noise in (('step',90,.06,1),('mine',160,.12,.8),('place',260,.08,.3),('hit',110,.14,.5),('ok',660,.15,0)):
  n=int(rate*dur);buf=array.array('h')
  for i in range(n):
   v=random.uniform(-1,1)*noise+math.sin(math.tau*freq*i/rate)*(1-noise)
   buf.extend([int(v*(1-i/n)*5000)]*channels)
  SOUNDS[name]=pygame.mixer.Sound(buffer=buf.tobytes())
except Exception as exc:print('Звук недоступен:',exc)
def play(name):
 if name in SOUNDS:SOUNDS[name].play()

# ----- Blocks and items -----
COLORS = {
 'grass':(77,166,66),'dirt':(125,80,48),'stone':(125,132,140),'wood':(112,75,43),
 'planks':(178,133,76),'leaves':(42,126,55),'sand':(225,207,139),'water':(42,111,210),
 'coal':(42,43,47),'iron':(190,150,120),'gold':(235,190,45),'diamond':(45,225,220),
 'glass':(145,215,235),'brick':(165,76,59),'snow':(235,245,255),'cactus':(50,145,70),
 'farmland':(115,77,45),'wheat':(220,185,55),'torch':(255,185,65),'chest':(145,90,40),
 'coral':(235,105,145),'ice':(155,220,245),'obsidian':(48,32,75),'portal':(145,60,220),'emerald':(45,205,105),'bread':(205,165,85),'lava':(255,105,15),'netherrack':(105,42,38),'sprout':(120,170,60)
}
PASSABLE={'water','portal','wheat','torch','lava','sprout'}
ITEMS=['dirt','stone','wood','coal','iron','gold','diamond','planks','sticks','glass','brick','sword','pickaxe','axe','shovel','armor','shield','door','portal','meat','snow','cactus','chest','wheat','seeds','fish','torch','obsidian','emerald','bread','sand']
NAMES={'dirt':'Земля','stone':'Камень','wood':'Дерево','coal':'Уголь','iron':'Железо','gold':'Золото','diamond':'Алмаз','planks':'Доски','sticks':'Палки','glass':'Стекло','brick':'Кирпич','sword':'Меч','pickaxe':'Кирка','axe':'Топор','shovel':'Лопата','armor':'Броня','shield':'Щит','door':'Дверь','portal':'Портал','meat':'Мясо','snow':'Снег','cactus':'Кактус','chest':'Сундук','wheat':'Пшеница','seeds':'Семена','fish':'Рыба','torch':'Факел','obsidian':'Обсидиан','emerald':'Изумруд','bread':'Хлеб','sand':'Песок'}
# Рецепты: ингредиенты, количество результата и категория.
RECIPES={
 'planks':({'wood':1},4,'Блоки'),
 'sticks':({'planks':2},4,'Материалы'),
 'glass':({'sand':2},1,'Блоки'),
 'brick':({'stone':2},2,'Блоки'),
 'sword':({'iron':2,'sticks':1},1,'Оружие'),
 'pickaxe':({'iron':3,'sticks':2},1,'Инструменты'),
 'axe':({'iron':3,'sticks':2},1,'Инструменты'),
 'shovel':({'iron':1,'sticks':2},1,'Инструменты'),
 'armor':({'iron':5},1,'Броня'),
 'shield':({'wood':3,'iron':1},1,'Броня'),
 'door':({'planks':2},1,'Блоки'),
 'chest':({'planks':8},1,'Блоки'),
 'torch':({'coal':1,'sticks':1},4,'Материалы'),
 'portal':({'diamond':3,'obsidian':4},1,'Блоки'),
 'obsidian':({'stone':5,'coal':2},1,'Блоки'),
 'bread':({'wheat':3},1,'Еда')
}
CRAFT_CATEGORIES=['Все','Блоки','Материалы','Инструменты','Оружие','Броня','Еда']
craft_category='Все'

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
# ----- Village: houses, paths and a central square -----
def build_village_house(x,z,kind='planks'):
    # Flatten a compact 5x5 footprint and build a small walk-in house.
    heights=[terrain(x+dx,z+dz)[0] for dx in range(5) for dz in range(5)]
    floor_y=max(heights)
    for dx in range(5):
        for dz in range(5):
            wx,wz=x+dx,z+dz
            world[wx,floor_y-1,wz]='stone'
            for yy in range(floor_y,floor_y+5):
                world.pop((wx,yy,wz),None)
            if dx in (0,4) or dz in (0,4):
                for yy in range(floor_y,floor_y+3):
                    # Door opening on the front wall.
                    if dz==0 and dx==2 and yy in (floor_y,floor_y+1):
                        continue
                    # Windows on the side walls.
                    if yy==floor_y+1 and ((dx==0 and dz==2) or (dx==4 and dz==2)):
                        world[wx,yy,wz]='glass'
                    else:
                        world[wx,yy,wz]=kind
            else:
                world[wx,floor_y,wz]='planks'
        # Flat roof with a contrasting rim.
    for dx in range(5):
        for dz in range(5):
            world[x+dx,floor_y+3,z+dz]='wood' if dx in (0,4) or dz in (0,4) else 'planks'
    # Simple porch path leading to the entrance.
    for dz in range(1,4):
        world[x+2,floor_y-1,z-dz]='stone'
    return floor_y

VILLAGE_CENTER=(43,43)
village_base=build_village_house(35,42)
build_village_house(44,40)
build_village_house(44,48)
# A little central square and a well.
for dx in range(-2,3):
    for dz in range(-2,3):
        wx,wz=43+dx,45+dz
        hy=terrain(wx,wz)[0]
        world[wx,hy-1,wz]='stone'
for dx,dz in ((0,0),(1,0),(0,1),(1,1)):
    wx,wz=43+dx,45+dz
    hy=terrain(wx,wz)[0]
    world[wx,hy,wz]='water'
for dx,dz in ((-1,0),(2,0),(0,-1),(0,2)):
    wx,wz=43+dx,45+dz
    hy=terrain(wx,wz)[0]
    world[wx,hy,wz]='stone'

# ----- Two additional villages and a castle -----
VILLAGE_CENTERS=[(43,43),(18,60),(79,43)]

def build_village(x,z):
    spots=((x,z),(x+8,z+2),(x+2,z+9))
    for hx,hz in spots:
        build_village_house(hx,hz)
    # Main road and a small crop field.
    for dx in range(-1,13):
        for dz in (5,6):
            wx,wz=x+dx,z+dz
            if 1<=wx<95 and 1<=wz<95:
                hy=terrain(wx,wz)[0]
                world[wx,hy-1,wz]='stone'
    for dx in range(5):
        for dz in range(3):
            wx,wz=x+4+dx,z+8+dz
            hy=terrain(wx,wz)[0]
            world[wx,hy-1,wz]='farmland'
            world[wx,hy,wz]='wheat' if (dx+dz)%2==0 else 'farmland'
    return spots

def build_castle(x,z):
    size=17
    floor_y=max(terrain(x+dx,z+dz)[0] for dx in range(size) for dz in range(size))
    for dx in range(size):
        for dz in range(size):
            wx,wz=x+dx,z+dz
            world[wx,floor_y-1,wz]='stone'
            for yy in range(floor_y,floor_y+12):
                world.pop((wx,yy,wz),None)
            if dx in (0,16) or dz in (0,16):
                for yy in range(floor_y,floor_y+6):
                    if dz==0 and 7<=dx<=9 and yy<floor_y+3:
                        continue
                    world[wx,yy,wz]='brick' if yy%2==0 else 'stone'
            elif 5<=dx<=11 and 5<=dz<=11 and (dx in (5,11) or dz in (5,11)):
                for yy in range(floor_y,floor_y+5):
                    world[wx,yy,wz]='stone'
            elif 5<=dx<=11 and 5<=dz<=11:
                world[wx,floor_y,wz]='planks'
    for tx,tz in ((0,0),(13,0),(0,13),(13,13)):
        for dx in range(4):
            for dz in range(4):
                for yy in range(floor_y,floor_y+10):
                    world[x+tx+dx,yy,z+tz+dz]='brick' if yy%3 else 'stone'
                world[x+tx+dx,floor_y+10,z+tz+dz]='stone'
    for dx in range(6,11):
        for dz in range(6,11):
            world[x+dx,floor_y+5,z+dz]='brick'
    world[x+8,floor_y+11,z+8]='gold'

build_village(13,56)
build_village(73,39)
build_castle(72,68)

# Nether-портал и лавовая площадка в стиле Minecraft (рядом с главной деревней).
def build_nether_gate(x,z):
    floor_y=max(terrain(x+dx,z+dz)[0] for dx in range(5) for dz in range(5))
    # Обсидиановая рама, обращённая к игроку со стороны юга.
    for dx in range(5):
        for dy in range(5):
            if dx in (0,4) or dy in (0,4):
                world[x+dx,floor_y+dy,z]='obsidian'
            else:
                world[x+dx,floor_y+dy,z]='portal'
    # Площадка из незерака и лавовые канавы перед порталом.
    for dx in range(-2,7):
        for dz in range(-3,2):
            wx,wz=x+dx,z+dz
            if 1<=wx<95 and 1<=wz<95:
                world[wx,floor_y-1,wz]='netherrack'
                if dz in (-2,-1) and dx not in (0,4):
                    world[wx,floor_y,wz]='lava'
    # Каменные дорожки и светящиеся факелы у поселений.
    for tx,tz in ((x-3,z-1),(x+6,z-1),(x+2,z+2)):
        hy=terrain(tx,tz)[0]
        world[tx,hy,tz]='torch'

build_nether_gate(29,45)

# Тёплое освещение у домов деревень: факелы помогают ориентироваться ночью.
for vx,vz in ((35,42),(44,40),(44,48),(13,56),(21,58),(15,65),(73,39),(81,41),(75,48)):
    for tx,tz in ((vx+2,vz-1),(vx-1,vz+2)):
        if 1<=tx<95 and 1<=tz<95:
            hy=terrain(tx,tz)[0]
            world[tx,hy,tz]='torch'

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
health=100.; hunger=100.; xp=0; level=1; day=37.5; weather='clear'; weather_timer=0.
portal_dimension='overworld'; other_world={}; other_mobs=[]; back_pos=[8.,8.]; open_chest=None; panel_rects=[]; step_wait=0; chest_storage={}; achievements=set(); fish_cooldown=0
# Фаза анимации рук и ног главного героя
player_walk_phase=0.0; player_swing=0.0; player_moving=False
creative_mode=False; graphics_quality='medium' if ANDROID else 'high'; show_minimap=True
SAVE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'minicraft_full_save.json'); last_save=0; message='Добро пожаловать в MiniCraft 3D!'; message_until=6000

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
        'mobs':mobs,'other_world':[[x,y,z,b] for (x,y,z),b in other_world.items()],'other_mobs':other_mobs,'back':back_pos,'dimension':portal_dimension,'chest':chest_storage,'achievements':list(achievements),'creative_mode':creative_mode,'graphics_quality':graphics_quality,'show_minimap':show_minimap}
  tmp=SAVE+'.tmp'
  with open(tmp,'w',encoding='utf8') as f: json.dump(data,f,ensure_ascii=False,separators=(',',':'))
  os.replace(tmp,SAVE)
 except Exception as e: print('Save error:',e)

def load_game():
 global world,px,py,pz,yaw,pitch,health,hunger,xp,level,day,weather,mobs,portal_dimension,chest_storage,achievements,creative_mode,graphics_quality,show_minimap
 global other_world,other_mobs,back_pos
 if not os.path.exists(SAVE):return
 try:
  with open(SAVE,encoding='utf8') as f:d=json.load(f)
  if not isinstance(d,dict):raise ValueError('Неверный формат сохранения')

  # Загружаем только известные блоки и координаты в пределах мира.
  w={}
  for row in d.get('world',[]):
   if isinstance(row,(list,tuple)) and len(row)==4:
    x,y,z,b=row
    if isinstance(b,str) and b in COLORS and all(type(v) is int for v in (x,y,z)) and 0<=x<96 and 0<=z<96 and 0<=y<32:
     w[x,y,z]=b
  if w:world=w

  ow={}
  for row in d.get('other_world',[]):
   if isinstance(row,(list,tuple)) and len(row)==4:
    x,y,z,b=row
    if isinstance(b,str) and b in COLORS and all(type(v) is int for v in (x,y,z)) and 0<=x<96 and 0<=z<96 and 0<=y<32:
     ow[x,y,z]=b
  other_world=ow
  other_mobs=[]
  bp=d.get('back',[8.,8.])
  if isinstance(bp,(list,tuple)) and len(bp)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in bp):
   back_pos=[max(1.,min(94.,float(bp[0]))),max(1.,min(94.,float(bp[1])))]
  else:back_pos=[8.,8.]

  saved_inv=d.get('inv',{})
  if isinstance(saved_inv,dict):
   for k,v in saved_inv.items():
    if k in inv:
     try:inv[k]=max(0,min(9999,int(v)))
     except (TypeError,ValueError,OverflowError):pass

  p=d.get('player',[])
  if isinstance(p,(list,tuple)) and len(p)==5 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in p):
   px,py,pz,yaw,pitch=map(float,p)
   px=max(1.,min(94.,px));pz=max(1.,min(94.,pz));py=max(0.,min(32.,py))

  def safe_number(value,default,low,high):
   try:
    value=float(value)
    return max(low,min(high,value)) if math.isfinite(value) else default
   except (TypeError,ValueError,OverflowError):return default

  health=safe_number(d.get('health',100),100,1,100)
  hunger=safe_number(d.get('hunger',100),100,0,100)
  xp=int(safe_number(d.get('xp',0),0,0,1000000))
  level=int(safe_number(d.get('level',1),1,1,100000))
  day=safe_number(d.get('day',37.5),37.5,0,100000000)
  weather=d.get('weather','clear') if d.get('weather') in ('clear','rain','snow','storm') else 'clear'

  known={'zombie','skeleton','sheep','pig','cow','wolf','tamed_wolf','creeper','enderman','horse','dragon','golem','villager'}
  mobs=[]
  for source in d.get('mobs',[]):
   if not isinstance(source,dict) or not isinstance(source.get('type'),str) or source.get('type') not in known:continue
   if not all(isinstance(source.get(k),(int,float)) and math.isfinite(source[k]) for k in ('x','z','hp')):continue
   m=source.copy();m['x']=max(1.,min(94.,float(m['x'])));m['z']=max(1.,min(94.,float(m['z'])))
   m['hp']=safe_number(m['hp'],1,0,10000)
   m['y']=safe_number(m.get('y',top_y(int(m['x']),int(m['z']))+1),1,0,40)
   m['max_hp']=safe_number(m.get('max_hp',max(1,m['hp'])),max(1,m['hp']),1,10000)
   m['cool']=safe_number(m.get('cool',0),0,0,1000);m['phase']=safe_number(m.get('phase',0),0,-100000,100000)
   if m['hp']<=0:continue
   if m.get('type')=='villager':
    for key in ('home','work','wander'):
     val=m.get(key)
     if not isinstance(val,(list,tuple)) or len(val)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in val):
      m[key]=[m['x'],m['z']]
     else:m[key]=[max(1.,min(94.,float(val[0]))),max(1.,min(94.,float(val[1])))]
    m.setdefault('role','житель');m.setdefault('state','гуляет');m['think']=safe_number(m.get('think',0),0,0,1000)
   mobs.append(m)

  other_mobs=[]
  for source in d.get('other_mobs',[]):
   if isinstance(source,dict) and isinstance(source.get('type'),str) and source.get('type') in known and all(isinstance(source.get(k),(int,float)) and math.isfinite(source[k]) for k in ('x','z','hp')):
    m=source.copy();m['x']=max(1.,min(94.,float(m['x'])));m['z']=max(1.,min(94.,float(m['z'])))
    m['hp']=safe_number(m['hp'],1,0,10000)
    m.setdefault('y',ground(m['x'],m['z']));m.setdefault('max_hp',max(1,m['hp']));m.setdefault('cool',0.);m.setdefault('phase',0.)
    if m['hp']>0:other_mobs.append(m)

  portal_dimension=d.get('dimension','overworld') if d.get('dimension') in ('overworld','ether') else 'overworld'
  raw_chest=d.get('chest',{})
  chest_storage={}
  if isinstance(raw_chest,dict):
   for chest_id,contents in raw_chest.items():
    if isinstance(contents,dict):
     chest_storage[str(chest_id)]={k:max(0,min(9999,int(v))) for k,v in contents.items() if k in inv and isinstance(v,(int,float)) and math.isfinite(v)}
  raw_achievements=d.get('achievements',[])
  achievements=set(a for a in raw_achievements if isinstance(a,str)) if isinstance(raw_achievements,list) else set()
  if not other_world:portal_dimension='overworld'
  creative_mode=bool(d.get('creative_mode',False))
  graphics_quality=d.get('graphics_quality','high') if d.get('graphics_quality') in ('low','medium','high') else 'high'
  show_minimap=bool(d.get('show_minimap',True))
  notify('Сохранение загружено')
 except Exception as e:
  print('Load error:',e);notify('Сохранение повреждено — создан новый мир')

# ----- Mobs -----
mobs=[]
def spawn(kind,x=None,z=None):
 x=float(x if x is not None else random.randint(5,90)); z=float(z if z is not None else random.randint(5,90))
 hp={'zombie':4,'skeleton':3,'sheep':3,'pig':3,'cow':5,'wolf':4,'tamed_wolf':5,'creeper':4,'enderman':12,'horse':8,'dragon':55,'golem':90,'villager':12}.get(kind,3)
 mob={'type':kind,'x':x,'z':z,'y':max(0,top_y(int(x),int(z))+1),'hp':hp,'max_hp':hp,'cool':0.,'phase':random.random()*math.tau}
 if kind=='villager':
  mob.update({'home':[x,z],'work':[x,z],'role':'житель','state':'гуляет','think':0.})
 mobs.append(mob)
for kind,count in [('zombie',8),('skeleton',4),('sheep',7),('pig',5),('cow',4),('wolf',3),('creeper',3),('enderman',2),('horse',2),('villager',0),('golem',1)]:
 for _ in range(count):spawn(kind)
# Residents stay close to the village and wander between the houses.
for vx,vz in [(33,43),(42,38),(50,42),(50,50),(42,54)]:
 spawn('villager',vx,vz)
# New villages each have farmers and residents assigned to their own homes.
for center_x,center_z in [(15,58),(75,41)]:
 for index,(ox,oz) in enumerate(((2,2),(10,4),(4,11),(3,3),(11,5))):
  spawn('villager',center_x+ox,center_z+oz)
  resident=mobs[-1]
  resident.update({'home':[center_x+ox,center_z+oz],
                   'work':[center_x+6,center_z+9],
                   'role':'фермер' if index%2==0 else 'житель'})
# Keep every resident near the nearest settlement and assign a nearby home.
house_centers=[(37,44),(46,42),(46,50),(15,58),(23,60),(17,67),
               (75,41),(83,43),(77,50)]
for index,m in enumerate(q for q in mobs if q['type']=='villager'):
 hx,hz=min(house_centers,key=lambda point:math.hypot(point[0]-m['x'],point[1]-m['z']))
 m['home']=[hx,hz]
 if m.get('role') not in ('фермер','житель'):
  m['role']='фермер' if index%2==0 else 'житель'
 m['work']=[hx+1,hz+7]
spawn('dragon',70,70)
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

def chest_key(p):return f'{portal_dimension}:{p[0]},{p[1]},{p[2]}'
def mine():
 p,_=ray_target()
 if not p:return
 b=world[p]
 if b=='portal' and portal_dimension=='ether':notify('Обратный портал неразрушим');return
 if p[1]<=0:notify('Нижний слой неразрушим');return
 drop='seeds' if b in ('wheat','sprout') else 'dirt' if b in ('grass','farmland') else b
 if drop in inv:inv[drop]+=1
 del world[p]; globals().update(_VIS_KEY=None); add_xp(1); play('mine')
 if b=='chest':
  for k,v in chest_storage.pop(chest_key(p),{}).items():inv[k]=inv.get(k,0)+v

def place():
 p,prev=ray_target()
 if p and prev and selected in COLORS and selected!='wheat' and (creative_mode or inv.get(selected,0)>0):
  x,y,z=prev
  if 0<=x<96 and 0<=z<96 and 0<=y<32 and (x,y,z) not in world:
   if (x,y,z) not in player_cells():
    world[x,y,z]=selected;globals().update(_VIS_KEY=None);play('place')
    if not creative_mode: inv[selected]-=1

def player_cells():
 for x in range(math.floor(px-.24),math.floor(px+.25)+1):
  for y in range(math.floor(py-1.58),math.floor(py+.15)+1):
   for z in range(math.floor(pz-.24),math.floor(pz+.25)+1):yield x,y,z

def attack():
 candidates=[(math.hypot(m['x']-px,m['z']-pz),m) for m in mobs if math.hypot(m['x']-px,m['z']-pz)<3]
 if not candidates: return
 _,m=min(candidates,key=lambda q:q[0]); dmg=7 if inv['sword'] else 2
 if inv['pickaxe'] and m['type'] in ('enderman','dragon'):dmg+=1
 m['hp']-=dmg;play('hit')
 if m['hp']<=0:
  kind=m['type'];mobs.remove(m);add_xp(8 if kind=='dragon' else 3)
  if kind in ('pig','cow','sheep'):inv['meat']+=2
  elif kind in ('zombie','skeleton','creeper','enderman'):inv['coal']+=2
  elif kind in ('dragon','golem'):
   inv['diamond']+=8 if kind=='dragon' else 4;achievements.add('boss');notify('Босс повержен! Награда получена')

def craft(item):
 if item not in RECIPES:notify('Нет рецепта');return
 ingredients,out,category=RECIPES[item]
 if not creative_mode:
  missing=[f'{NAMES[src]} x{need}' for src,need in ingredients.items() if inv.get(src,0)<need]
  if missing:
   notify('Не хватает: '+', '.join(missing));return
  for src,need in ingredients.items():inv[src]-=need
 inv[item]=inv.get(item,0)+out
 add_xp(2);play('ok');notify('Создано: '+NAMES[item]+' x'+str(out))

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

def travel():
 global world,mobs,other_world,other_mobs,back_pos,portal_dimension,px,py,pz,yaw,pitch,vy
 to_ether=portal_dimension=='overworld'
 if to_ether:back_pos=[px,pz]
 if to_ether and not other_world:
  other_world={}
  for x in range(96):
   for z in range(96):
    h=3+int(2*math.sin(x*.3)*math.cos(z*.25)) if abs(x-48)>4 or abs(z-48)>4 else 3
    for y in range(max(1,h)):
     other_world[x,y,z]='obsidian' if y==0 else 'emerald' if (x*7+z*13+y)%97==0 else 'ice' if y==h-1 else 'stone'
  other_world[48,3,51]='portal'
  keep=mobs;mobs=[]
  for _ in range(14):spawn('enderman')
  other_mobs,mobs=mobs,keep
 world,other_world=other_world,world;mobs,other_mobs=other_mobs,mobs
 portal_dimension='ether' if to_ether else 'overworld'
 px,pz=(48.5,48.5) if to_ether else back_pos
 py=ground(px,pz)+1.6;yaw=pitch=vy=0.
 notify('Измерение Эфира: портал перед тобой' if to_ether else 'Возвращение в обычный мир')

TRADES=[('coal',3,'emerald',1),('wheat',4,'emerald',1),('fish',2,'emerald',1),('emerald',1,'bread',2),('emerald',3,'iron',2),('emerald',6,'diamond',1)]
def trade(give,n,get,m):
 if inv[give]<n:notify(f'Нужно: {NAMES[give]} x{n}');return
 inv[give]-=n;inv[get]+=m;play('ok')
def use_item(i):
 global selected,screen_mode
 if i in ('meat','fish','bread'):
  global hunger
  if hunger<96:inv[i]-=1;hunger=min(100,hunger+{'meat':32,'fish':24,'bread':20}[i])
 elif i in COLORS:selected=i;screen_mode='game'
def move_item(src,dst,i):
 if src.get(i,0)>0:src[i]-=1;dst[i]=dst.get(i,0)+1

def panel_entries():
 if screen_mode=='inv':return 'ИНВЕНТАРЬ: нажми, чтобы съесть или выбрать',[(f'{NAMES[i]}: {inv[i]}',lambda i=i:use_item(i)) for i in ITEMS if inv[i]>0]
 if screen_mode=='trade':return 'ДЕРЕВЕНСКИЙ ТОРГОВЕЦ — ОБМЕН РЕСУРСОВ',[(f'{NAMES[g]} x{n} > {NAMES[r]} x{m}',lambda t=(g,n,r,m):trade(*t)) for g,n,r,m in TRADES]
 box=chest_storage.setdefault(open_chest,{})
 put=[(f'+ {NAMES[i]} ({inv[i]})',lambda i=i:move_item(inv,box,i)) for i in ITEMS if inv[i]>0]
 take=[(f'- {NAMES[i]} ({v})',lambda i=i:move_item(box,inv,i)) for i,v in box.items() if v>0 and i in NAMES]
 return 'СУНДУК: + положить, - взять',take+put

def draw_panel():
 shade=pygame.Surface((W,H),pygame.SRCALPHA);shade.fill((0,0,0,200));screen.blit(shade,(0,0))
 title,entries=panel_entries();label(title,(W//2,24),center=True);panel_rects.clear()
 cols=2 if screen_mode=='trade' else 4;width=(W-40)//cols
 step=min(52,(H-140)//max(1,math.ceil(len(entries)/cols)))
 for n,(text,action) in enumerate(entries):
  r=pygame.Rect(20+(n%cols)*width,48+(n//cols)*step,width-8,step-4)
  pygame.draw.rect(screen,(50,95,110),r,border_radius=6);label(text,r.center,center=True);panel_rects.append((r,action))
 pygame.draw.rect(screen,(60,85,105),close_rect,border_radius=8);label('ЗАКРЫТЬ',close_rect.center,center=True)

def interact():
 global screen_mode,open_chest
 target,_=ray_target(5)
 b=world.get(target) if target else None
 if b not in ('wheat','sprout','farmland','chest','portal') and any(m['type']=='villager' and math.hypot(m['x']-px,m['z']-pz)<3.2 for m in mobs):screen_mode='trade';return
 if b=='portal':travel()
 elif b=='chest':
  open_chest=chest_key(target);box=chest_storage.setdefault(open_chest,{})
  for k,v in chest_storage.pop('old',{}).items():box[k]=box.get(k,0)+v
  screen_mode='chest'
 elif b=='sprout':notify('Ещё растёт')
 elif b=='wheat':inv['wheat']+=1;world[target]='farmland';inv['seeds']+=1
 elif b=='farmland' and inv['seeds']>0:inv['seeds']-=1;world[target]='sprout';notify('Посажено. Нужно подождать')
 elif b in ('dirt','grass') and inv['seeds']>0:world[target]='farmland';notify('Грядка готова')
 else:notify('Нечего использовать')

# ----- 3D projection and rendering -----
FOV=int(min(W*.55,H))
# Блоки заполняют всю ячейку сетки — промежутков между ними нет.
BLOCK_SCALE=1.0
BLOCK_OFFSET=0.0
FACES=[((0,0,-1),[(BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET),(1-BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET),(BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET)]),((0,0,1),[(BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET),(BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET)]),((-1,0,0),[(BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET),(BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET),(BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET),(BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET)]),((1,0,0),[(1-BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET),(1-BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET)]),((0,1,0),[(BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,BLOCK_OFFSET),(1-BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET),(BLOCK_OFFSET,1-BLOCK_OFFSET,1-BLOCK_OFFSET)]),((0,-1,0),[(BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET),(BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,BLOCK_OFFSET,1-BLOCK_OFFSET),(1-BLOCK_OFFSET,BLOCK_OFFSET,BLOCK_OFFSET)])]
cam=(px,py,pz)
def project(point):
 dx,dy,dz=point[0]-cam[0],point[1]-cam[1],point[2]-cam[2]
 sy,cy=math.sin(yaw),math.cos(yaw);sp,cp=math.sin(pitch),math.cos(pitch)
 h=dx*sy+dz*cy;depth=h*cp+dy*sp
 if depth<=.15:return None
 side=dx*cy-dz*sy;vertical=dy*cp-h*sp
 return (int(W/2+side*FOV/depth),int(H/2-vertical*FOV/depth),depth)

def project_face(points):
 """Проецирует грань, обрезая часть позади камеры (иначе вблизи появляются дыры)."""
 sy,cy=math.sin(yaw),math.cos(yaw);sp,cp=math.sin(pitch),math.cos(pitch);near=.15
 v=[]
 for p in points:
  dx,dy,dz=p[0]-cam[0],p[1]-cam[1],p[2]-cam[2];h=dx*sy+dz*cy
  v.append((dx*cy-dz*sy,dy*cp-h*sp,h*cp+dy*sp))
 out=[]
 for i,a in enumerate(v):
  b=v[(i+1)%len(v)]
  if a[2]>=near:out.append(a)
  if (a[2]>=near)!=(b[2]>=near):
   t=(near-a[2])/(b[2]-a[2]);out.append(tuple(a[k]+(b[k]-a[k])*t for k in range(3)))
 if len(out)<3:return None
 return sum(q[2] for q in out)/len(out),[(int(W/2+q[0]*FOV/q[2]),int(H/2-q[1]*FOV/q[2])) for q in out]

def sky():
 phase=(day%150)/150; light=max(.10,(math.sin(phase*math.tau-math.pi/2)+1)/2)
 screen.fill((int(13+105*light),int(20+165*light),int(45+200*light)))
 if portal_dimension=='ether':screen.fill((55,25,85))
 global LIGHT,SKY
 LIGHT=.8 if portal_dimension=='ether' else .35+.65*light
 SKY=screen.get_at((0,0))[:3]
 # sun/moon and stars
 if light<.45:
  rng=random.Random(7)
  for _ in range(65):pygame.draw.circle(screen,(220,225,245),(rng.randrange(W),rng.randrange(int(H*.55))),1)
 else:pygame.draw.circle(screen,(255,235,150),(int(W*.78),int(H*.17)),max(12,int(min(W,H)*.025)))
 return light

# ----- Classic Minecraft-style pixel textures -----
# Текстуры генерируются локально: игре не нужны внешние PNG-файлы.
_TEXTURES = {}
_TEXTURE_SCALED = {}

def _make_block_texture(block, face_no):
 key=(block, face_no)
 if key in _TEXTURES:
  return _TEXTURES[key]
 base=COLORS.get(block, (150,150,150))
 tex=pygame.Surface((16,16),pygame.SRCALPHA)
 rng=random.Random(sum(ord(c) for c in block)*97 + face_no*7919)
 # Верхняя грань травы зелёная, боковая — земля с травяной кромкой.
 if block=='grass' and face_no==4:
  base=(83,174,62)
 elif block=='grass':
  base=(126,83,49)
 for yy in range(16):
  for xx in range(16):
   c=base
   if block=='grass' and face_no!=4 and yy<3:
    c=(78+rng.randrange(-8,9),158+rng.randrange(-12,13),54+rng.randrange(-7,8))
   elif block in ('stone','coal','iron','gold','diamond','netherrack','obsidian'):
    n=rng.choice((-24,-14,-8,0,0,0,8,14,22))
    c=tuple(max(0,min(255,v+n)) for v in base)
    if block in ('coal','iron','gold','diamond') and rng.random()<.13:
     c=COLORS[block]
   elif block=='wood':
    n=14 if xx in (2,3,8,9,14) else rng.randrange(-8,9)
    c=(max(0,min(255,base[0]+n)),max(0,min(255,base[1]+n)),max(0,min(255,base[2]+n)))
   elif block=='planks':
    n=14 if yy in (3,4,10,11) else rng.randrange(-9,10)
    c=tuple(max(0,min(255,v+n)) for v in base)
   elif block=='leaves':
    n=rng.randrange(-28,29);c=tuple(max(0,min(255,v+n)) for v in base)
   elif block=='sand':
    n=rng.randrange(-12,13);c=tuple(max(0,min(255,v+n)) for v in base)
   elif block=='water':
    n=rng.randrange(-10,11);c=(max(0,base[0]+n),max(0,base[1]+n),min(255,base[2]+n))
   elif block=='brick':
    if yy in (0,7,8,15) or (xx+(8 if yy>=8 else 0))%8==0:c=(75,48,42)
    else:
     n=rng.randrange(-10,11);c=tuple(max(0,min(255,v+n)) for v in base)
   elif block=='snow':
    n=rng.randrange(-8,9);c=tuple(max(0,min(255,v+n)) for v in base)
   tex.set_at((xx,yy),c)
 _TEXTURES[key]=tex
 return tex

# Освещение и цвет неба текущего кадра.
LIGHT=1.0
SKY=(120,180,240)
GLOWING={'torch','lava','portal'}
_SAMPLES={}

def texture_samples(block,face_no,n):
 """Цвета текстуры, уменьшенной до n x n."""
 key=(block,face_no,n)
 if key not in _SAMPLES:
  src=_make_block_texture(block,face_no)
  small=(pygame.transform.smoothscale if n==1 else pygame.transform.scale)(src,(n,n))
  _SAMPLES[key]=[[tuple(small.get_at((i,j)))[:3] for i in range(n)] for j in range(n)]
 return _SAMPLES[key]

def tone(col,mult,fog_k):
 return tuple(max(0,min(255,int(c*mult*(1-fog_k)+q*fog_k))) for c,q in zip(col,SKY))

def draw_textured_face(pos,block,face_no,n,mult,fog_k):
 """Делит грань на n x n ячеек в 3D, поэтому текстура соблюдает перспективу."""
 x,y,z=pos
 k=face_no%2
 def point(u,v):
  if face_no<2:return (x+u,y+1-v,z+k)
  if face_no<4:return (x+k,y+1-v,z+u)
  return (x+u,y+(1 if face_no==4 else 0),z+v)
 colors=texture_samples(block,face_no,n)
 for j in range(n):
  for i in range(n):
   cell=project_face([point(i/n,j/n),point((i+1)/n,j/n),point((i+1)/n,(j+1)/n),point(i/n,(j+1)/n)])
   if cell:pygame.draw.polygon(screen,tone(colors[j][i],mult,fog_k),cell[1])

_VIS_KEY=None;_VIS=[];_VIS_TIME=0
def visible_blocks(cx,cy,cz,r):
 """Блоки хотя бы с одной открытой гранью. Обновляется при шаге или раз в 0.4 с."""
 global _VIS_KEY,_VIS,_VIS_TIME
 key=(id(world),cx,cy,cz,r);now=pygame.time.get_ticks()
 if key!=_VIS_KEY or now-_VIS_TIME>400:
  _VIS_KEY,_VIS_TIME,_VIS=key,now,[]
  for x in range(max(0,cx-r),min(96,cx+r+1)):
   for z in range(max(0,cz-r),min(96,cz+r+1)):
    for y in range(max(0,cy-10),min(32,cy+11)):
     b=world.get((x,y,z))
     if not b:continue
     faces=[]
     for face in FACES:
      nx,ny,nz=face[0];nb=world.get((x+nx,y+ny,z+nz))
      if not nb or (nb in PASSABLE and b not in PASSABLE):faces.append(face)
     if faces:_VIS.append((x,y,z,b,faces))
 return _VIS

def draw_world():
 faces=[];cx,cz=math.floor(cam[0]),math.floor(cam[2]);r=({'low':6,'medium':8,'high':11} if ANDROID else {'low':7,'medium':10,'high':14})[graphics_quality]
 sy,cy=math.sin(yaw),math.cos(yaw);sp,cp=math.sin(pitch),math.cos(pitch);wide=W/(2*FOV);tall=H/(2*FOV)
 for x,y,z,b,open_faces in visible_blocks(cx,math.floor(cam[1]),cz,r):
    ax,ay,az=x+.5-cam[0],y+.5-cam[1],z+.5-cam[2];h=ax*sy+az*cy;depth=h*cp+ay*sp
    if depth<-.9 or abs(ax*cy-az*sy)>max(0,depth)*wide+2 or abs(ay*cp-h*sp)>max(0,depth)*tall+2:continue
    for (nx,ny,nz),verts in open_faces:
     if nx*(cam[0]-x-.5-nx*.5)+ny*(cam[1]-y-.5-ny*.5)+nz*(cam[2]-z-.5-nz*.5)<=0:continue
     face=project_face([(x+a,y+c,z+d) for a,c,d in verts])
     if not face:continue
     shade=.66+ny*.23
     if nx:shade*=.82
     face_no=FACES.index(((nx,ny,nz),verts))
     faces.append((face[0],face[1],texture_samples(b,face_no,1)[0][0],b,face_no,(x,y,z),shade))
 return faces

def draw_target():
 p,_=ray_target()
 if not p:return
 c=[project((p[0]+BLOCK_OFFSET+i*BLOCK_SCALE,p[1]+BLOCK_OFFSET+j*BLOCK_SCALE,p[2]+BLOCK_OFFSET+k*BLOCK_SCALE)) for i in (0,1) for j in (0,1) for k in (0,1)]
 for a in range(8):
  for bit in (1,2,4):
   if not a&bit and c[a] and c[a|bit]:pygame.draw.line(screen,(255,255,255),c[a][:2],c[a|bit][:2],2)

def draw_crosshair():
 c=(W//2,H//2)
 if third_person:
  # Прицел показывает точку, в которую смотрит персонаж.
  hit,_=ray_target()
  d=math.dist((px,py,pz),(hit[0]+.5,hit[1]+.5,hit[2]+.5)) if hit else 5
  q=project((px+math.sin(yaw)*math.cos(pitch)*d,py+math.sin(pitch)*d,pz+math.cos(yaw)*math.cos(pitch)*d))
  if not q:return
  c=q[:2]
 for col,w in (((20,20,20),4),((255,255,255),2)):
  pygame.draw.line(screen,col,(c[0]-9,c[1]),(c[0]+9,c[1]),w)
  pygame.draw.line(screen,col,(c[0],c[1]-9),(c[0],c[1]+9),w)

def draw_mobs(world_faces):
 """Рисует мобов объёмными блочными моделями в стиле Minecraft."""
 palette={
  'zombie':(55,145,65),'skeleton':(220,220,205),'sheep':(235,235,225),
  'pig':(235,135,155),'cow':(105,75,55),'wolf':(145,145,155),
  'tamed_wolf':(90,170,235),'creeper':(40,165,65),'enderman':(35,25,55),
  'horse':(145,95,65),'dragon':(110,25,40),'golem':(155,165,170),
  'villager':(185,135,95)
 }
 # Каждая деталь — отдельный прямоугольный блок (центр и размеры).
 faces_idx=((0,1,2,3),(4,5,6,7),(0,4,7,3),
            (1,2,6,5),(3,2,6,7),(0,1,5,4))
 rendered=list(world_faces)
 for m in sorted(mobs,key=lambda a:-math.hypot(a['x']-cam[0],a['z']-cam[2])):
  if math.hypot(m['x']-cam[0],m['z']-cam[2])>14:
   continue
  kind=m['type']; base=palette.get(kind,(150,150,150))
  x,y,z=m['x'],m['y'],m['z']
  phase=m.get('phase',0.0)
  swing=math.sin(phase*4.0)*.20
  parts=[]

  def part(ox,oy,oz,wx,hy,wz,col=None):
   parts.append((ox,oy,oz,wx,hy,wz,col or base))

  if kind in ('zombie','skeleton','villager','enderman','golem'):
   tall={'enderman':2.65,'golem':2.35}.get(kind,1.85)
   head=.48 if kind!='enderman' else .42
   torso_w=.62 if kind!='golem' else .95
   torso_d=.34 if kind!='golem' else .55
   part(0,tall*.53,0,torso_w,.78 if kind!='golem' else 1.05,torso_d)
   part(0,tall-.25,0,head,head,head,
        (65,115,55) if kind=='zombie' else
        (40,30,65) if kind=='enderman' else
        (190,150,110) if kind=='villager' else base)
   arm_w=.22 if kind!='golem' else .30
   part(-torso_w*.62,tall*.55+swing,0,arm_w,.72,arm_w,base)
   part(torso_w*.62,tall*.55-swing,0,arm_w,.72,arm_w,base)
   part(-.18,.38+swing,0,.24,.72,.27,base)
   part(.18,.38-swing,0,.24,.72,.27,base)
   # Лицо, брови и характерные детали головы.
   if kind=='villager':
    part(0,tall-.25,.245,.12,.12,.06,(65,45,35))
    part(0,tall-.34,.255,.24,.055,.035,(115,65,45))
    part(0,tall-.02,.02,.58,.13,.58,(105,70,45))
   elif kind in ('zombie','enderman','skeleton'):
    eye=(225,45,35) if kind=='enderman' else (25,25,25)
    part(-.12,tall-.24,.245,.085,.085,.045,eye)
    part(.12,tall-.24,.245,.085,.085,.045,eye)
    if kind=='skeleton':
     part(0,tall-.36,.255,.22,.045,.04,(65,65,60))
    else:
     part(0,tall-.36,.255,.15,.06,.04,(35,25,25))
   if kind=='zombie':
    part(-.34,tall*.53,.02,.10,.18,.38,(38,105,48))
    part(.34,tall*.53,.02,.10,.18,.38,(38,105,48))
   if kind=='golem':
    part(-.50,tall-.35,.05,.18,.16,.20,(105,75,65))
    part(.50,tall-.35,.05,.18,.16,.20,(105,75,65))
  elif kind=='creeper':
   part(0,.82,0,.72,1.05,.48)
   part(0,1.55,0,.62,.62,.62)
   for ox in (-.22,.22):
    part(ox,.30,0,.22,.60,.25)
   part(-.12,1.62,.32,.10,.10,.04,(15,35,15))
   part(.12,1.62,.32,.10,.10,.04,(15,35,15))
   part(0,1.40,.33,.13,.20,.04,(15,35,15))
   part(-.36,1.78,0,.10,.16,.12,(55,125,45))
   part(.36,1.78,0,.10,.16,.12,(55,125,45))
  elif kind=='dragon':
   part(0,1.05,0,1.15,.85,1.75)
   part(0,1.45,.95,.55,.50,.95)
   part(0,1.55,1.55,.65,.48,.65)
   part(0,.85,-1.45,.38,.38,1.45)
   for side in (-1,1):
    part(side*.95,1.45,-.05,1.55,.12,.95,(75,20,35))
    part(side*1.35,1.55,-.15,.95,.10,.65,(90,25,40))
    part(side*.38,.48,.45,.28,.90,.30)
   part(-.20,1.65,1.88,.10,.10,.05,(255,190,40))
   part(.20,1.65,1.88,.10,.10,.05,(255,190,40))
  else:
   # Четвероногие: туловище, голова, шея и четыре кубические ноги.
   body_len=1.05 if kind in ('horse','cow') else .78
   body_h=.55 if kind!='sheep' else .68
   part(0,.82,0,.72,body_h,body_len,
        (225,220,205) if kind=='sheep' else base)
   head_z=body_len*.62
   part(0,1.12,head_z,.48,.48,.48,base)
   part(0,1.00,head_z+.22,.34,.25,.24,base)
   for ox in (-.23,.23):
    for oz in (-body_len*.34,body_len*.34):
     part(ox,.30+swing*(1 if ox*oz>0 else -1),oz,.18,.58,.18,base)
   if kind=='cow':
    part(-.30,1.38,0,.12,.12,.12,(235,235,220))
    part(.30,1.38,0,.12,.12,.12,(235,235,220))
   if kind in ('wolf','tamed_wolf'):
    part(0,1.25,head_z+.30,.22,.12,.18,(45,40,40))
    part(0,1.35,-.48,.20,.20,.20,(base[0],base[1],base[2]))
   if kind=='horse':
    part(0,1.45,-.42,.42,.55,.42,(75,45,30))
    part(-.18,1.42,head_z+.22,.07,.07,.035,(25,20,15))
    part(.18,1.42,head_z+.22,.07,.07,.035,(25,20,15))
   elif kind in ('sheep','pig','cow','wolf','tamed_wolf'):
    eye_col=(30,25,25)
    part(-.14,1.18,head_z+.22,.065,.065,.035,eye_col)
    part(.14,1.18,head_z+.22,.065,.065,.035,eye_col)
    if kind=='pig':
     part(0,1.00,head_z+.34,.23,.16,.07,(205,105,125))
     part(-.055,1.00,head_z+.38,.035,.055,.025,(65,35,40))
     part(.055,1.00,head_z+.38,.035,.055,.025,(65,35,40))
    if kind=='sheep':
     for ex in (-.30,.30):part(ex,1.18,head_z+.05,.16,.18,.18,(245,240,230))

  # Проецируем все грани блоков; дальние грани рисуются первыми.
  for ox,oy,oz,wx,hy,wz,col in parts:
   x0,x1=x+ox-wx/2,x+ox+wx/2
   y0,y1=y+oy-hy/2,y+oy+hy/2
   z0,z1=z+oz-wz/2,z+oz+wz/2
   verts=((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
          (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))
   for face_no,ids in enumerate(faces_idx):
    face=project_face([verts[i] for i in ids])
    if not face:
     continue
    shade=(.72,.72,.82,.82,1.0,.58)[face_no]
    shaded=tuple(max(0,min(255,int(v*shade))) for v in col)
    rendered.append((face[0],face[1],shaded))
  # Полоска здоровья над крупными/враждебными мобами.
  if kind in ('dragon','enderman','creeper','golem'):
   hp_pos=project((x,y+(3.0 if kind=='dragon' else 2.15),z))
   if hp_pos:
    sx,sy,depth=hp_pos; width=max(8,int(FOV/depth*.75))
    rendered.append((depth-0.001,[(sx-width//2,sy),(sx+width//2,sy),
                    (sx+width//2,sy+4),(sx-width//2,sy+4)],(45,35,35)))
    ratio=max(0,min(1,m['hp']/m['max_hp']))
    rendered.append((depth-0.002,[(sx-width//2,sy),(sx-width//2+int(width*ratio),sy),
                    (sx-width//2+int(width*ratio),sy+4),(sx-width//2,sy+4)],(190,45,45)))
 rendered.sort(key=lambda item:item[0],reverse=True)
 radius=({'low':6,'medium':8,'high':11} if ANDROID else {'low':7,'medium':10,'high':14})[graphics_quality]
 for item in rendered:
  depth,pts,col=item[:3]
  # Туман начинается с середины дальности прорисовки.
  fog_k=max(0,min(.9,(depth-radius*.5)/(radius*.5)))
  if len(item)==3:
   pygame.draw.polygon(screen,tone(col,LIGHT,fog_k),pts)
   continue
  block,face_no,pos,shade=item[3:]
  mult=shade*(1.0 if block in GLOWING else LIGHT)
  color=tone(col,mult,fog_k)
  pygame.draw.polygon(screen,color,pts)
  n=1
  if graphics_quality=='high':n=8 if depth<2.5 and not ANDROID else 4 if depth<6 else 1
  elif graphics_quality=='medium' and depth<(3 if ANDROID else 4):n=4
  if n>1:draw_textured_face(pos,block,face_no,n,mult,fog_k)
  # Мягкий контур только рядом с игроком.
  if graphics_quality!='low' and depth<6:
   pygame.draw.polygon(screen,tuple(int(c*.72) for c in color),pts,1)



def draw_player():
 """Рисует главного героя с анимацией ходьбы в третьем лице."""
 if not third_person:
  return
 feet=py-1.6
 swing=player_swing
 bob=abs(swing)*.025 if player_moving else 0.0
 parts=[
  # Левая и правая ноги с обувью.
  (-.17,.18+bob,-swing*.23,.25,.36,.29,(35,48,75)),
  (.17,.18+bob,swing*.23,.25,.36,.29,(35,48,75)),
  (-.17,.58+bob,-swing*.23,.25,.48,.29,(48,91,170)),
  (.17,.58+bob,swing*.23,.25,.48,.29,(48,91,170)),
  # Корпус, пояс и движущиеся руки.
  (0,1.25+bob,0,.62,.72,.34,(35,145,165)),
  (-.43,1.22,-swing*.23,.24,.70,.27,(185,132,94)),
  (.43,1.22,swing*.23,.24,.70,.27,(185,132,94)),
  (-.43,.91,-swing*.23,.25,.32,.28,(35,145,165)),
  (.43,.91,swing*.23,.25,.32,.28,(35,145,165)),
  # Голова, волосы, глаза и рот.
  (0,1.98+bob,0,.52,.52,.52,(190,143,105)),
  (0,2.22+bob,-.015,.54,.12,.54,(75,43,25)),
  (-.13,2.00+bob,.267,.065,.065,.025,(35,55,95)),
  (.13,2.00+bob,.267,.065,.065,.025,(35,55,95)),
  (0,1.87+bob,.27,.16,.045,.025,(115,55,45)),
  (0,.88+bob,0,.63,.09,.36,(90,55,30)),
  # Рюкзак на спине: корпус, верхний клапан и боковые карманы.
  (0,1.30+bob,-.245,.48,.58,.22,(105,65,35)),
  (0,1.59+bob,-.255,.50,.16,.24,(135,88,48)),
  (-.27,1.25+bob,-.23,.12,.28,.22,(125,78,42)),
  (.27,1.25+bob,-.23,.12,.28,.22,(125,78,42)),
  (0,1.22+bob,.185,.16,.20,.035,(225,190,70)),
  # Детали одежды и лица для лучшей читаемости.
  (0,1.34+bob,.181,.18,.20,.035,(225,190,70)),
  (-.13,2.03+bob,.268,.075,.085,.035,(245,245,235)),
  (.13,2.03+bob,.268,.075,.085,.035,(245,245,235)),
  (-.13,2.03+bob,.291,.035,.045,.018,(35,55,95)),
  (.13,2.03+bob,.291,.035,.045,.018,(35,55,95)),
  (0,1.94+bob,.285,.075,.09,.045,(175,115,82)),
  (0,1.84+bob,.285,.20,.045,.035,(95,40,35)),
  (-.13,2.13+bob,.265,.12,.045,.035,(65,35,20)),
  (.13,2.13+bob,.265,.12,.045,.035,(65,35,20)),
 ]
 faces_idx=((0,1,2,3),(4,5,6,7),(0,4,7,3),
            (1,2,6,5),(3,2,6,7),(0,1,5,4))
 rendered=[]
 for ox,oy,oz,wx,hy,wz,col in parts:
  x0,x1=px+ox-wx/2,px+ox+wx/2
  y0,y1=feet+oy-hy/2,feet+oy+hy/2
  z0,z1=pz+oz-wz/2,pz+oz+wz/2
  verts=((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))
  for face_no,ids in enumerate(faces_idx):
   face=project_face([verts[i] for i in ids])
   if not face: continue
   shade=(.72,.72,.82,.82,1.0,.58)[face_no]
   shaded=tuple(max(0,min(255,int(v*shade))) for v in col)
   rendered.append((face[0],face[1],shaded))
 rendered.sort(key=lambda item:item[0],reverse=True)
 for _,pts,col in rendered:
  pygame.draw.polygon(screen,tone(col,LIGHT,0),pts)
  pygame.draw.polygon(screen,(18,18,22),pts,2 if len(pts)>=4 else 1)

def draw_weather():
 if weather=='clear':return
 rng=random.Random(int(pygame.time.get_ticks()/80))
 for _ in range((35 if graphics_quality=='low' else 75) if weather=='storm' else (18 if graphics_quality=='low' else 42)):
  x,y=rng.randrange(W),rng.randrange(H)
  if weather=='snow':pygame.draw.circle(screen,(245,250,255),(x,y),2)
  else:pygame.draw.line(screen,(130,180,235),(x,y),(x-4,y+14),2)

_TEXT={}
def label(s,pos,color=(255,255,255),center=False):
 key=(str(s),color);surf=_TEXT.get(key)
 if surf is None:
  if len(_TEXT)>500:_TEXT.clear()
  surf=_TEXT[key]=SMALL.render(key[0],True,color)
 screen.blit(surf,surf.get_rect(center=pos) if center else pos)

# ----- Gameplay updates -----
def move_player(f):
 global px,py,pz,vy
 keys=pygame.key.get_pressed()
 mx=my=0.0

 # Клавиатура и экранный джойстик работают одновременно.
 if keys[pygame.K_w] or keys[pygame.K_UP]: my += 1
 if keys[pygame.K_s] or keys[pygame.K_DOWN]: my -= 1
 if keys[pygame.K_a] or keys[pygame.K_LEFT]: mx -= 1
 if keys[pygame.K_d] or keys[pygame.K_RIGHT]: mx += 1
 mx += joy[0]
 my += joy[1]

 # Нормализация не позволяет двигаться по диагонали быстрее.
 length=math.hypot(mx,my)
 if length>1:
  mx/=length
  my/=length

 sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] or 'sprint' in held
 speed=.12*f*(1.65 if sprinting else 1.0)
 dx=(math.sin(yaw)*my+math.cos(yaw)*mx)*speed
 dz=(math.cos(yaw)*my-math.sin(yaw)*mx)*speed

 # Плавная анимация рук и ног при ходьбе и беге.
 global player_walk_phase,player_swing,player_moving
 player_moving=math.hypot(mx,my)>.05
 if player_moving:
  player_walk_phase += f*(.22 if not sprinting else .34)
  player_swing=math.sin(player_walk_phase)
 else:
  player_swing *= .75
  if abs(player_swing)<.01: player_swing=0.0

 feet=py-1.6
 grounded=not free(px,feet-.06,pz)

 # Проверяем землю по высоте поверхности, а не по наличию блока
 # внутри хитбокса: это не даёт персонажу «проваливаться» и
 # позволяет плавно ходить по неровной местности.
 grounded=not free(px,feet-.06,pz)
 # Раздельная проверка осей помогает обходить углы блоков.
 for ax,az in ((dx,0),(0,dz)):
  if abs(ax)+abs(az)<1e-8:
   continue
  nx=max(1.0,min(94.0,px+ax))
  nz=max(1.0,min(94.0,pz+az))
  candidate_feet=feet
  # Ступенька в один блок: проверяем весь хитбокс, а не только центр.
  if grounded and not creative_mode and not free(nx,feet,nz):
   candidate_feet=math.floor(feet+.02)+1
  if free(nx,candidate_feet,nz):
   px,pz=nx,nz
   if grounded and not creative_mode:
    feet=candidate_feet

 if creative_mode:
  if keys[pygame.K_SPACE] or 'jump' in held: feet += .16*f
  if keys[pygame.K_LCTRL] or 'down' in held: feet -= .16*f
  vy=0
 else:
  grounded=not free(px,feet-.06,pz)
  if grounded and (keys[pygame.K_SPACE] or 'jump' in held):
   vy=.22
  vy=max(-.42,vy-.013*f)
  nf=feet+vy*f
  if free(px,nf,pz):
   feet=nf
  else:
   if vy<0:
    feet=float(math.floor(nf+.02)+1)
   vy=0

 py=feet+1.6
 global step_wait
 step_wait-=f
 if grounded and (dx or dz) and step_wait<=0:
  play('step')
  step_wait=14
 if feet<-8:
  respawn()

def respawn():
 global px,py,pz,health,hunger,vy
 if portal_dimension=='ether':travel()
 px,pz=8.,8.;py=ground(px,pz)+1.6;health=100;hunger=80;vy=0;notify('Ты возродился')

def update_mobs(dt):
 global health
 for m in mobs[:]:
  m['cool']=max(0,m['cool']-dt);dx,dz=px-m['x'],pz-m['z'];dist=math.hypot(dx,dz);kind=m['type']
  hostile=kind in ('zombie','skeleton','creeper','enderman','dragon','golem')
  # Фаза обновляется и во время преследования, и во время блуждания.
  m['phase'] += dt*(5.0 if dist>.3 else 1.5)
  if hostile and dist< (20 if kind=='dragon' else 11) and dist>.3:
   sp={'dragon':.035,'golem':.022,'enderman':.06,'creeper':.055,'zombie':.035,'skeleton':.025}[kind]
   nx=m['x']+dx/dist*sp*dt*40;nz=m['z']+dz/dist*sp*dt*40
   if 1<nx<94 and 1<nz<94:m['x'],m['z']=nx,nz;m['y']=ground(nx,nz)
  elif kind=='tamed_wolf' and dist>2 and dist>0:
   m['x']+=dx/dist*.06*dt*40;m['z']+=dz/dist*.06*dt*40
  elif kind=='villager':
   # Smart residents: escape monsters, work at the farm by day and sleep at home.
   m.setdefault('home',[43.,43.]);m.setdefault('work',m['home'])
   m.setdefault('role','житель');m.setdefault('state','гуляет');m.setdefault('think',0.)
   m['think']-=dt
   threats=[q for q in mobs if q is not m and q.get('type') in
            ('zombie','skeleton','creeper','enderman','dragon') and
            math.hypot(q['x']-m['x'],q['z']-m['z'])<9]
   if threats:
    threat=min(threats,key=lambda q:math.hypot(q['x']-m['x'],q['z']-m['z']))
    ax,az=m['x']-threat['x'],m['z']-threat['z']
    length=max(.01,math.hypot(ax,az))
    tx,tz=m['x']+ax/length*7,m['z']+az/length*7
    m['state']='убегает от монстра';speed=.075
   else:
    night=math.sin((day%150)/150*math.tau-math.pi/2)<-.15
    home=m.get('home',[43.,43.]);work=m.get('work',home)
    if night:
     tx,tz=home;m['state']='спит дома';speed=.035
    elif m.get('role')=='фермер':
     tx,tz=work;m['state']='работает на ферме';speed=.025
    elif m['think']<=0:
     tx=home[0]+random.uniform(-5,5);tz=home[1]+random.uniform(-5,5)
     m['wander']=[tx,tz];m['think']=random.uniform(3,7)
     m['state']='гуляет';speed=.018
    else:
     tx,tz=m.get('wander',home);speed=.018
   vx,vz=tx-m['x'],tz-m['z'];length=max(.01,math.hypot(vx,vz))
   if length>.35:
    m['x']+=vx/length*speed*dt*40
    m['z']+=vz/length*speed*dt*40
   # Farmers gradually restore harvested crops in their assigned field.
   if m.get('role')=='фермер' and not threats and not night and random.random()<dt*.025:
    fx,fz=map(int,m.get('work',[43,50]))
    for ox in range(-2,3):
     for oz in range(-1,2):
      fy=ground(fx+ox,fz+oz)
      if world.get((fx+ox,fy,fz+oz))=='farmland':
       world[fx+ox,fy,fz+oz]='wheat'
       break
     else:
      continue
     break
  else:
   m['x']+=math.cos(m['phase'])*.006*dt*40;m['z']+=math.sin(m['phase'])*.006*dt*40
  m['x']=max(1,min(94,m['x']));m['z']=max(1,min(94,m['z']));m['y']=ground(m['x'],m['z'])
  if hostile and dist<1.5 and m['cool']<=0 and not creative_mode:
   # Броня снимает 40% урона, щит ещё 25%.
   guard=(.6 if inv['armor'] else 1)*(.75 if inv['shield'] else 1)
   if kind=='creeper' and dist<2.3:m['hp']=0;health=max(0,health-24*guard)
   else:health=max(0,health-({'dragon':20,'golem':16,'enderman':12,'zombie':8,'skeleton':6,'creeper':10}[kind])*guard)
   m['cool']=1.4
   if not creative_mode and health<=0:respawn();return
  if m['hp']<=0 and m in mobs:mobs.remove(m)

grow_timer=0.
def update_world(dt):
 global grow_timer
 grow_timer+=dt
 if grow_timer>=2:
  grow_timer=0.
  # Росток созревает в среднем около 30 секунд.
  for p in [p for p,b in world.items() if b=='sprout']:
   if random.random()<2/30:world[p]='wheat'
 global day,weather,weather_timer,hunger,health,fish_cooldown
 day+=dt;weather_timer+=dt;fish_cooldown=max(0,fish_cooldown-dt)
 if weather_timer>45:weather_timer=0;weather=random.choice(['clear','clear','rain','snow','storm'])
 if not creative_mode: hunger=max(0,hunger-dt*.22)
 if not creative_mode and hunger<=0:health=max(0,health-dt*2)
 elif not creative_mode and hunger>75:health=min(100,health+dt*.7)
 if not creative_mode and health<=0:respawn()
 if portal_dimension=='overworld' and math.sin((day%150)/150*math.tau-math.pi/2)<-.15 and random.random()<dt*.05 and len([m for m in mobs if m['type'] in ('zombie','skeleton')])<12:
  a=random.random()*math.tau;spawn(random.choice(['zombie','skeleton','creeper']),px+math.cos(a)*10,pz+math.sin(a)*10)


_MAP=None;_MAP_TIME=0
def draw_minimap():
 global _MAP,_MAP_TIME
 if not show_minimap: return
 if _MAP and pygame.time.get_ticks()-_MAP_TIME<500:
  screen.blit(_MAP,(12,82));return
 size_map=150 if graphics_quality!='low' else 105
 x0=12; y0=82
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
 pygame.draw.rect(panel,(220,230,235),(0,0,size_map,size_map),2)
 _MAP,_MAP_TIME=panel,pygame.time.get_ticks()
 screen.blit(panel,(x0,y0))

def cycle_graphics():
 global graphics_quality
 graphics_quality={'low':'medium','medium':'high','high':'low'}[graphics_quality]
 notify('Графика: '+graphics_quality.upper())

# ----- Touch UI -----
size=max(48,int(min(W,H)*.075));bw=int(size*1.45);bh=int(size*.82);gap=7
def rect_at(col,row):return pygame.Rect(W-12-(3-col)*(bw+gap),H-12-(row+1)*(bh+gap),bw,bh)
buttons={'attack':rect_at(0,0),'jump':rect_at(1,0),'sprint':rect_at(2,0),'mine':rect_at(0,1),'place':rect_at(1,1),'use':rect_at(2,1),'eat':rect_at(0,2),'fish':rect_at(1,2),'craft':rect_at(2,2),'view':rect_at(0,3),'bag':rect_at(1,3),'map':pygame.Rect(W-120, H//2-96, 108, 42),'mode':pygame.Rect(W-120, H//2-48, 108, 42),'gfx':pygame.Rect(W-120, H//2, 108, 42)}
BUTTON_LABEL={'attack':'УДАР','jump':'ПРЫЖОК','sprint':'БЕГ','mine':'КОПАТЬ','place':'СТАВИТЬ','use':'ИСПОЛЬЗ.','eat':'ЕСТЬ','fish':'РЫБАЛКА','craft':'КРАФТ','view':'ВИД','bag':'СУМКА','map':'КАРТА','mode':'РЕЖИМ','gfx':'ГРАФИКА'}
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
 elif name=='bag':screen_mode='inv'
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
 global screen_mode,selected,page,craft_category
 if screen_mode!='game':
  if screen_mode=='menu':
   if menu_items[0].collidepoint(pos):screen_mode='game'
   elif menu_items[1].collidepoint(pos):reset_world();screen_mode='game'
   elif menu_items[2].collidepoint(pos):return 'quit'
  elif screen_mode=='craft':
   for category,r in craft_tab_rects:
    if r.collidepoint(pos):craft_category=category;return 'ui'
   for item,r in craft_rects:
    if r.collidepoint(pos):craft(item);return 'ui'
   if close_rect.collidepoint(pos):screen_mode='game'
  elif screen_mode in ('inv','trade','chest'):
   if close_rect.collidepoint(pos):screen_mode='game'
   else:
    for r,action in panel_rects:
     if r.collidepoint(pos):action();break
  return 'ui'
 if menu_rect.collidepoint(pos):screen_mode='menu';save_game();return 'ui'
 slot=max(38,min(54,int(H*.065)));gap=5;bar_w=8*slot+7*gap;total=bar_w+52;x0=(W-total)//2;hot_y=H-76
 if pygame.Rect(x0+bar_w+8,hot_y,42,slot).collidepoint(pos):
  page=(page+1)%PAGES;return 'ui'
 for i,item in enumerate(HOTBAR[page*8:page*8+8]):
  hot=pygame.Rect(x0+i*(slot+gap),hot_y,slot,slot)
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
craft_rects=[];craft_tab_rects=[];close_rect=pygame.Rect(W//2-85,H-75,170,48);screen_mode='menu';third_person=True
def reset_world():
 global world,inv,mobs,px,py,pz,health,hunger,day,xp,level,weather,portal_dimension,chest_storage,achievements,creative_mode,graphics_quality,show_minimap
 global other_world,other_mobs
 other_world={};other_mobs=[]
 world,inv,mobs=copy.deepcopy(initial);px,pz=8.,8.;py=ground(px,pz)+1.6;health=hunger=100.;day=37.5;xp=0;level=1;weather='clear';portal_dimension='overworld';chest_storage={};achievements=set();creative_mode=False;graphics_quality='high';show_minimap=True
 if os.path.exists(SAVE):
  try:os.replace(SAVE,SAVE+'.old')
  except OSError:pass
 notify('Создан новый мир')

def draw_pixel_heart(x, y, filled=True, scale=1):
 # Маленькое пиксельное сердечко в стиле Minecraft
 c=(224,48,55) if filled else (65,65,70)
 pts=[(x+2*scale,y),(x+5*scale,y),(x+7*scale,y+2*scale),(x+9*scale,y),
      (x+12*scale,y),(x+14*scale,y+2*scale),(x+14*scale,y+6*scale),
      (x+8*scale,y+12*scale),(x+7*scale,y+12*scale),(x+1*scale,y+6*scale),
      (x+1*scale,y+2*scale)]
 pygame.draw.polygon(screen,c,pts)
 pygame.draw.polygon(screen,(25,25,28),pts,1)
 if filled: pygame.draw.rect(screen,(255,125,125),(x+3*scale,y+2*scale,2*scale,2*scale))

def draw_food_icon(x,y,filled=True,scale=1):
 c=(194,112,48) if filled else (65,65,70)
 pygame.draw.ellipse(screen,(25,25,28),(x,y,13*scale,12*scale))
 pygame.draw.ellipse(screen,c,(x+1*scale,y+1*scale,11*scale,10*scale))
 pygame.draw.line(screen,(230,190,115),(x+3*scale,y+3*scale),(x+8*scale,y+8*scale),max(1,scale))

def draw_ui():
 # Minecraft-inspired HUD: compact status, hearts, hunger, XP and hotbar.
 scale=max(1,int(min(W,H)/650))
 # Верхняя информационная плашка
 top=pygame.Rect(12,12, min(330,W//3),78)
 pygame.draw.rect(screen,(18,22,27),(top.x+3,top.y+4,top.w,top.h),border_radius=8)
 pygame.draw.rect(screen,(48,54,60),top,border_radius=8)
 pygame.draw.rect(screen,(105,116,122),top,2,border_radius=8)
 label('MINICRAFT 3D',(top.x+14,top.y+7),(245,245,245))
 label(('ТВОРЧЕСТВО' if creative_mode else 'ВЫЖИВАНИЕ')+'  •  '+('ЭФИР' if portal_dimension=='ether' else 'МИР'),(top.x+14,top.y+31),(180,215,225))
 label(f'УРОВЕНЬ {level}',(top.x+14,top.y+54),(255,220,105))
 # День/ночь и погода справа
 phase=(day%150)/150
 is_night=math.sin(phase*math.tau-math.pi/2)<-.15
 label('☾ НОЧЬ' if is_night else '☀ ДЕНЬ',(W-115,14),(255,235,150),True)
 label('ПОГОДА: '+weather.upper(),(W-115,40),(220,230,240),True)
 biome='ОКЕАН' if px<22 and pz<22 else 'ПУСТЫНЯ' if px>68 else 'СНЕГ' if pz>70 else 'ДЖУНГЛИ' if px<28 and pz>28 else 'РАВНИНЫ'
 label('БИОМ: '+('ЭФИР' if portal_dimension=='ether' else biome),(W-115,65),(180,220,190),True)

 # Нижняя центральная панель: полоска опыта над хотбаром
 slot= max(38,min(54,int(H*.065)))
 gap=5
 count=8
 total=count*slot+(count-1)*gap+52
 x0=(W-total)//2
 bar_y=H-102
 bar_w=count*slot+(count-1)*gap
 pygame.draw.rect(screen,(22,25,29),(x0,bar_y,bar_w,10),border_radius=3)
 pygame.draw.rect(screen,(8,10,12),(x0,bar_y,bar_w,10),1,border_radius=3)
 progress=max(0,min(1,xp/max(1,level*20)))
 if progress>0: pygame.draw.rect(screen,(105,220,65),(x0+2,bar_y+2,int((bar_w-4)*progress),6),border_radius=2)
 label(str(level),(W//2,bar_y-17),(235,245,180),True)

 # Полоски здоровья и голода в две группы
 icon_scale=max(1,scale)
 hud_y=H-133
 for i in range(10):
  draw_pixel_heart(x0+i*17*icon_scale,hud_y,health>=(i+1)*10,icon_scale)
  draw_food_icon(x0+bar_w-10*17*icon_scale+i*17*icon_scale,hud_y, hunger>=(i+1)*10,icon_scale)
 # Небольшие подписи для доступности
 label('ЗДОРОВЬЕ',(x0,hud_y-17),(245,190,190))
 label('ГОЛОД',(x0+bar_w-90,hud_y-17),(245,210,150))

 # Хотбар с 8 ячейками и кнопкой переключения страницы
 hot_y=H-76
 more=pygame.Rect(x0+bar_w+8,hot_y,42,slot)
 pygame.draw.rect(screen,(38,43,48),more,border_radius=5)
 pygame.draw.rect(screen,(120,130,135),more,2,border_radius=5)
 label(f'{page+1}/{PAGES}',more.center,(235,235,235),True)
 for i,item in enumerate(HOTBAR[page*8:page*8+8]):
  r=pygame.Rect(x0+i*(slot+gap),hot_y,slot,slot)
  pygame.draw.rect(screen,(25,28,32),r,border_radius=5)
  pygame.draw.rect(screen,(95,101,106),r,2,border_radius=5)
  inner=r.inflate(-max(12,slot//2),-max(12,slot//2))
  pygame.draw.rect(screen,COLORS.get(item,(180,180,180)),inner,border_radius=3)
  pygame.draw.rect(screen,(20,20,20),inner,1,border_radius=3)
  amount=str(inv.get(item,0))
  if inv.get(item,0)>0: label(amount,(r.right-4,r.bottom-4),(255,255,255),True)
  if item==selected:
   pygame.draw.rect(screen,(255,220,65),r.inflate(5,5),3,border_radius=5)
   pygame.draw.rect(screen,(255,255,210),r.inflate(-4,-4),1,border_radius=4)
 # Управление на экране (оставлено для мобильных устройств)
 for name,r in buttons.items():
  pygame.draw.rect(screen,(65,100,125) if name not in held else (110,160,180),r,border_radius=10)
  pygame.draw.rect(screen,(170,195,205),r,1,border_radius=10)
  label(BUTTON_LABEL[name],r.center,center=True)
 pygame.draw.circle(screen,(210,220,230),joy_center,joy_radius,3)
 pygame.draw.circle(screen,(105,140,165),(int(joy_center[0]+joy[0]*joy_radius),int(joy_center[1]-joy[1]*joy_radius)),int(joy_radius*.4))
 pygame.draw.rect(screen,(35,50,65),menu_rect,border_radius=7)
 pygame.draw.rect(screen,(160,180,190),menu_rect,1,border_radius=7)
 label('МЕНЮ',menu_rect.center,center=True)
 draw_minimap()
 if pygame.time.get_ticks()<message_until:
  msg=FONT.render(message,True,(255,255,180))
  bg=msg.get_rect(center=(W//2,H//2+90)).inflate(22,12)
  pygame.draw.rect(screen,(20,25,30),bg,border_radius=7)
  pygame.draw.rect(screen,(170,155,90),bg,1,border_radius=7)
  screen.blit(msg,msg.get_rect(center=bg.center))

def draw_menu():
 shade=pygame.Surface((W,H),pygame.SRCALPHA);shade.fill((0,0,0,185));screen.blit(shade,(0,0))
 title=FONT.render('MINICRAFT 3D — ULTIMATE',True,(255,255,255));screen.blit(title,title.get_rect(center=(W//2,H//2-145)))
 for r,s in zip(menu_items,['ПРОДОЛЖИТЬ','НОВЫЙ МИР','ВЫХОД']):pygame.draw.rect(screen,(55,110,85),r,border_radius=10);label(s,r.center,center=True)

def draw_craft():
 shade=pygame.Surface((W,H),pygame.SRCALPHA);shade.fill((0,0,0,205));screen.blit(shade,(0,0))
 label('МАСТЕРСКАЯ — СОЗДАНИЕ ПРЕДМЕТОВ',(W//2,22),center=True)
 craft_rects.clear();craft_tab_rects.clear()
 tab_gap=5;tab_w=min(105,(W-24-(len(CRAFT_CATEGORIES)-1)*tab_gap)//len(CRAFT_CATEGORIES))
 tabs_y=43;total=tab_w*len(CRAFT_CATEGORIES)+tab_gap*(len(CRAFT_CATEGORIES)-1)
 for i,category in enumerate(CRAFT_CATEGORIES):
  r=pygame.Rect((W-total)//2+i*(tab_w+tab_gap),tabs_y,tab_w,32)
  craft_tab_rects.append((category,r))
  pygame.draw.rect(screen,(70,135,85) if category==craft_category else (48,65,78),r,border_radius=6)
  label(category,r.center,center=True)
 available=[(item,data) for item,data in RECIPES.items() if craft_category=='Все' or data[2]==craft_category]
 cols=2;top=84;bottom=H-92
 step=max(34,min(53,(bottom-top)//max(1,math.ceil(len(available)/cols))))
 width=min(390,(W-48)//2-6);height=step-5
 for i,(item,(ingredients,out,category)) in enumerate(available):
  col=i%cols;row=i//cols;x=W//2-width-5+col*(width+10)
  r=pygame.Rect(x,top+row*step,width,height);craft_rects.append((item,r))
  ready=creative_mode or all(inv.get(src,0)>=need for src,need in ingredients.items())
  pygame.draw.rect(screen,(49,112,72) if ready else (76,57,58),r,border_radius=7)
  pygame.draw.rect(screen,(135,175,145) if ready else (125,100,100),r,1,border_radius=7)
  label(f'{NAMES[item]}  x{out}',(r.x+10,r.y+5))
  cost=' + '.join(f'{NAMES[src]} {inv.get(src,0)}/{need}' for src,need in ingredients.items())
  cost_s=SMALL.render(cost,True,(210,220,215) if ready else (230,175,175))
  screen.blit(cost_s,(r.x+10,r.y+height-cost_s.get_height()-3))
 pygame.draw.rect(screen,(60,85,105),close_rect,border_radius=8)
 label('ЗАКРЫТЬ',close_rect.center,center=True)

# ----- Main loop -----
show_splash()
running=True
while running:
 dt=min(clock.tick(30 if ANDROID else {'low':30,'medium':40,'high':50}[graphics_quality])/1000,.05);f=dt*40
 for e in pygame.event.get():
  if e.type==pygame.QUIT:running=False
  elif e.type==getattr(pygame,'APP_WILLENTERBACKGROUND',-1):
   save_game();held.clear();finger_map.clear();joy[:]=[0.,0.];screen_mode='menu'
  elif e.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP,pygame.MOUSEMOTION) and getattr(e,'touch',False):continue
  elif e.type==pygame.KEYDOWN:
   if e.key==pygame.K_ESCAPE:screen_mode='menu' if screen_mode=='game' else 'game'
   elif screen_mode!='game':pass
   elif e.key==pygame.K_SPACE:held.add('jump')
   elif e.key==pygame.K_e:interact()
   elif e.key==pygame.K_i:screen_mode='inv'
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
 camera();light=sky();draw_mobs(draw_world());draw_target();draw_weather()
 draw_player()
 if screen_mode=='game':draw_crosshair()
 draw_ui()
 if screen_mode=='menu':draw_menu()
 elif screen_mode=='craft':draw_craft()
 elif screen_mode!='game':draw_panel()
 pygame.display.flip()
 if pygame.time.get_ticks()-last_save>120000:save_game();last_save=pygame.time.get_ticks()
save_game();pygame.quit()
