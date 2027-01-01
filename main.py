# Положите рядом с minicraft_3d_village_updated.py и запустите.
import os
HERE=os.path.dirname(os.path.abspath(__file__))
s=open(os.path.join(HERE,'minicraft_3d_village_updated.py'),encoding='utf-8-sig').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(a,s.count(a)); s=s.replace(a,b)
def block(start,end,new):
    global s
    i=s.index(start);j=s.index(end,i); s=s[:i]+new+s[j:]

rep('Run: python minicraft_3d_full_update.py\n','''Run: python minicraft_3d_village_fixed.py

Клавиши: WASD/стрелки, Пробел — прыжок, Shift — бег, мышь — обзор,
Q — копать, R или правая кнопка — ставить, X — удар, E — использовать,
T — есть, F — рыбалка, B — крафт, I — сумка, 1-8 и колесо — хотбар,
V — вид, M — карта, G — графика, C — творческий режим, Esc — меню.
''')

# новые блоки и предметы
rep("'bread':(205,165,85)\n}","'bread':(205,165,85),'door':(160,105,55),'sprout':(120,190,60)\n}")
rep("PASSABLE={'water','portal','wheat','torch'}","PASSABLE={'water','portal','wheat','torch','door','sprout'}")
rep("'bread','sand']","'bread','sand','leaves','ice','coral']")
rep("'sand':'Песок'}","'sand':'Песок','leaves':'Листва','ice':'Лёд','coral':'Коралл'}")
rep("HOTBAR=[i for i in ITEMS if i in COLORS]","HOTBAR=[i for i in ITEMS if i in COLORS and i!='wheat']")

# дома: пол вровень с дверью
rep("world[wx,floor_y,wz]='planks'\n        # Flat","world[wx,floor_y-1,wz]='planks'\n        # Flat")
# замок: вход во внутреннюю башню
rep("                for yy in range(floor_y,floor_y+5):\n                    world[wx,yy,wz]='stone'\n            elif 5<=dx<=11 and 5<=dz<=11:\n                world[wx,floor_y,wz]='planks'",
"""                for yy in range(floor_y,floor_y+5):
                    if dx==8 and dz==5 and yy<floor_y+2: continue
                    world[wx,yy,wz]='stone'
            elif 5<=dx<=11 and 5<=dz<=11:
                world[wx,floor_y-1,wz]='planks'""")
# поле больше не залезает в дом
rep("wx,wz=x+4+dx,z+8+dz","wx,wz=x+8+dx,z+9+dz")
rep("world[wx,hy,wz]='wheat' if (dx+dz)%2==0 else 'farmland'","if (dx+dz)%2==0: world[wx,hy,wz]='wheat'")
rep("'work':[center_x+6,center_z+9],","'work':[center_x+8,center_z+8],")
rep(" m['work']=[hx+1,hz+7]"," if m['work']==[m['x'],m['z']]:m['work']=[hx+1,hz+7]")

# опора под ногами с учётом крыш и деревьев
rep("def ground(x,z):return top_y(math.floor(x),math.floor(z))+1\n",'''def ground(x,z):return top_y(math.floor(x),math.floor(z))+1
def floor_at(x,z,feet):
 """Ближайшая опора под ногами (не крыша над головой)."""
 bx,bz=math.floor(x),math.floor(z)
 for by in range(min(31,math.floor(feet+1.05)-1),-1,-1):
  if solid(bx,by,bz):return by+1
 return 0
def mob_move(m,nx,nz):
 fy=floor_at(nx,nz,m['y'])
 if solid(math.floor(nx),fy,math.floor(nz)):return False
 m['x'],m['z'],m['y']=nx,nz,fy
 return True
def hurt(amount):
 global health
 if inv['armor']:amount*=.6
 if inv['shield']:amount*=.8
 health=max(0,health-amount)
''')

# копание и инструменты
rep("drop='seeds' if b=='wheat' else 'dirt' if b in ('grass','farmland') else b\n if drop in inv:inv[drop]+=1",
"""drop='seeds' if b=='sprout' else 'dirt' if b in ('grass','farmland') else b
 bonus=(b in ('coal','iron','gold','diamond','stone') and inv['pickaxe']) or (b=='wood' and inv['axe']) or (b in ('dirt','grass','sand','snow') and inv['shovel'])
 if drop in inv:inv[drop]+=2 if bonus and not creative_mode else 1
 if b=='wheat':inv['seeds']+=1""")

# использование: сначала блок, потом житель/волк
block("def interact():","# ----- 3D projection",'''def interact():
 global screen_mode,open_chest
 target,_=ray_target(5)
 b=world.get(target) if target else None
 above=(target[0],target[1]+1,target[2]) if target else None
 if b=='portal':travel();return
 if b=='chest':
  open_chest=chest_key(target);box=chest_storage.setdefault(open_chest,{})
  for k,v in chest_storage.pop('old',{}).items():box[k]=box.get(k,0)+v
  screen_mode='chest';return
 if b=='wheat':inv['wheat']+=1;inv['seeds']+=1;del world[target];play('mine');return
 near=[m for m in mobs if math.hypot(m['x']-px,m['z']-pz)<3.2]
 if any(m['type']=='villager' for m in near):screen_mode='trade';return
 for m in near:
  if m['type']=='wolf' and inv['meat']>0:
   inv['meat']-=1;m['type']='tamed_wolf';play('ok');notify('Волк приручён!');return
 if b=='farmland' and above not in world and inv['seeds']>0:
  inv['seeds']-=1;world[above]='sprout';sprouts.add(above);notify('Семена посажены')
 elif b in ('dirt','grass') and above not in world and inv['seeds']>0:world[target]='farmland';notify('Грядка готова')
 else:notify('Нечего использовать')

def grow_crops(dt):
 for p in list(sprouts):
  if world.get(p)!='sprout':sprouts.discard(p)
  elif random.random()<dt/30:world[p]='wheat';sprouts.discard(p)

def find_sprouts():
 sprouts.clear();sprouts.update(p for p,b in world.items() if b=='sprout')

''')
rep("# ----- Mobs -----\nmobs=[]","# ----- Mobs -----\nsprouts=set()\nmobs=[]")
rep("load_game()\n\n# ----- Collision","load_game()\nfind_sprouts()\n\n# ----- Collision")
rep(" world,other_world=other_world,world;mobs,other_mobs=other_mobs,mobs\n"," world,other_world=other_world,world;mobs,other_mobs=other_mobs,mobs\n find_sprouts()\n")
rep("world,inv,mobs=copy.deepcopy(initial);","world,inv,mobs=copy.deepcopy(initial);find_sprouts();held.clear();")
# сохранение без ключа mobs не должно стирать мобов
rep("mobs=[m for m in d.get('mobs',[])","mobs=[m for m in d.get('mobs',mobs)")

# туман и ночное освещение
rep("def sky():\n phase","def sky():\n global ambient,sky_col\n phase")
rep(" if portal_dimension=='ether':screen.fill((55,25,85))\n",""" sky_col=(55,25,85) if portal_dimension=='ether' else (int(13+105*light),int(20+165*light),int(45+200*light))
 ambient=1.0 if portal_dimension=='ether' else .45+.55*light
 screen.fill(sky_col)
""")
rep("     shade=.66+ny*.23\n","     shade=(.66+ny*.23)*ambient\n")
rep("     faces.append((face[0],face[1],col))","""     fog=max(0,min(.85,(face[0]-r*.6)/(r*.5)))
     col=tuple(int(c+(k-c)*fog) for c,k in zip(col,sky_col))
     faces.append((face[0],face[1],col))""")

# модели поворачиваются и сортируются вместе с миром
rep("def draw_mobs(world_faces):",'''FACES_IDX=((0,1,2,3),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,2,6,7),(0,1,5,4))
def add_boxes(out,x,y,z,heading,parts):
 s,c=math.sin(heading),math.cos(heading)
 for ox,oy,oz,wx,hy,wz,col in parts:
  verts=[(x+(ox+i*wx/2)*c+(oz+k*wz/2)*s, y+oy+j*hy/2, z-(ox+i*wx/2)*s+(oz+k*wz/2)*c)
         for i,j,k in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
  for ids,shade in zip(FACES_IDX,(.72,.72,.82,.82,1.0,.58)):
   face=project_face([verts[i] for i in ids])
   if face:out.append((face[0],face[1],tuple(min(255,int(v*shade*ambient)) for v in col)))

def draw_mobs(world_faces):''')
block(" # Каждая деталь — отдельный прямоугольный блок"," for m in sorted(mobs"," rendered=list(world_faces)\n")
block("  # Проецируем все грани блоков; дальние","  # Полоска здоровья над","  add_boxes(rendered,x,y,z,m.get('dir',0.0),parts)\n")
rep(" rendered.sort(key=lambda item:item[0],reverse=True)\n for _,pts,col in rendered:\n  pygame.draw.polygon(screen,col,pts)\n  pygame.draw.polygon(screen,(25,25,25),pts,1)",
""" if third_person:draw_player(rendered)
 rendered.sort(key=lambda item:item[0],reverse=True)
 for _,pts,col in rendered:
  pygame.draw.polygon(screen,col,pts)
  pygame.draw.polygon(screen,(25,25,25),pts,1)""")
rep('def draw_player():','def draw_player(rendered):')
rep(' if not third_person:\n  return\n feet',' feet')
block(" faces_idx=((0,1,2,3),(4,5,6,7),(0,4,7,3),\n            (1,2,6,5),(3,2,6,7),(0,1,5,4))\n rendered=[]\n for ox","def draw_weather():"," add_boxes(rendered,px,feet,pz,yaw,parts)\n\n")
rep(" draw_player()\n draw_ui()"," draw_ui()")
rep(" if weather=='clear':return"," if weather=='clear' or portal_dimension=='ether':return")

# движение игрока
block(" feet=py-1.6\n grounded=not free","def respawn():",''' feet=py-1.6
 if not free(px,feet,pz):feet=math.floor(feet)+1  # выталкиваем из блока
 grounded=vy<=0 and not free(px,feet-.06,pz)
 for ax,az in ((dx,0),(0,dz)):
  if abs(ax)+abs(az)<1e-8:continue
  nx=max(1.0,min(94.0,px+ax));nz=max(1.0,min(94.0,pz+az))
  if free(nx,feet,nz):px,pz=nx,nz
  elif grounded:
   step=math.floor(feet+.02)+1  # автоподъём на один блок
   if free(px,step,pz) and free(nx,step,nz):px,pz,feet=nx,nz,step

 jump=keys[pygame.K_SPACE] or 'jump' in held
 if creative_mode:
  dy=(.16*f if jump else 0)-(.16*f if keys[pygame.K_LCTRL] or 'down' in held else 0)
  if dy and free(px,feet+dy,pz):feet+=dy
  vy=0
 else:
  if grounded and jump:vy=.22
  vy=max(-.42,vy-.013*f)
  nf=feet+vy*f
  if free(px,nf,pz):feet=nf
  else:
   if vy<0:feet=float(math.floor(nf+.02)+1)
   vy=0

 py=feet+1.6
 global step_wait
 step_wait-=f
 if grounded and (dx or dz) and step_wait<=0:
  play('step')
  step_wait=14
 if feet<-8:respawn()

''')

# мобы не залезают на крыши и сквозь стены
rep("  m['cool']=max(0,m['cool']-dt);","  ox0,oz0=m['x'],m['z'];m['cool']=max(0,m['cool']-dt);")
rep("if 1<nx<94 and 1<nz<94:m['x'],m['z']=nx,nz;m['y']=ground(nx,nz)","if 1<nx<94 and 1<nz<94:mob_move(m,nx,nz)")
rep("   m['x']+=dx/dist*.06*dt*40;m['z']+=dz/dist*.06*dt*40\n","   mob_move(m,m['x']+dx/dist*.06*dt*40,m['z']+dz/dist*.06*dt*40)\n")
rep("    m['x']+=vx/length*speed*dt*40\n    m['z']+=vz/length*speed*dt*40\n","    if not mob_move(m,m['x']+vx/length*speed*dt*40,m['z']+vz/length*speed*dt*40):m['think']=0\n")
rep("      fy=ground(fx+ox,fz+oz)\n      if world.get((fx+ox,fy,fz+oz))=='farmland':\n       world[fx+ox,fy,fz+oz]='wheat'\n",
"""      fy=ground(fx+ox,fz+oz)
      if world.get((fx+ox,fy-1,fz+oz))=='farmland' and (fx+ox,fy,fz+oz) not in world:
       world[fx+ox,fy,fz+oz]='sprout';sprouts.add((fx+ox,fy,fz+oz))
""")
rep("   m['x']+=math.cos(m['phase'])*.006*dt*40;m['z']+=math.sin(m['phase'])*.006*dt*40\n","   mob_move(m,m['x']+math.cos(m['phase'])*.006*dt*40,m['z']+math.sin(m['phase'])*.006*dt*40)\n")
rep("  m['x']=max(1,min(94,m['x']));m['z']=max(1,min(94,m['z']));m['y']=ground(m['x'],m['z'])\n",
"""  m['x']=max(1,min(94,m['x']));m['z']=max(1,min(94,m['z']));m['y']=floor_at(m['x'],m['z'],m['y'])
  if abs(m['x']-ox0)+abs(m['z']-oz0)>.001:m['dir']=math.atan2(m['x']-ox0,m['z']-oz0)
""")
rep("if hostile and dist<1.5 and","if hostile and dist<1.5 and abs(m['y']-(py-1.6))<2.5 and")
rep("m['hp']=0;health=max(0,health-24)","m['hp']=0;hurt(24)")
rep("else:health=max(0,health-({","else:hurt(({")
rep("'creeper':10}[kind]))","'creeper':10}[kind]))")
rep(" global day,weather,weather_timer,hunger,health,fish_cooldown\n"," global day,weather,weather_timer,hunger,health,fish_cooldown\n grow_crops(dt)\n")
rep("if m['type'] in ('zombie','skeleton')])<12","if m['type'] in ('zombie','skeleton','creeper')])<15")
rep("px+math.cos(a)*10,pz+math.sin(a)*10)","max(2,min(93,px+math.cos(a)*10)),max(2,min(93,pz+math.sin(a)*10)))")
rep("x0=12; y0=82","x0=12; y0=100")

# управление с клавиатуры и мыши, автосохранение при сворачивании
rep("  if e.type==pygame.QUIT:running=False\n","""  if e.type==pygame.QUIT:running=False
  elif e.type==getattr(pygame,'APP_WILLENTERBACKGROUND',-1):save_game()
  elif e.type==pygame.MOUSEWHEEL and screen_mode=='game':
   i=HOTBAR.index(selected) if selected in HOTBAR else 0
   selected=HOTBAR[(i-e.y)%len(HOTBAR)];page=HOTBAR.index(selected)//8
  elif e.type==pygame.MOUSEBUTTONDOWN and e.button==3 and not getattr(e,'touch',False) and screen_mode=='game':place()
""")
block("   elif e.key==pygame.K_1:","  elif e.type==pygame.KEYUP:","""   elif e.key==pygame.K_q:mine()
   elif e.key==pygame.K_r:place()
   elif e.key==pygame.K_x:attack()
   elif e.key==pygame.K_t:eat()
   elif e.key==pygame.K_b:screen_mode='craft'
   elif pygame.K_1<=e.key<=pygame.K_8:
    i=page*8+e.key-pygame.K_1
    if i<len(HOTBAR):selected=HOTBAR[i]
""")
compile(s,'minicraft_3d_village_fixed.py','exec')
open(os.path.join(HERE,'minicraft_3d_village_fixed.py'),'w',encoding='utf8').write(s)
print('Готово: minicraft_3d_village_fixed.py')
