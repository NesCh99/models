"""Crown, hand-shaped costume, woven atlas, arms and hovering body."""

from fairy_geometry import *


def metals():
    return {
        'gold': material('Gold | satin 18k','EAA545',metal=.73,rough=.3),
        'edge': material('Gold | polished wire','FFD374',metal=.60,rough=.25),
        'dark': material('Gold | recessed bronze','95501F',metal=.66,rough=.39),
        'hot': material('Gold | soft enamel honey','FFB743',metal=.38,rough=.28,glow=.18),
        'rose': material('Gem | pomegranate enamel','D95A4C',metal=.12,rough=.24,coat=.35),
        'teal': material('Gem | luminous turquoise','29C5C6',metal=.16,rough=.20,glow=.13,coat=.39),
        'blue': material('Gem | blue spinel','387798',metal=.22,rough=.21,coat=.4),
        'opal': material('Gem | golden opal','FFDE88',metal=.21,rough=.22,coat=.34),
        'sea': material('Gem | deep lagoon','147D86',metal=.24,rough=.21,coat=.36),
        'shine': material('Gem | pale mint facets','C9FFF0',rough=.21,glow=.38),
    }


def circlet(root,g,scratch):
    c=collection('03 · Circlet and three plumes',root)

    def band(a,t):
        rear=max(0,-cos(a))
        x=.235+(1.123-.17*rear**.6)*sin(a)
        y=.085-.925*cos(a)-.18*abs(sin(a))*max(0,cos(a))**.45-.32*rear**.78
        z=4.322+.208*cos(a)-.069*sin(a)+t
        return x,y,z

    grid('Circlet | continuous fitted gold band',144,8,lambda u,v:band(TAU*u,mix(-.127,.127,v)),
         g['gold'],c)
    grid('Circlet | warm recessed inlay bed',144,5,
         lambda u,v: tuple(Vector(band(TAU*u,mix(-.078,.078,v)))+
                           Vector((sin(TAU*u)*.011,-cos(TAU*u)*.011,0))),g['dark'],c)
    for dz,k,m in [(-.127,.035,'edge'),(.127,.036,'edge'),(-.087,.012,'hot'),(.087,.012,'hot')]:
        pts=[band(TAU*i/144,dz) for i in range(145)]
        stroke('Circlet | hammered rail',pts,k,g[m],c,count=160,sides=10)
    stones=('teal','rose','opal','blue','rose','teal','opal')
    for j in range(48):
        a = (j+.1)*TAU/48
        x,y,z=band(a,0)
        tangent=(cos(a),sin(a),0)
        outward=(sin(a),-cos(a),0)
        basis=(tangent,(-outward[0],-outward[1],0),(0,0,1))
        ellipsoid('Circlet | jewel bezel',(x+.016*outward[0],y+.016*outward[1],z),(.057,.022,.061),
                  g['edge'],c,segments=16,rings=10,basis=basis)
        ellipsoid('Circlet | flush enamel',(x+.037*outward[0],y+.037*outward[1],z),(.041,.032,.042),
                  g[stones[j%len(stones)]],c,segments=16,rings=10,basis=basis)
    cx,cy,cz=.44,-.914,4.617
    ellipsoid('Forehead jewel | scalloped gold setting',(cx,cy+.026,cz),(.244,.118,.292),g['dark'],c)
    ellipsoid('Circlet | concealed plume socket',(.455,-.778,4.799),(.093,.066,.135),g['gold'],c,segments=24,rings=16)
    for i in range(11):
        a=TAU*i/11
        x,z=cx+.206*sin(a),cz+.254*cos(a)
        ellipsoid('Forehead jewel | granulated gold halo',(x,cy-.025,z),(.068,.057,.071),g['gold'],c,segments=20,rings=12)
        ellipsoid('Forehead jewel | milled bead tip',(x-.011,cy-.069,z+.013),(.028,.016,.027),g['edge'],c,segments=14,rings=9)
    for w,h,r,m,y in ((.167,.216,.026,'edge',cy-.068),(.143,.193,.018,'dark',cy-.095)):
        pts=[(cx+w*sin(TAU*i/60),y,cz+h*cos(TAU*i/60)) for i in range(61)]
        stroke('Forehead jewel | oval gallery',pts,r,g[m],c,count=70,sides=12)
    ellipsoid('Forehead jewel | lagoon outer cabochon',(cx,cy-.075,cz),(.146,.087,.194),g['sea'],c,segments=38)
    ellipsoid('Forehead jewel | turquoise cabochon',(cx-.005,cy-.091,cz+.009),(.123,.092,.166),g['teal'],c,segments=32,rings=20)
    ellipsoid('Forehead jewel | long mint reflection',(cx-.057,cy-.166,cz+.074),(.024,.012,.048),g['shine'],c,segments=18,rings=12)

    feathers=[
        ('Vermilion plume',[(.39,-.778,4.782,.022),(.284,-.795,5.04,.119),(.100,-.752,5.324,.168),
                            (-.117,-.673,5.542,.137),(-.225,-.586,5.658,.002)],
         ('7F262F','EB4D24','FF9C49')),
        ('Turquoise plume',[(.464,-.749,4.828,.027),(.501,-.78,5.1,.133),(.499,-.741,5.416,.182),
                            (.425,-.662,5.698,.136),(.312,-.583,5.855,.002)],
         ('085669','12A994','6BE4BD')),
        ('Amber plume',[(.53,-.757,4.797,.022),(.711,-.752,5.018,.132),(.858,-.681,5.277,.159),
                        (.984,-.597,5.465,.12),(1.003,-.525,5.615,.002)],
         ('AD3E14','F7971E','FFD069')),
    ]
    for idx,(name,p,colors) in enumerate(feathers):
        shade,mid,tip=map(rgb,colors)
        def art(u,v):
            web=sin(PI*(51*v-7.9*abs(u-.5)**1.39+.22*sin(14*v+u*5)))
            bright=.24+.57*v+.16*sin(PI*u)
            c0=mix(shade,mid,clamp(bright+.18*web))
            c0=mix(c0,tip,.45*smooth(.28,.99,v)+.13*max(0,web))
            return c0
        ft=image(f'0{7+idx} {name} microbarbs',176,320,art,scratch)
        fm=material(name+' | feather vane',texture=ft,rough=.54,coat=.11)
        shaft=material(name+' | illuminated quill',colors[2],rough=.45)

        def blade(u,t):
            x,y,z,w=spline(p,t)
            f=2*u-1
            tang=Vector(spline(p,t+.001)[:3])-Vector(spline(p,t-.001)[:3])
            a=Vector((0,1,0)).cross(tang.normalized()).normalized()
            barb=1-.10*max(0,cos(18*PI*t+(.54 if f>0 else 0)))**11-.14*max(0,sin(7*PI*t+.23))**22
            vec=Vector((x,y+.068*f*f+.010*sin(t*16+f*10)*f,z))+a*w*f*barb
            return vec

        grid(name+' | shaped feather',60,85,blade,fm,c)
        pts=[(*blade(.5,i/26),.003+.018*(1-i/26)**.65) for i in range(27)]
        pts=[(x,y-.012,z,r) for x,y,z,r in pts]
        stroke(name+' | central quill',pts,.015,shaft,c,count=52,sides=10)
        for side in (-1,1):
            for j in range(8):
                t=.23+j*.069+(side+1)*.008
                p0=blade(.5,t)
                p1=blade(.5+side*.21,t+.047)
                p2=blade(.5+side*.41,min(.986,t+.103))
                stroke(name+' | vane ridge',[(q.x,q.y-.009,q.z,r) for q,r in
                       ((p0,.002),(p1,.0045),(p2,.0014))],.005,shaft,c,count=11,sides=5)


def textile(u,v):
    cream, gold, apricot, coral, wine, ink, teal, mint = map(
        rgb,('F2BE76','DA8E2B','CE6831','BB4345','832B45','59243E','207F77','70AD94'))
    # Separate rows of stepped motifs, guarded by broken chevrons and gold yarns.
    cell=abs((u*34+.5)%1-.5)*2
    diamond=lambda x,y: abs(x)+abs(y)
    inv=abs((u*51+.25)%1-.5)*2
    if v<.081 or v>.930:
        c=mix(wine,coral,.25+.22*sin(TAU*48*u))
        for x in (.024,.067,.948,.983):
            c=mix(c,gold,.92*exp(-((v-x)/.008)**2))
    elif v<.364:
        r=(v-.083)/.280
        c=mix(wine,coral,.59)
        shape=diamond(cell*1.11,abs((r-.5)*2))
        if shape<.88:
            c=gold if shape>.74 else teal
            if shape<.43:
                c=apricot if shape>.31 else mint
        if inv+abs((r-.13)*5)<.46 or inv+abs((r-.88)*5)<.46:
            c=cream
    elif v<.424 or .655<v<.719 or .806<v<.853:
        loc=stops(v,[(.363,0),(.424,1),(.655,0),(.719,1),(.806,0),(.853,1)])
        c=gold if abs(loc-.5)>.33 else mix(wine,coral,.51)
        if inv<.25 and abs(loc-.5)<.26:
            c=cream
    elif v<.655:
        row=(v-.424)/.231
        tile=abs((u*28+.5)%1-.5)*2
        d=diamond(tile,round(abs(row-.5)*11)/5)
        if d<.94:
            c=gold if d>.77 else teal
            if d<.48:
                c=cream if d>.35 else coral
            if d<.14:
                c=mint
        else:
            c=mix(apricot,cream,.30+.19*sin(46*PI*u))
        if abs(row-.5)>.40 and cell<.33:
            c=coral
    else:
        r=(v-.719)/.086 if v<.806 else (v-.853)/.077
        c=coral if v<.806 else wine
        d=cell+abs(2*r-1)
        if d<.81:
            c=gold if d>.66 else teal if d>.27 else mint
        if abs(r-.49)<.14 and cell>.68:
            c=cream
    vertical = .034*sin(TAU*521*u)+.021*sin(TAU*793*u)
    horizontal = .055*sin(TAU*244*v+.8*sin(TAU*521*u))+.024*sin(TAU*387*v)
    uneven=.057*sin(u*109+11*v)*sin(u*233-47*v)
    return tuple(clamp(ch*(1+vertical+horizontal+uneven)) for ch in c)


def cape(root,g,scratch):
    c=collection('04 · Woven mantle and clasp',root)
    tex=image('10 Woven mantle | gemstone lozenges and gold yarn',1536,768,textile,scratch)
    fabric=material('Mantle | woven coral, teal and marigold',texture=tex,rough=.79)
    lining=material('Mantle | deep mulberry satin lining','652C48',rough=.68,coat=.13)
    hem=material('Mantle | matte amber thread','D9923B',metal=.29,rough=.47)

    def panel(u,v,inner=False):
        opening=.11+.146*v**1.65
        theta=opening+(TAU-2*opening)*u
        wall=sin(theta)
        front=cos(theta)
        f=max(0,front)
        b=max(0,-front)
        # High open sides over the hands; heavier draped cloth in back.
        fold=(.022*sin(theta*8+.54)+.038*sin(theta*5-.26))*v**1.53
        rx=.326+1.113*v**.78+fold
        ry=.284+.482*v**.84+fold
        z=3.032-.683*v-.396*f**5*v**1.54-.447*b**2*v**1.46-.226*f*(1-v)**1.65
        z+= .055*sin(4*theta+.2)*v**1.18
        y=.098-ry*front+.09*v
        x=.062-.056*v+rx*wall
        if inner:
            x-=.027*wall
            y+=.033*front
            z+=.014
        return x,y,z

    grid('Woven mantle | outer jacquard',152,52,panel,fabric,c,flip=True)
    grid('Woven mantle | shaped reverse lining',128,34,lambda u,v:panel(u,v,True),lining,c)
    for v,r,m in ((0,.034,g['dark']),(.019,.024,hem),(.983,.016,g['edge']),(1,.028,hem)):
        stroke('Mantle | continuous corded edging',[panel(i/150,v) for i in range(151)],r,m,c,count=166,sides=10)
    for u in (0,1):
        for d,r,m in ((u,.029,hem),(.004 if u==0 else .996,.009,g['edge'])):
            stroke('Mantle | gold-bound opening',[panel(d,i/38) for i in range(39)],r,m,c,count=58,sides=10)
    for i in range(53):
        u=i/52
        x,y,z=panel(u,1)
        ellipsoid('Mantle | spun hem stitch',(x,y,z+.016),(.011,.013,.012),g['hot'],c,segments=10,rings=6)
    # Rope collar rests on the narrow opening and continues around the back.
    for strand in range(2):
        pts=[]
        for i in range(123):
            u=i/122
            x,y,z=panel(u,.075)
            a=u*TAU
            n=37*a+PI*strand
            pts.append((x+(.040+.023*sin(n))*sin(a),y-(.042+.023*sin(n))*cos(a),z+.025+.024*cos(n)))
        stroke('Mantle | woven gold collar rope',pts,.026,g['gold' if strand else 'edge'],c,count=230,sides=9)
    for i in range(34):
        x,y,z=panel(i/33,.111)
        a=TAU*i/33
        ellipsoid('Mantle | chain pearl',(x+.028*sin(a),y-.037*cos(a),z),(.039,.039,.037),
                  g[('dark','gold','opal','rose','teal')[i%5]],c,segments=14,rings=9)
    cx,cy,cz=.066,-.453,2.650
    ellipsoid('Clasp | solid brass brooch',(cx,cy,cz),(.168,.077,.179),g['dark'],c)
    for w,h,r,m,y in ((.153,.161,.019,'gold',cy-.048),(.124,.132,.013,'edge',cy-.073)):
        stroke('Clasp | concentric bezel',[(cx+w*sin(TAU*i/54),y,cz+h*cos(TAU*i/54)) for i in range(55)],
               r,g[m],c,count=60,sides=10)
    ellipsoid('Clasp | satin amber dome',(cx,cy-.058,cz),(.124,.062,.131),g['hot'],c)
    ellipsoid('Clasp | upper window reflection',(cx-.037,cy-.111,cz+.052),(.030,.012,.028),g['opal'],c,segments=20,rings=11)
    for i in range(10):
        a=TAU*i/10
        ellipsoid('Clasp | gilt granulation',(cx+.163*sin(a),cy-.025,cz+.167*cos(a)),(.027,.024,.027),
                  g['edge'],c,segments=12,rings=8)


def body(root, skin, nail, scratch):
    c=collection('05 · Gesturing hands and ethereal tail',root)
    pearl, mist, sun = map(rgb,('FFEDDA','B0D7E5','FFAD55'))

    def noise(u,v):
        return (.031*sin(TAU*(u*13+2*v))+.018*sin(TAU*(7*u-4*v))+.018*cos(TAU*(41*u+7*v)))

    def body_art(u,v):
        streak=exp(-(sin(TAU*(u*2.0+v*.49))/.35)**2)
        p=mix(pearl,mist,(.2+.22*sin(TAU*(u+v*.64)))*(1-.77*smooth(.6,.95,v)))
        p=mix(p,sun,smooth(.46,.93,v)*(.62+.25*streak))
        p=mix(p,rgb('FFF6D6'),.36*streak*smooth(.32,.85,v))
        return tuple(ch+noise(u,v) for ch in p)

    def luminance(u,v):
        a=exp(-(sin(TAU*(2*u+.49*v))/.28)**2)
        return mix(rgb('221410'),rgb('FFA447'),.15*smooth(.09,.5,v)+.76*smooth(.42,.91,v)+.16*a)

    tex=image('11 Pearl mantle to solar curl',480,640,body_art,scratch)
    light=image('12 Solar curl | luminance mask',256,384,luminance,scratch)
    p=material('Hover body | softly emissive pearl',texture=tex,emit=light,glow=2.24,rough=.49,coat=.13)
    centerline=[
        (.065,.13,2.96,.171,.171),(.081,.091,2.746,.346,.239),(.078,.06,2.447,.466,.331),
        (.004,.053,2.068,.514,.347),(-.109,.061,1.728,.484,.307),(-.346,.119,1.351,.362,.252),
        (-.67,.128,1.067,.259,.196),(-.951,.079,.745,.167,.144),(-1.04,-.03,.453,.104,.091),
        (-.94,-.189,.251,.07,.07),(-.693,-.284,.166,.036,.038),(-.456,-.266,.230,.014,.017),
        (-.317,-.191,.377,.002,.003)]
    sweep('Hover body | continuous sculpted floating torso and curled tail',centerline,p,c,count=118,sides=46)
    hot=material('Tail | thin auric current','FFD291',glow=1.9,rough=.49)
    rim=material('Tail | warm white note','FFF1C9',glow=2.2,rough=.43)
    for j in range(2):
        pts=[]
        for i in range(61):
            t=.37+.63*i/60
            x,y,z,w,d=spline(centerline,t)
            tan=(Vector(spline(centerline,t+.001)[:3])-Vector(spline(centerline,t-.001)[:3])).normalized()
            a=Vector((0,1,0)).cross(tan).normalized()
            b=tan.cross(a).normalized()
            ang=TAU*(t*.68+.21*j+.13)
            ofs=(.012+.043*sin(PI*i/60))*sin(PI*i/60)
            pos=Vector((x,y,z))+a*cos(ang)*(w+ofs)+b*sin(ang)*(d+ofs)
            pts.append((*pos,.0015+.015*sin(PI*i/60)**.9))
        stroke('Tail | luminous spiral current',pts,.008,hot if j else rim,c,count=72,sides=8)
    for label,sign,z0,y0 in (('Left',-1,2.386,-.09),('Right',1,2.238,-.04)):
        def q(x,y,z):
            return sign*x,y0+y,z0+z
        bits=[]
        arm=[(*q(.52,.118,.218),.137,.128),(*q(.941,.201,.102),.134,.115),
             (*q(1.218,.149,-.005),.113,.096),(*q(1.364,-.019,-.054),.096,.082),
             (*q(1.469,-.216,-.025),.089,.075)]
        bits.append(sweep(label+' arm',arm,skin,c,count=38,sides=20))
        u=Vector((sign,-.22,.31)).normalized()
        n=Vector((.21*sign,1,-.38)).normalized()
        tz=u.cross(n).normalized()*sign
        ey=tz.cross(u).normalized()*sign
        bits.append(ellipsoid(label+' palm',q(1.527,-.225,-.036),(.158,.066,.102),skin,c,basis=(u,ey,tz)))
        for j,(reach,spread,lift) in enumerate(((.184,.037,.089),(.216,.015,.04),(.195,-.015,.009),(.152,-.041,-.027))):
            base=Vector(q(1.546,-.247-j*.008,.028-j*.036))
            mid=base+Vector((sign*reach*.66,-.043+spread,lift*.43))
            tip=base+Vector((sign*reach,-.051+spread,lift))
            bits.append(sweep(label+f' finger {j+1}',[(*base,.044,.042),(*mid,.033,.031),
                        (*(tip-Vector((sign*.025,-.002,lift*.12))),.026,.028),(*tip,.013,.014)],
                        skin,c,count=20,sides=14))
            ellipsoid(label+' nail',(*((mid+tip)*.5+Vector((0,-.021,.001))),),(.025,.01,.015),
                      nail,c,segments=16,rings=10,basis=(u,ey,tz))
        th=[(*q(1.453,-.232,-.091),.058,.056),(*q(1.514,-.269,-.157),.047,.048),
            (*q(1.586,-.301,-.195),.034,.037),(*q(1.609,-.299,-.198),.016,.016)]
        bits.append(sweep(label+' thumb',th,skin,c,count=24,sides=15))
        # Unify finger roots and palm so they read as a single hand from every angle.
        bpy.ops.object.select_all(action='DESELECT')
        for ob in bits:
            ob.select_set(True)
        bpy.context.view_layer.objects.active=bits[0]
        bpy.ops.object.join()
        ob=bpy.context.object
        ob.name=label+' | fused gesture, palm and five digits'
        ob.data.remesh_voxel_size=.014
        bpy.ops.object.voxel_remesh()
        mod=ob.modifiers.new('Smooth sculpted joins','SMOOTH')
        mod.factor=1.08
        mod.iterations=4
        bpy.ops.object.modifier_apply(modifier=mod.name)
        for poly in ob.data.polygons:
            poly.use_smooth=True
