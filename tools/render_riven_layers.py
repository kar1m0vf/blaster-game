"""Bespoke matte at a 640x360 pixel grid. Offline tooling only; no runtime dependencies."""
from PIL import Image,ImageDraw
import numpy as np, math, random
from pathlib import Path
ART = Path("blaster/art")
W,H=640,360; yy,xx=np.mgrid[0:H,0:W]; rng=np.random.default_rng(2244); rnd=random.Random(8417)
def noise(sw,sh):
    a=rng.integers(0,256,(sh,sw),dtype=np.uint8)
    return (np.asarray(Image.fromarray(a).resize((W,H),Image.Resampling.BICUBIC)).astype(float)-128)/128.
a=noise(5,4); b=noise(15,13); c=noise(56,35); d=noise(125,85)
n=.5*a+.28*b+.15*c+.07*d
v=np.clip(1-.66*((xx-335)/442)**2-.3*((yy-140)/320)**2,.12,1)
sky=np.zeros((H,W,3),float)+[13,19,29]
dust=np.exp(-((yy-(201-.3*xx+42*a+15*b))/36)**2)*(.57+.43*b)
sky += (5+n*13)[...,None]*[.65,.9,1.05]+dust[...,None]*[29,12,11]
sky*=v[...,None]
# An enormous tidally scarred moon. All relief derived on the curved sphere; the source is offscreen above-right.
cx,cy,R=90,148,112
X=(xx-cx)/R;Y=(yy-cy)/R;rad=np.sqrt(X**2+Y**2)
halo=np.exp(-abs(rad-1)*19)*(.3+.67*np.clip((X*-0.02-Y*.91+.3),0,1))
# Save clear sky by itself; neither the planet nor the wreck is baked into it.
sky+=rng.normal(0,.36,(H,W,1))
Image.fromarray(np.uint8(np.clip(sky,0,255))).save(ART/'orbit_sky.png',optimize=True)
Z=np.sqrt(np.maximum(0,1-rad**2))
light=np.maximum(0,.49*X-.78*Y-.59*Z)
# Relief: striated bands turned along the horizon, sparse faults rather than uniform grain.
lat=Y*.85+.35*X+.48*Z
rock=.34*np.sin(lat*21+2.6*a+.7*b)+.34*b+.22*c+.10*d
impact=np.zeros((H,W))
for _ in range(35):
    cx2,cy2=rnd.randrange(-20,204),rnd.randrange(44,251)
    r=rnd.uniform(.9,8)
    local=np.sqrt(((xx-cx2)/(r*1.2))**2+((yy-cy2)/r)**2)
    impact+=np.exp(-((local-1)/.2)**2)*np.clip((yy-cy2)/(r+1),-1,1)*.77-np.exp(-(local**2)*3)*.65
skin=np.clip(.84+.30*rock+.24*impact,.52,1.2)
lit=(light**.67)*skin
# Fine highland ridges and cliff scarps at the terminator give the surface a local scale.
ridge=np.abs(np.sin(39*lat+1.6*c+4.3*b+6.1*a))**15
lit*=.96+.16*ridge+.11*d

sphere=np.zeros_like(sky)+[14,19,28]+(rock+.4*impact)[...,None]*[4.5,5,7]+lit[...,None]*[149,85,50]
rim=np.exp(-abs(1-rad)*84)*(.23+.77*np.clip(.55*X-.7*Y,0,1))
sphere+=rim[...,None]*[69,46,30]
# Opaque lunar sphere with a genuinely transparent atmosphere at the rim.
moon=np.zeros((H,W,4),float)
moon[:,:,:3]=np.where((rad<=1)[...,None],sphere,[102,58,35])
moon[:,:,3]=np.where(rad<=1,255,halo*101)
moon=np.uint8(np.clip(moon,0,255))
Image.fromarray(moon,'RGBA').save(ART/'orbit_moon.png',optimize=True)
im=Image.new('RGBA',(W,H),(0,0,0,0));dr=ImageDraw.Draw(im)
# Orbital tether: a fractured industrial arc against the lunar limb. Sections, scarring, ribs, incomplete lattices.
def curve(x):return 48+.24*x+.00039*x*x
def thick(x):return 1.4+max(0,x+25)**2*.000080
def beam(x,top=0):return int(round(curve(x)+thick(x)*top))
spans=[(-124,88),(95,146),(165,221),(232,282),(320,356),(378,419),(425,466),(479,514),(526,570),(576,668)]
for a0,z in spans:
    x=a0
    while x<z:
        s=min(z,x+max(3,int(3.8+(max(0,x)/115))))
        top,tip=beam(x),beam(s)
        t=thick(x)
        dr.polygon([(x,top),(s,tip),(s,beam(s,1)),(x,beam(x,1))], fill=(17,24,31))
        dr.line((x,top,s,tip),fill=(67,56,53) if x<267 else (57,49,48))
        dr.line((x,beam(x,1),s,beam(s,1)), fill=(35,42,49))
        if t>=3:
            dr.line((x,top+1,s,beam(s,.79)),fill=(41,43,48))
            dr.line((x,beam(x,1),s,tip+1),fill=(30,38,42))
        if t>8 and rnd.random()<.48:
            dr.line((x,beam(x,.31),s,beam(s,.31)),fill=(69,51,43))
        x=s+1
    if a0>=315:
        dr.line((z,beam(z),z+3,beam(z,.92)),fill=(93,60,41))
# Two ruined radiator wings. Each is a canted thin slab, not an isolated decorative line.
for x0,sg,panels in [(185,-1,3),(334,1,3),(441,-1,4),(507,1,3),(561,-1,4)]:
    for j in range(panels):
        x=x0+j*(3 if x0<300 else 6); y=beam(x,.33)
        reach=(5 if x<300 else 10 if x<380 else 16)+(j%3)*2
        tilt=round(reach*.55*sg); tip=y-reach*sg
        poly0=[(x,y),(x+tilt,tip),(x+tilt+4,tip+1),(x+4,y+2)]
        dr.polygon(poly0,fill=(26,31,38))
        dr.line(poly0[:3],fill=(62,55,52))
        if x>380:
            dr.line([(x+2,y-2*sg),(x+tilt+2,tip+2*sg)],fill=(43,47,48))
            for h in [.33,.65]:
                xx2=x+int(tilt*h);yy2=y-int(reach*h)*sg
                dr.line((xx2,yy2,xx2+3,yy2+1), fill=(58,48,45))
# Hollow dock near one end. Light along just the starward face; a fractured fork points up to the planet.
dr.polygon([(484,beam(484)),(496,beam(496)),(501,245),(512,226),(518,222),(516,231),(508,249),(503,261),(495,260)],fill=(19,25,30))
dr.line([(485,beam(485)),(496,beam(496)),(502,244),(512,226),(518,222)],fill=(79,61,48))
dr.line([(495,260),(506,239),(507,236)],fill=(43,43,46))
# several tiny floating segments within breaks, not hazards
for x,y,dx in [(93,75,3),(150,92,4),(154,93,2),(222,122,3),(291,150,5),(305,157,2),(362,181,5),(370,191,3),(518,280,5)]:
    dr.line((x,y,x+dx,y+max(1,dx//2)),fill=(48,46,47))
im.save(ART/'orbit_tether.png',optimize=True)
# Near silhouette has overscan below and beyond the right edge.
im=Image.new('RGBA',(812,424),(0,0,0,0));dr=ImageDraw.Draw(im)
# Front cutaway: tilted buttress, diagonal structural steel, docking gantry, cables spanning the lower right.
def poly(points,col):dr.polygon(points, fill=col)
def line(points,col,w=1):dr.line(points,fill=col,width=w)
poly([(492,404),(574,294),(601,277),(619,245),(639,231),(812,93),(812,424),(510,424)],(9,15,21))
poly([(515,407),(579,306),(592,294),(598,290),(608,274),(616,270),(621,255),(641,244),(812,175),(812,424),(560,424)],(17,23,29))
line([(493,405),(575,294),(601,277),(619,245),(639,231)],(58,51,48))
poly([(533,400),(580,311),(605,289),(595,311),(541,403)],(26,30,35))
for x,y,le in [(563,343,12),(574,329,11),(586,312,9),(609,288,17),(616,279,12)]:
    line([(x,y),(x+le,y-12)],(57,47,40))
    line([(x,y+3),(x+le,y-9)],(8,16,22))
# Upper docking lance, slender antennas, authored joints, hull markings & windows.
poly([(575,296),(576,276),(583,265),(583,244),(587,239),(587,267),(582,281),(581,295)],(16,23,30))
line([(577,289),(578,276),(585,267),(585,244)],(61,53,49))
line([(585,243),(588,222),(588,214)],(42,42,47));dr.point((588,214),fill=(102,62,42))
line([(583,257),(568,265),(561,270)],(38,40,44));line([(582,267),(568,272),(561,270)],(41,42,48))
for base in [(600,314),(616,305),(620,326),(576,350)]:
    x,y=base
    for dx,dy in [(0,0),(3,-1),(7,-3)]:dr.line((x+dx,y+dy,x+dx+1,y+dy),fill=(101,63,38))
# Filaments caught on the torn rim; fine industrial (not neon).
for q in range(3):
    pts=[(560,309+q),(565,309+q*2),(571,309+q),(578,307+q),(585,302+q)]
    line(pts,(42,41,43))
# Reinforce a few structural accents on the side facing the planet, not the dark face.
poly([(620,337),(646,307),(683,286),(765,246),(769,254),(674,296),(650,316),(625,349)],(23,27,31))
line([(620,337),(646,307),(683,286),(765,246)],(69,52,45))
for x,y in [(639,323),(649,311),(659,306),(670,298),(681,291),(690,286)]:
    line([(x,y),(x+2,y+3)],(41,36,36),2)
poly([(579,388),(609,331),(617,323),(606,350),(594,377),(574,404)],(30,33,36))
line([(579,388),(609,331),(617,323)],(58,46,39))
im.save(ART/'orbit_wreck.png',optimize=True)
# Wide wisps of cold atmosphere. Soft uneven edge; scrolls separately from stars and debris.
ww,hh=512,128
ay,ax=np.mgrid[-1:1:complex(0,hh),-1:1:complex(0,ww)]
light=np.exp(-((ay-0.21*np.sin(ax*9)-.15*ax)/.22)**2)*np.clip(1-ax*ax,0,1)**1.7
second=.3*np.exp(-((ay+.18+0.14*np.cos(ax*6))/.37)**2)*np.clip(1-ax*ax,0,1)**1.1
ridges=.75+.15*np.sin(ay*49+4.*np.cos(ax*8))+.1*np.sin(ay*83+ax*12)
atmo=np.zeros((hh,ww,4),dtype=np.uint8)+np.array([87,80,90,0],dtype=np.uint8)
atmo[:,:,3]=np.clip((light+second)*ridges*54,0,255).astype(np.uint8)
Image.fromarray(atmo).save(ART/'orbit_wisp.png',optimize=True)
