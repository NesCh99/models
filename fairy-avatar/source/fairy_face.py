"""Layered portrait sculpture: painted porcelain, inset eyes, ears, and coiffure."""

from fairy_geometry import *

CX, CZ = .23, 3.78


def head_profile(z):
    p = clamp((z-CZ)/.98, -.99999, .99999)
    w = sqrt(1-p*p)
    return (1.055*w*(1+.11*max(0,-p)-.05*max(0,p)),
            .768*w*(1+.045*cos(p*PI)), .045+.051*p)


def face_y(x,z):
    w, d, y = head_profile(z)
    return y-d*sqrt(max(.025,1-((x-CX)/w)**2))


def head_xyz(u,v):
    z = CZ+.98*mix(-.999999,.999999,v)
    w,d,y = head_profile(z)
    a = TAU*(u-.5)
    return CX+w*sin(a), y-d*cos(a), z


def portraits(root, scratch):
    c = collection('01 · Porcelain and expression',root)
    skin = material('Porcelain | warm peach','FFC5AD',rough=.58,subsurface=.19)
    skin_light = material('Porcelain | tip of nose','FFC7B1',rough=.47,subsurface=.12)
    nail = material('Pearlescent nails','FFE1CB',rough=.36)
    lash = material('Ink | plum-black eyelid','2C1528',rough=.46)
    lash_tip = material('Ink | aubergine lashes','422434',rough=.5)
    shadow = material('Waterline | dark petal','A85D66',rough=.61)
    brow = material('Brow | mauve taupe','A17A89',rough=.6)
    pink = material('Lip | toasted rose','B34D50',rough=.52)
    mouth = material('Smile | burgundy interior','621A2B',rough=.67)
    tongue = material('Smile | rose tongue','E76671',rough=.55)
    tooth = material('Smile | ivory','FFF5DA',rough=.47)
    white = material('Eye white | warm alabaster','FFF4E7',rough=.29,coat=.19)
    shine = material('Eye highlights | limelight','FFFFFE',rough=.22,glow=.85)
    glint = material('Eye highlights | reflected mint','ADFFEF',rough=.31,glow=.36)

    def paint(u,v):
        x,y,z = head_xyz(u,v)
        front = smooth(.02,.85,cos(TAU*(u-.5)))
        c0 = mix(rgb('F4A581'),rgb('FFD7BD'),smooth(.02,.38,v))
        c0 = mix(c0,rgb('F2AF9D'), .34*smooth(.73,1,v))
        for px,pz,wx,hz in ((-.37,3.54,.29,.145),(.88,3.44,.27,.15)):
            k = exp(-((x-px)/wx)**2-((z-pz)/hz)**2)*front
            c0 = mix(c0,rgb('EB706C'),.83*k)
        for px,pz in ((-.51,3.56),(-.42,3.58),(-.32,3.55),(.78,3.48),(.9,3.46),(.98,3.49)):
            k = exp(-((x-px)/.019)**2-((z-pz)/.016)**2)*front
            c0 = mix(c0,rgb('D9816A'),.65*k)
        nose = exp(-((x-.37)/.13)**2-((z-3.57)/.087)**2)*front
        return mix(c0,rgb('F29378'),.58*nose)

    ph = image('01 Porcelain blush and freckles', 768,512,paint,scratch)
    head_mat = material('Porcelain | cheek and freckles',texture=ph,rough=.57,subsurface=.17)
    grid('Face and cranium | sculpted oval',112,96,head_xyz,head_mat,c)
    ellipsoid('Neck',(.14,.11,2.88),(.244,.252,.36),skin,c)

    def eye_shape(x0,z0,w,h,ang,t,r=1.):
        dx = w*cos(t)*r
        dz = h*sin(t)*r*(.94+.08*sin(t))*(1-.12*abs(cos(t)))
        return x0+dx*cos(ang)-dz*sin(ang), z0+dx*sin(ang)+dz*cos(ang)

    def eye_art(u,v):
        a = TAU*u
        teal = stops(v,[(0,rgb('11152B')),(.38,rgb('162132')),(.50,rgb('225456')),
                        (.65,rgb('36B9A5')),(.82,rgb('76DFB3')),(.93,rgb('27696B')),(1,rgb('112337'))])
        caustic = (.46+.54*max(0,-sin(a)))*smooth(.3,.55,v)*(1-.32*smooth(.89,.99,v))
        fibers = (.54*sin(87*a+3*v)+.28*sin(137*a+6*v)+.14*sin(219*a+10*v))
        teal = mix(rgb('11182E'),teal,clamp(.24+.78*caustic+.17*fibers))
        teal = mix(teal,rgb('AAFFD3'),max(0,fibers)*.32*exp(-((v-.76)/.15)**2)*caustic)
        return mix(rgb('081222'),teal,smooth(.40,.54,v))

    iris = image('02 Teal radial iris and limbal ring',512,192,eye_art,scratch)
    iris_mat = material('Iris | emerald corona, sea-glass body, ink pupil',texture=iris,rough=.24,coat=.32)
    for label,x0,z0,w,h,ang in (('Left',-.236,3.855,.313,.354,.17),('Right',.766,3.72,.295,.324,-.19)):
        def almond(u,v):
            x,z = eye_shape(x0,z0,w,h,ang,TAU*u,max(.00015,v))
            return x,face_y(x,z)-.020-.067*(1-v*v),z

        grid(label+' eye | pearl sclera',88,20,almond,white,c,flip=True)
        ix,iz = x0+.018,z0+.007
        ri = w*.845

        def ir(u,v):
            a = TAU*u
            x,z = ix+ri*max(.00015,v)*cos(a), iz+ri*1.126*max(.00015,v)*sin(a)
            return x,face_y(x,z)-.043-.059*(1-.47*v*v),z

        grid(label+' eye | textured convex iris',112,20,ir,iris_mat,c,flip=True)
        for k,r,dx,dz,mat in ((1,.050,.072,.118,shine),(2,.015,.106,.064,shine),(3,.018,-.090,-.092,glint)):
            x,z = ix+dx,iz+dz
            v=sqrt((dx/ri)**2+(dz/(ri*1.126))**2)
            y=face_y(x,z)-.045-.059*(1-.47*v*v)
            ellipsoid(f'{label} eye | catchlight {k}',(x,y-.006,z),(r,.013,r*.93),mat,c,segments=20,rings=12)
        pts = []
        for i in range(49):
            t = PI*i/48
            x,z = eye_shape(x0,z0,w,h,ang,t)
            outer = (1+cos(t)*(1 if label=='Right' else -1))/2
            pts.append((x,face_y(x,z)-.026,z,.012+.028*sin(t)**.52+.009*outer))
        stroke(label+' eye | calligraphic upper lid',pts,.02,lash,c,count=64,sides=12)
        pts = []
        for i in range(33):
            t = PI+PI*i/32
            x,z = eye_shape(x0,z0,w,h,ang,t)
            pts.append((x,face_y(x,z)-.028,z,.006+.012*sin(PI*i/32)))
        stroke(label+' eye | fine rose waterline',pts,.012,shadow,c,count=44)
        sign = 1 if label=='Right' else -1
        for n in range(3):
            t = (.2+n*.16) if sign == 1 else (PI-.2-n*.16)
            x,z = eye_shape(x0,z0,w,h,ang,t)
            y=face_y(x,z)-.026
            stroke(f'{label} eye | tapered lash {n+1}',
                   [(x-sign*.024,y-.006,z-.013,.025),
                    (x+sign*.025,y-.013,z+.013,.018),
                    (x+sign*(.103-.010*n),y-.003,z+.051+.008*n,.0015)], .01, lash_tip,c,count=18)

    for label,pts in [('Left',[(-.52,4.23),(-.395,4.30),(-.24,4.318),(-.102,4.264)]),
                      ('Right',[(.544,4.176),(.663,4.213),(.781,4.213),(.874,4.176)])]:
        stroke(label+' eyebrow',[(x,face_y(x,z)-.012,z,r) for (x,z),r in zip(pts,(.002,.022,.023,.003))],.02,brow,c)
    x,z = .34,3.558
    ellipsoid('Button nose',(x,face_y(x,z)-.017,z),(.086,.089,.057),skin_light,c)
    ellipsoid('Nose tip highlight',(x+.018,face_y(x,z)-.1,z+.02),(.021,.005,.009),nail,c,segments=18,rings=10)

    top = [(.068,3.406),(.153,3.404),(.25,3.438),(.357,3.412),(.459,3.389)]
    bottom = [(.068,3.406),(.158,3.290),(.257,3.234),(.369,3.275),(.459,3.389)]

    def lips(u,v):
        x,z = mix(spline(bottom,u),spline(top,u),v)
        return x,face_y(x,z)-.015,z

    grid('Smile | sculpted open silhouette',46,12,lips,mouth,c,flip=False)
    for label,points,radii in [('upper',top,(.003,.014,.015,.013,.003)),
                              ('lower',bottom,(.003,.018,.023,.018,.003))]:
        stroke('Smile | '+label+' lip',[(x,face_y(x,z)-.023,z,r) for (x,z),r in zip(points,radii)],.012,pink,c,count=40)

    def inner_art(name, upper, lower, mat):
        def fn(u,v):
            x,z = mix(spline(lower,u),spline(upper,u),v)
            return x,face_y(x,z)-.025,z
        grid(name,24,7,fn,mat,c)

    inner_art('Smile | small upper teeth',[(.152,3.41),(.228,3.428),(.29,3.426),(.367,3.406)],
              [(.152,3.41),(.218,3.39),(.279,3.386),(.367,3.406)],tooth)
    inner_art('Smile | curved tongue',[(.151,3.296),(.219,3.319),(.283,3.31),(.358,3.289)],
              [(.151,3.296),(.231,3.251),(.282,3.247),(.358,3.289)],tongue)
    for x,z in ((.075,3.406),(.447,3.39)):
        ellipsoid('Smile | dimple',(x,face_y(x,z)-.012,z),(.025,.013,.016),mouth,c,segments=16,rings=10)

    inner_ear = material('Ear | rose concha','DB857D',rough=.63,subsurface=.13)
    ear_ridge = material('Ear | illuminated helix','FFC7A8',rough=.52,subsurface=.13)
    for label,p in (
            ('Left',[(-.6,.02,3.48,.186,.154),(-.82,-.008,3.55,.238,.163),
                     (-1.12,-.059,3.68,.183,.111),(-1.39,-.08,3.87,.102,.069),(-1.56,-.075,3.993,.002,.003)]),
            ('Right',[(1.052,-.015,3.38,.165,.135),(1.251,-.032,3.426,.182,.127),
                      (1.48,-.064,3.502,.126,.094),(1.665,-.08,3.624,.074,.057),(1.795,-.07,3.7,.002,.002)])):
        sweep(label+' ear | pointed shell',p,skin,c,count=40,sides=28)
        # A shaped concha against the front of the outer shell; the pale edge rolls into it.
        direction = 1 if label=='Right' else -1
        upper = [(p[0][0]+direction*.095,p[0][1]-.148,p[0][2]+.031),
                 (p[1][0],p[1][1]-.137,p[1][2]+.130),
                 (p[2][0],p[2][1]-.095,p[2][2]+.103),
                 (p[3][0]+direction*.038,p[3][1]-.050,p[3][2]+.039)]
        lower = [(upper[0][0],upper[0][1],upper[0][2]),
                 (p[1][0],p[1][1]-.154,p[1][2]-.107),
                 (p[2][0]+direction*.03,p[2][1]-.098,p[2][2]-.065),upper[-1]]
        grid(label+' ear | inset rose fold',34,10,lambda u,v: mix(spline(lower,u),spline(upper,u),v),inner_ear,c,flip=direction<0)
        stroke(label+' ear | luminous upper rim',[(x,y-.014,z,r) for (x,y,z),r in zip(upper,(.012,.045,.032,.002))],
               .03,ear_ridge,c,count=32)
    return skin,nail


def hair(root, scratch):
    c=collection('02 · Sculpted moon-white hair',root)
    palette = [
        ('F7ECF2','867FA9','FFFFFF'),('F9EAF1','9F92B7','FFF8F5'),
        ('DCD7F1','6C638A','F5EDFF'),('ECE5F0','8D83A5','FFF5E7')
    ]
    mats=[]
    for n,(body,shade,hilite) in enumerate(palette):
        def paint(u,v):
            a=TAU*u
            front = .5-.5*sin(a)
            light = smooth(.14,.95,front)
            t = mix(rgb(shade),rgb(body),light)
            g = .12*sin(64*a+3.3*v)+.08*sin(103*a+5*v)+.04*sin(169*a+4*v)
            crest=exp(-((front-.93)/.15)**2)
            return mix(t,rgb(hilite),clamp(.48*crest+g+.34*smooth(.81,1,v)))
        tex=image(f'0{3+n} Pearlescent strand glaze {n+1}',256,128,paint,scratch)
        mats.append(material(f'Moon-white silk | tonal ribbon {n+1}',texture=tex,rough=.39,coat=.16))

    crown = material('Moon-white silk | faded lavender undercoat','B9AED4',rough=.48)
    satin = material('Moon-white silk | flyaway sheen','F7EAF7',rough=.4)

    def cap(u,v):
        a=TAU*u
        # Bring the hairline behind the circlet at the brow, leaving long sideburns and nape.
        end=1.03+1.50*(1-cos(a))/2
        p=mix(.00002,end,v)
        return (.21+1.105*sin(p)*sin(a)-.144*cos(p),
                .145-.829*sin(p)*cos(a),
                3.943+1.025*cos(p)+.097*sin(p)*sin(a))
    grid('Scalp | full stylized crown and nape',96,44,cap,crown,c,flip=True)

    gestural = [
        # Backbone, crosswise half-width, depth. Smaller waves overlap at the nape.
        ('High crest | outer windswept spike',2,[(.74,.22,4.34,.40,.48),(.89,.15,4.82,.45,.38),(.80,.15,5.25,.36,.25),(.56,.19,5.64,.20,.14),(.16,.27,5.99,.052,.04),(.02,.30,6.06,.002,.003)]),
        ('Crest | arcing moon ribbon',0,[(.49,-.035,4.59,.43,.42),(.18,-.086,5.014,.38,.32),(-.22,-.016,5.416,.25,.185),(-.72,.09,5.56,.11,.08),(-1.09,.16,5.48,.003,.003)]),
        ('Crest | back swept temple',1,[(.20,.46,4.63,.40,.345),(-.27,.41,5.064,.43,.29),(-.84,.32,5.15,.33,.23),(-1.43,.30,4.95,.208,.135),(-1.97,.23,4.947,.046,.039),(-2.20,.18,5.175,.003,.003)]),
        ('Cascade | high curling sweep',1,[(.13,-.08,4.59,.49,.43),(-.37,-.14,4.95,.45,.34),(-.88,-.11,4.991,.29,.255),(-1.49,-.085,4.79,.181,.151),(-1.97,-.063,4.812,.084,.085),(-2.198,-.019,5.045,.04,.038),(-2.154,.07,5.306,.002,.003)]),
        ('Cascade | wide left temple',2,[(.38,-.045,4.49,.47,.435),(-.23,-.224,4.70,.47,.361),(-.79,-.205,4.65,.43,.285),(-1.285,-.13,4.36,.355,.195),(-1.859,-.078,4.246,.138,.117),(-2.27,-.015,4.427,.057,.063),(-2.384,.04,4.627,.002,.003)]),
        ('Cascade | overlit top layer',0,[(.218,-.297,4.577,.34,.25),(-.23,-.397,4.837,.328,.19),(-.798,-.339,4.74,.255,.164),(-1.339,-.292,4.409,.141,.099),(-1.833,-.183,4.32,.074,.048),(-2.051,-.079,4.35,.002,.003)]),
        ('Cascade | lower turning lock',3,[(.185,.06,4.424,.42,.34),(-.408,-.01,4.417,.415,.314),(-.885,.033,4.188,.399,.228),(-1.307,.104,3.92,.261,.143),(-1.734,.14,3.91,.121,.092),(-2.061,.12,4.04,.002,.002)]),
        ('Right crest | upward flick',3,[(.79,.221,4.37,.37,.392),(1.185,.153,4.433,.305,.296),(1.452,.149,4.605,.244,.191),(1.478,.273,4.99,.123,.093),(1.383,.293,5.314,.003,.003)]),
        ('Right temple | turned wave',0,[(.82,-.107,4.361,.297,.326),(1.244,-.253,4.322,.267,.279),(1.467,-.172,4.24,.245,.178),(1.669,.048,4.355,.138,.106),(1.837,.16,4.575,.003,.003)]),
        ('Right temple | returning curl',2,[(.994,.132,4.31,.293,.277),(1.351,.09,4.054,.302,.233),(1.582,.128,3.868,.221,.162),(1.545,.28,3.647,.122,.073),(1.375,.35,3.60,.002,.003)]),
        ('Face frame | left split fringe',0,[(.06,-.41,4.492,.143,.161),(-.204,-.59,4.366,.155,.132),(-.52,-.601,4.155,.138,.10),(-.741,-.507,3.91,.104,.074),(-.884,-.434,3.642,.075,.05),(-1.13,-.36,3.482,.039,.037),(-1.164,-.23,3.305,.002,.003)]),
        ('Face frame | left outward hook',1,[(-.407,-.383,4.267,.131,.116),(-.69,-.445,4.031,.126,.089),(-.907,-.414,3.909,.089,.065),(-1.135,-.273,3.854,.047,.046),(-1.257,-.157,3.931,.002,.003)]),
        ('Face frame | right curtain',0,[(.668,-.337,4.47,.169,.145),(.941,-.463,4.267,.184,.146),(1.087,-.459,4.026,.144,.101),(1.133,-.46,3.74,.096,.06),(1.215,-.397,3.51,.063,.043),(1.392,-.289,3.392,.002,.003)]),
        ('Face frame | right petal',1,[(.884,-.314,4.347,.13,.117),(1.108,-.368,4.113,.13,.094),(1.22,-.355,3.858,.085,.064),(1.255,-.268,3.678,.056,.032),(1.399,-.18,3.574,.002,.003)]),
        ('Nape | right curl',3,[(1.006,.294,3.961,.187,.222),(1.188,.359,3.628,.209,.204),(1.128,.219,3.328,.133,.111),(.916,.162,3.171,.082,.049),(.872,.19,3.262,.002,.003)]),
        ('Nape | left curl',2,[(-.558,.298,3.982,.286,.275),(-.724,.324,3.655,.281,.244),(-.704,.242,3.342,.171,.112),(-.492,.207,3.204,.078,.066),(-.355,.244,3.201,.002,.003)]),
        ('Nape | side sweep under the left crest',3,[(-.44,.37,4.592,.29,.26),(-.696,.41,4.337,.256,.215),(-.806,.417,4.022,.224,.165),(-.901,.377,3.783,.117,.091),(-.998,.316,3.68,.002,.003)]),
        ('Nape | curling side sweep at the right temple',1,[(.881,.285,4.626,.276,.238),(1.042,.365,4.328,.244,.207),(1.184,.375,4.064,.206,.149),(1.229,.394,3.803,.114,.082),(1.118,.351,3.654,.001,.002)]),
    ]
    # On the reverse, the crown twists into clustered, petal-shaped ends instead of leaving a bald rear.
    for i in range(7):
        x=-.77+i*.307
        gestural.append((f'Nape | overlapping back wave {i+1}',(i*5)%4,
                         [(x*.64+.08,.694,4.689,.248,.232),
                          (x*.92,.855+.12*sin(PI*i/6),4.367,.255,.203),
                          (x-.084,.912-.06*abs(i-3),3.893,.219,.164),
                          (x-.002,.749,3.486+.049*abs(i-3),.149,.104),
                          (x+.159,.605,3.244+.084*abs(i-3),.073,.055),
                          (x+.235,.55,3.276+.092*abs(i-3),.002,.003)]))
    for i, (name,p) in enumerate((
        ('Nape | low back wave sweeping left',[(.81,.67,3.91,.222,.169),(.51,.81,3.64,.225,.161),
                        (.20,.799,3.335,.177,.125),(-.113,.721,3.157,.139,.084),(-.458,.603,3.133,.086,.049),(-.592,.48,3.23,.002,.003)]),
        ('Nape | fine back wave sweeping left',[(.53,.81,3.74,.148,.122),(.222,.851,3.565,.179,.129),
                        (-.016,.826,3.397,.144,.105),(-.373,.778,3.269,.107,.081),(-.639,.666,3.288,.057,.032),(-.755,.558,3.41,.002,.003)]),
        ('Nape | right low back wave crossing',[(.973,.599,3.835,.213,.141),(.851,.721,3.552,.162,.137),
                        (.64,.727,3.27,.147,.101),(.384,.605,3.075,.079,.049),(.225,.494,3.097,.002,.003)]),
        ('Nape | tucked back curl on the temple',[(.057,.833,3.784,.188,.127),(-.298,.838,3.578,.168,.126),
                        (-.601,.726,3.479,.148,.128),(-.858,.526,3.436,.10,.079),(-.973,.382,3.528,.002,.003)]))):
        gestural.append((name,(i+2)%4,p))
    for name,i,p in gestural:
        sweep(name,p,mats[i],c,count=66,sides=26,ribbon=.14)
        # Two fine relief strands follow the same sculpted wave toward its taper.
        direction=-1 if 'back wave' in name else 1
        for k in (-.43,.43):
            pts=[]
            for j in range(23):
                t=.12+.83*j/22
                x,y,z,w,d=spline(p,t)
                tangent=Vector(spline(p,t+.001)[:3])-Vector(spline(p,t-.001)[:3])
                a=Vector((0,1,0)).cross(tangent.normalized()).normalized()
                vec=Vector((x,y-direction*d*.82,z))+a*w*k
                pts.append((*vec,.002+.006*sin(PI*j/22)**.55))
            stroke(name+' | polished filament',pts,.006,satin,c,count=46,sides=6)
