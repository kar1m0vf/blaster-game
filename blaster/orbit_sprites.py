"""Render-only pixel patterns. The original sprite images and collision rects stay intact."""
from functools import lru_cache
from math import sin
import pygame

INK=(16,17,20)
SOOT=(32,33,40)
STEEL=(65,68,78)
IRON=(93,90,92)
BEVEL=(166,148,124)
BRONZE=(122,83,54)
HONEY=(237,178,99)
PEARL=(219,217,186)
ICE=(182,208,220)
JADE=(125,207,175)
EMBER=(245,122,86)
VIOLET=(162,127,177)
ACCENTS={"interceptor":ICE,"vanguard":JADE,"lancer":HONEY,"classic":ICE}

def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

class Paint:
    """Pixel blueprint with its own dimensions. Output never controls the physics rect."""
    def __init__(self, width, height):
        self.image=pygame.Surface((width,height),pygame.SRCALPHA)
    def poly(self, fill, points, lit=None, shade=None):
        pygame.draw.polygon(self.image,fill,points)
        if shade:pygame.draw.lines(self.image,shade,False,points[-2:]+points[:1])
        if lit:pygame.draw.lines(self.image,lit,False,points[:3])
    def line(self,c,coords,width=1):
        pygame.draw.lines(self.image,c,False,coords,width)
    def rect(self,c,xy,b=0):
        pygame.draw.rect(self.image,c,xy,b)
    def dot(self,c,x,y,r=1):
        pygame.draw.circle(self.image,c,(x,y),r)
    def ellipse(self,c,xy,b=0):
        pygame.draw.ellipse(self.image,c,xy,b)
    def panel(self,points,shadow=False,light=BEVEL,material=STEEL):
        self.poly(INK,points)
        self.poly(mix(material,INK,.31 if shadow else .03),points,light if not shadow else IRON,INK)
    def scaled(self,size):
        return self.image if self.image.get_size()==size else pygame.transform.scale(self.image,size)

def mirrored(points,center):
    return [(2*center-x,y) for x,y in points]

def exhaust(p,x,y,sweep,tint):
    p.ellipse((*tint,35),(x-7,y-5,15,17+sweep))
    p.poly(mix(tint,EMBER,.29),[(x-4,y),(x+3,y),(x+1,y+10+sweep),(x-2,y+6)])
    p.line(PEARL,[(x-1,y),(x,y+6+sweep)])
    p.rect(STEEL,(x-4,y-3,8,4))
    p.line(BEVEL,[(x-4,y-3),(x+2,y-3)])

@lru_cache(maxsize=96)
def ship_frame(style, frame, heat=0, size=(66,74)):
    p=Paint(66,74)
    color=ACCENTS.get(style,ICE)
    edge=mix(BEVEL,(233,164,95),heat*.12)
    prime=mix(BRONZE,HONEY,heat*.12)
    sweep=(0,2,5)[frame%3]
    if style=="vanguard":
        # Industrial tug: double load-bearing nacelles, flattened bow and wide recessed weapon bay.
        for side in (0,1):
            def hand(points):return mirrored(points,33) if side else points
            p.panel(hand([(6,18),(12,9),(22,9),(25,17),(24,57),(18,62),(6,59),(3,50)]),side,edge,IRON)
            p.panel(hand([(9,19),(15,13),(19,13),(20,30),(17,50),(8,54),(7,32)]),side,edge,STEEL)
            for y in (20,27,35,43):
                p.line(SOOT,hand([(7,y),(15,y+1),(19,y-1)]),2)
                p.line(IRON,hand([(7,y+2),(15,y+3)]))
            p.poly(prime,hand([(9,18),(13,15),(13,22),(9,25)]))
            p.line(color,hand([(9,44),(9,50)]),2)
            exhaust(p,48 if side else 18,60,sweep,(113,189,166))
        p.panel([(21,26),(26,15),(40,15),(46,26),(45,42),(38,56),(28,56),(21,43)],False,edge,(82,86,82))
        p.poly(SOOT,[(27,21),(39,21),(40,33),(33,41),(26,33)],color)
        p.line((161,188,173),[(28,24),(37,24),(37,28),(32,31)],2)
        # Centerline plasma gate and four pale bronze pips.
        p.panel([(26,16),(28,7),(38,7),(41,16),(36,22),(30,22)],False,edge,SOOT)
        p.line(color,[(29,13),(33,10),(37,13)],2)
        p.line(PEARL,[(29,15),(37,15)])
        for x in (26,30,36,40):p.rect(prime,(x,46,2,3))
    elif style=="lancer":
        # Long split metal spine, collar, two aft fins; almost no shoulder mass.
        exhaust(p,33,61,sweep,HONEY)
        for side in (0,1):
            def hand(points):return mirrored(points,33) if side else points
            p.panel(hand([(27,36),(24,28),(18,35),(11,58),(13,64),(24,56),(29,55)]),side,edge,BRONZE)
            p.poly(SOOT,hand([(22,39),(19,43),(15,57),(22,54),(27,48)]),STEEL)
            p.line(color,hand([(13,61),(22,56)]),2)
            p.rect(prime,((48 if side else 15),50,3,2))
        p.panel([(29,2),(36,2),(42,29),(42,50),(37,63),(29,63),(24,50),(24,30)],False,edge,IRON)
        p.poly(SOOT,[(31,8),(35,8),(37,29),(37,42),(33,49),(29,42),(29,29)],STEEL)
        p.poly((67,63,53),[(28,32),(38,32),(38,42),(33,48),(28,42)],edge)
        p.line((195,206,192),[(30,34),(35,34),(35,37),(33,39)],2)
        p.line(color,[(33,3),(33,29)],2)
        for y in (8,13,18,23):p.line(prime,[(29,y),(36,y)])
        p.rect(PEARL,(32,6,2,2))
        p.poly((107,79,50),[(29,52),(37,52),(35,60),(31,60)],edge)
    else:
        # Thin forward double guns and partially hollow swept wings: fighter, not recolored Lancer.
        for side in (0,1):
            def hand(points):return mirrored(points,33) if side else points
            p.panel(hand([(26,24),(21,24),(16,33),(5,48),(5,58),(13,59),(25,49),(28,39)]),side,edge,STEEL)
            p.panel(hand([(7,46),(15,38),(19,36),(20,41),(12,50),(7,54)]),side,edge,(45,54,70))
            p.line(color,hand([(7,52),(11,50)]),2)
            p.line(prime,hand([(16,44),(23,37)]),2)
            p.panel(hand([(21,26),(20,9),(24,4),(27,8),(28,30),(24,36)]),side,edge,IRON)
            p.line(color,hand([(24,6),(24,17)]),1)
            p.rect(prime,((43 if side else 21),19,3,5))
            exhaust(p,45 if side else 21,61,sweep,(182,208,219))
        p.panel([(33,10),(39,26),(41,44),(37,60),(29,60),(25,44),(27,25)],False,edge,(92,94,103))
        p.poly(SOOT,[(33,21),(37,28),(37,39),(33,43),(29,39),(29,28)],(137,170,182))
        p.line((161,191,200),[(32,25),(31,30),(31,36)])
        p.dot(PEARL,33,14)
        p.line(prime,[(29,48),(35,48),(37,51)])
    if heat:
        # Directional amber paint return, leaving each gameplay silhouette/color cue intact.
        for x,y in ((29,52),(32,54),(17,52),(19,53),(31,18)):
            if p.image.get_at((x,y)).a:
                c=p.image.get_at((x,y))
                p.rect(mix(c[:3],HONEY,heat*.10),(x,y,2,1))
    return p.scaled(size)

@lru_cache(maxsize=96)
def foe_frame(kind,step,elite=False):
    p=Paint(52,44)
    edge=(189,132,100)
    glint=mix((163,81,66),EMBER,.24+.25*step)
    pale=(255,186,136)
    if kind=="orb":
        p.ellipse((41,36,43),(6,3,40,38))
        p.ellipse(IRON,(8,4,38,35),2)
        p.ellipse(edge,(13,1,26,9),2)
        p.poly(BRONZE,[(9,18),(15,10),(20,12),(17,21),(11,26)],edge)
        p.poly(SOOT,[(16,21),(24,14),(37,18),(39,25),(27,32),(17,29)],glint)
        p.ellipse(glint,(19,19,15,8))
        p.dot(pale,26+step,23,2)
        for x in (16,24,32):p.rect(IRON,(x,34,5,2))
    elif kind=="saucer":
        p.panel([(3,17),(14,9),(39,9),(49,17),(45,31),(37,36),(14,36),(5,28)],False,edge,BRONZE)
        p.poly((54,55,67),[(7,19),(16,11),(36,11),(43,18),(34,26),(16,25)],edge)
        p.rect(SOOT,(10,23,32,7))
        for i in (11,19,27,35):p.line(glint,[(i,25),(i+4,25)],2)
        p.line(pale,[(17,14),(25,13),(33,14)])
        p.line(IRON,[(15,33),(34,33)])
    elif kind=="spiky":
        for offs in (0,3):
            p.panel([(7+offs,5),(17+offs,11),(24,18),(14+offs,39),(9+offs,37),(11+offs,29),(4+offs,22)],offs==3,edge,STEEL)
            p.panel(mirrored([(7+offs,5),(17+offs,11),(24,18),(14+offs,39),(9+offs,37),(11+offs,29),(4+offs,22)],26),True,edge,STEEL)
        p.poly(SOOT,[(25,8),(35,17),(34,29),(27,37),(17,30),(16,18)],edge)
        p.poly(glint,[(25,16),(31,23),(27,30),(21,24)],pale)
        p.line(EMBER,[(16,35),(14,39)],2)
        p.line(EMBER,[(36,35),(38,39)],2)
    elif kind=="gunner":
        # A box-frame interception gate with negative space around two long bronze emitters.
        for side in (0,1):
            def hand(pts):return mirrored(pts,26) if side else pts
            p.panel(hand([(4,8),(9,4),(16,4),(18,10),(17,28),(14,41),(8,42),(4,32)]),side,edge,BRONZE)
            p.rect(SOOT,((38 if side else 8),13,6,22))
            p.line(pale,hand([(9,12),(9,29)]),2)
            p.line(glint,hand([(9,33),(9,39)]),3)
            p.line(IRON,hand([(13,9),(20,13),(21,17)]),3)
        p.panel([(16,5),(34,5),(40,12),(37,19),(34,25),(30,25),(29,30),(23,30),(22,25),(17,25),(12,13)],False,edge,(78,70,64))
        p.rect(SOOT,(19,10,14,10));p.rect(glint,(20,13,12,3))
        p.line(pale,[(22,12),(29,12)])
    else: # fast drone with hinged downward arms
        for side in (0,1):
            pts=[(5,11),(12,8),(22,13),(20,21),(16,27),(16,38),(10,36),(9,24),(6,20)]
            p.panel(mirrored(pts,26) if side else pts,side,edge,(96,82,79))
            p.line(pale,[(40,31),(40,35)] if side else [(12,31),(12,35)])
        p.panel([(24,7),(34,13),(36,24),(31,33),(22,34),(17,26),(17,16)],False,edge,STEEL)
        p.poly(glint,[(23,18),(30,17),(31,24),(26,28),(22,24)],pale)
    if elite:
        for x,y,h in ((4,12,8),(47,11,6),(4,31,7),(47,29,7)):
            p.line((243,172,84),[(x,y),(x,y+h)],2)
    return p.image

@lru_cache(maxsize=72)
def carrier_frame(phase,cycle,charge,late=False):
    p=Paint(196,104)
    rim=(167,127,111) if not late else (177,147,128)
    material=(76,67,89) if not late else (86,73,60)
    glow=mix((210,129,71),(255,211,112),charge/6)
    bright=mix(HONEY,(255,224,149),charge/6)
    # Three distinct levels of plating: segmented wings, voids and structural bands, central aperture.
    for side in (0,1):
        def hand(pts):return mirrored(pts,98) if side else pts
        p.panel(hand([(8,42),(19,24),(53,13),(76,22),(70,60),(54,77),(44,92),(18,91),(6,70)]),side,rim,material)
        p.panel(hand([(11,55),(19,41),(52,27),(68,34),(59,57),(49,64),(35,81),(17,79)]),side,rim,SOOT)
        p.panel(hand([(13,31),(26,19),(44,15),(56,16),(48,25),(28,33),(19,41)]),side,rim,material)
        for x,y in [(16,58),(23,54),(31,49),(38,46),(46,43),(52,41)]:
            p.poly(mix(material,SOOT,.19),hand([(x,y),(x+6,y-6),(x+9,y-5),(x+4,y+6),(x,y+8)]),
                   mix(rim,SOOT,.3 if side else .10))
        p.panel(hand([(20,59),(27,50),(36,51),(40,59),(35,68),(26,70),(20,66)]),side,rim,BRONZE)
        p.poly(SOOT,hand([(24,58),(27,54),(34,54),(36,60),(32,65),(27,65),(24,62)]))
        p.line(glow,hand([(26,58),(30,57),(34,58),(31,61),(27,62)]),2)
        p.line(rim,hand([(17,83),(31,86),(42,85)]))
        p.line(mix(EMBER,VIOLET,.36),hand([(28,83),(32,84),(41,83)]),2)
        for x,y in ((17,32),(31,25),(18,68),(43,23),(61,37),(48,74)):
            xx=196-x if side else x
            p.dot(rim,xx,y)
    p.panel([(49,28),(63,11),(132,11),(148,28),(154,58),(144,77),(125,93),(71,93),(52,77),(43,58)],
            False,rim,material)
    p.poly((23,23,31),[(56,34),(70,22),(126,22),(140,34),(146,55),(136,73),(125,82),(71,82),(58,73),(50,55)],rim)
    p.poly((92,75,84),[(60,32),(72,22),(124,22),(135,31),(122,39),(76,39)],rim)
    p.line(SOOT,[(67,29),(84,29),(91,25),(107,25),(113,28),(130,29)],2)
    p.poly((70,60,64),[(61,63),(77,66),(119,66),(135,62),(126,78),(119,81),(75,81),(68,78)],IRON)
    p.ellipse((18,19,25),(76,31,44,44))
    p.ellipse(VIOLET,(80,35,36,36),1)
    p.ellipse((101,65,55),(83,38,30,30))
    for k in (0,1):
        ix=k*25
        p.line(glow,[(83+ix,44),(83+ix,51),(85+ix,55),(85+ix,62)],2)
        p.line(bright,[(84+ix,48),(84+ix,54)],2)
    r=6+cycle+(charge//3)
    p.dot(glow,98,53,r+2);p.dot(bright,98,53,r);p.dot((255,240,196),97,52,max(2,r-3))
    for x in range(71,126,9):
        p.rect(SOOT,(x,84,5,4))
        p.rect(mix(EMBER,VIOLET,.35) if x<74+phase*19 else IRON,(x+1,84,2,1))
    p.line(rim,[(72,93),(84,95),(112,95),(124,93)])
    return p.image

@lru_cache(maxsize=80)
def shot_frame(kind,size,step):
    w,h=size
    p=Paint(w,h)
    x=w//2
    if kind=="vanguard":
        c=JADE
        p.poly((*c,43),[(x,0),(w-1,h//3),(w-3,h//2+5),(x,h-1),(3,h//2+5),(1,h//3)])
        p.poly((99,171,148),[(x,2),(w-3,h//3),(w-8,(h*2)//3),(x,h-2),(8,(h*2)//3),(3,h//3)],PEARL)
        p.poly((218,236,211),[(x,3),(w-7,h//3+1),(x,h-5),(7,h//3+1)])
        p.line(c,[(5,h//2+step),(x,h//2+4+step),(w-6,h//2+step)],2)
    elif kind=="lancer":
        p.poly((*HONEY,61),[(x,0),(w-1,10),(x+3,h-8),(x,h-1),(x-3,h-8),(1,10)])
        p.line(HONEY,[(x,2),(x,h-5-step)],4)
        p.line((255,245,197),[(x,4),(x,h-11)],2)
        p.line((245,208,133),[(x-3,7),(x,3),(x+3,7)])
    elif kind=="hostile":
        p.poly((183,49,51),[(x,1),(w-2,h//2),(x+3,h-4),(x,h-1),(x-3,h-4),(2,h//2)])
        p.poly((250,124+step*17,82),[(x,5),(x+3,h//2),(x,h-2),(x-3,h//2)],(250,161,122))
        p.line((255,213,172),[(x,h//2-1),(x,h-6)],2)
    else:
        p.poly((*ICE,68),[(x,0),(w-1,7),(w-2,h-5),(x,h-1),(2,h-5),(1,7)])
        p.line((110,171,194),[(x,3),(x,h-3-step)],4)
        p.line((221,232,227),[(x,4),(x,h-9)],2)
        p.dot((240,212,153),x,4,2)
    return p.image

def trail(screen,bullet,dx,dy):
    points=bullet.trail_points[-6:]+[(bullet.rect.centerx,bullet.rect.bottom)]
    variant=bullet.variant
    n=len(points)
    for i in range(1,n):
        x,y=points[i];px,py=points[i-1];t=i/n
        col=mix(SOOT,ACCENTS.get(variant,ICE),.16+.36*t)
        if variant=="vanguard":
            w=int(5*t)+1
            pygame.draw.lines(screen,col,False,[(x+dx-w,y+dy),(x+dx,y+dy+4),(x+dx+w,y+dy)])
        elif variant=="lancer":
            pygame.draw.line(screen,col,(px+dx,py+dy),(x+dx,y+dy),1)
            if i%2==0:
                pygame.draw.line(screen,mix(SOOT,HONEY,.32*t),(x+dx-2,y+dy),(x+dx+2,y+dy))
        else:
            pygame.draw.line(screen,col,(px+dx,py+dy),(x+dx,y+dy),2 if i>=n-3 else 1)

def muzzle(screen, player, now, shot_points, dx,dy):
    elapsed=now-player.last_shot
    if not shot_points or now<player.last_shot or elapsed>128:
        return
    t=elapsed/128
    style=player.style
    color=ACCENTS.get(style,ICE)
    if style=="vanguard":
        for off in shot_points:
            x=player.rect.centerx+off+dx;y=player.rect.top+7+dy
            w=int(7+t*17);h=int(4+t*10)
            pygame.draw.ellipse(screen,mix(SOOT,color,.91*(1-t)),(x-w,y-h,w*2,h*2),2)
            pygame.draw.ellipse(screen,mix(SOOT,PEARL,.57*(1-t)),(x-w//2,y-h//2,w,h),1)
    elif style=="lancer":
        for off in shot_points:
            x=player.rect.centerx+off+dx;y=player.rect.top+7+dy
            r=round(16-8*t); c=mix(BRONZE,PEARL,1-t)
            pygame.draw.line(screen,c,(x-r,y+1),(x+r,y+1),2)
            pygame.draw.line(screen,mix(SOOT,color,1-t),(x,y-16+round(8*t)),(x,y+15),2)
            pygame.draw.line(screen,mix(SOOT,color,(1-t)*.74),(x-2,y+6),(x+2,y+6),1)
    else:
        for off in shot_points:
            x=player.rect.centerx+off+dx;y=player.rect.top+9+dy
            c=mix(SOOT,color,1-t)
            pygame.draw.lines(screen,c,False,[(x-3,y+7),(x,y-int(7+8*t)),(x+3,y+7)],2)
            if t<.46:
                pygame.draw.line(screen,PEARL,(x,y-4),(x,y+6))
