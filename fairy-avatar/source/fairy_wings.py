"""Four individually shaped, biconvex wing membranes and golden vein inlays."""

import random

from fairy_geometry import *


def build_wings(root, gold, scratch):
    c=collection('06 · Four luminous golden wings',root)
    mount=material('Wings | antique-gold rooted hinge','D8A85C',metal=.47,rough=.36,glow=.15)
    thread=material('Wings | inner honey-gold cartilage','F9C777',rough=.58,glow=.36)
    rim=material('Wings | luminous gold filigree','FFD995',rough=.56,glow=.94)
    opal=material('Wings | tiny warm opaline eyespots','FFF5DB',rough=.43,glow=1.25)
    gems=material('Wings | moonstone hinge cabochon','7FB8AB',metal=.18,rough=.30,glow=.21,coat=.20)
    wing_palette=(
        ('Upper', (.0,.13,.26,.45,.67,1.), ('699E9A','92C8AD','E0C27B','FFC16B','FFCC79','FFC66D')),
        ('Lower', (.0,.14,.30,.51,.73,1.), ('6AB3AA','ABD6B7','E3C275','FFCD79','FFD483','FFC980')))
    wing_mats={}
    rng=random.Random(4131)

    def hash_cell(i,j):
        x=sin(i*159.313+j*433.117)*43758.5453
        return x-math.floor(x)

    def dust(u,v,nu,nv):
        i,j=math.floor(u*nu),math.floor(v*nv)
        dx=u*nu-i-.26-.50*hash_cell(i+11,j)
        dy=v*nv-j-.22-.55*hash_cell(i,j-13)
        s=.71+.39*hash_cell(i-7,j+3)
        return exp(-((dx*dx+dy*dy)/(.013*s)))*s

    for label,offset,colors in wing_palette:
        keys=list(zip(offset,map(rgb,colors)))
        def art(u,v):
            w=abs(2*v-1)
            edge=smooth(.82,1.,w)
            rip=sin(TAU*(u*4+v*.93)+.49*sin(11*u+v))*sin(v*10+u*5)
            st=exp(-(sin(TAU*(v*5.2+.67*u*u+u*.44+.26*sin(v*6)*u))/.18)**2)
            dots=dust(u,v,37,19)+.65*dust(u,v,57,31)
            radiance=.07+edge*.21+.13*st+.72*clamp(dots)
            body=mix(stops(u,keys),rgb('FFF6D6'),clamp(radiance+.09*rip))
            alpha=clamp(.19+.36*smooth(.0,.6,u)+.09*rip+.19*edge+.08*st+.52*dots)
            return (*body,alpha)
        tex=image(f'13 {label} wings | amber celluloid RGBA',768,384,art,scratch)
        wing_mats[label]=material(f'{label} wings | double-sided translucent gold',texture=tex,emit=tex,
                                  glow=.92 if label=='Upper' else 1.03,alpha=True,rough=.51)

    datasets = [
        ('Upper left','Upper',-1, .153,[
            (.33,.51,2.573,.045),(.80,.65,2.717,.202),(1.34,.775,2.956,.285),
            (1.87,.885,3.257,.361),(2.28,.985,3.533,.268),(2.597,1.05,3.761,.002)]),
        ('Upper right','Upper',1, -.014,[
            (.33,.54,2.60,.041),(.79,.695,2.70,.181),(1.33,.81,2.88,.268),
            (1.83,.905,3.122,.323),(2.24,1.0,3.365,.231),(2.508,1.03,3.569,.002)]),
        ('Lower left','Lower',-1, .032,[
            (.29,.51,2.478,.041),(.713,.725,2.46,.146),(1.20,.835,2.49,.222),
            (1.665,.905,2.615,.238),(2.029,.964,2.75,.181),(2.326,.983,2.935,.002)]),
        ('Lower right','Lower',1, -.088,[
            (.30,.533,2.482,.041),(.717,.693,2.45,.144),(1.19,.816,2.424,.209),
            (1.602,.946,2.488,.221),(1.969,1.031,2.611,.149),(2.237,1.067,2.775,.002)])]

    for label,pair,sign,skew,pts in datasets:
        def wing(u,v):
            x,y,z,d=spline(pts,u)
            d+=.075*smooth(.77,.90,u)*sqrt(max(0,1-u)/.23)
            f=2*v-1
            x+=f*d*(.24+.19*u)+skew*u*u
            z+=f*d*(1+.18*f*sin(u*PI))
            y+=.12*f*f*sin(PI*u)+.07*sin(PI*u)*f
            y+=.023*sin(4*PI*u+f*2.7)*f*f*sin(PI*u)
            z+=.016*sin(TAU*(u*2.2+v*.48))*f**4*sin(PI*u)
            return sign*x,y,z

        grid(label+' · translucent curved membrane',104,44,wing,wing_mats[pair],c,flip=sign<0)
        for side in (0.,1.):
            out=[(*wing(i/58,side),.0025+.0095*sin(PI*i/58)**.76) for i in range(59)]
            stroke(label+' · delicate glowing edge',out,.009,rim,c,count=70,sides=8)
        main=[(*wing(i/45,.52+.089*sin(PI*i/45)),.003+.013*(1-i/45)**.75) for i in range(46)]
        stroke(label+' · center gold spar',main,.009,thread,c,count=58,sides=8)
        for j in range(5):
            for k in (-1,1):
                start=.13+j*.113
                finish=min(.99,start+.29-.032*j)
                end=.975 if k>0 else .025
                q=[]
                for step in range(17):
                    f=step/16
                    uu=mix(start,finish,f)
                    vv=mix(.52+.087*sin(PI*uu),end,f**1.43)
                    q.append((*wing(uu,vv),.0014+(.0054-.00035*j)*(1-f)**.7))
                stroke(label+' · curved branch vein',q,.003,thread if j%2 else rim,c,count=24,sides=6)
        for i in range(23):
            u=rng.uniform(.31,.91)
            v=rng.uniform(.08,.92)
            x,y,z=wing(u,v)
            r=rng.uniform(.0045,.0125)
            ellipsoid(label+' · fine opal eyespot',(x,y-.002,z),(r,r*.73,r),
                      opal,c,segments=10,rings=6)
    for sign in (-1,1):
        ellipsoid('Wing roots · bronze shoulder socket',(sign*.349,.572,2.63),(.181,.134,.218),mount,c)
        ellipsoid('Wing roots · fine gold hinge bezel',(sign*.365,.668,2.643),(.145,.055,.169),gold['edge'],c)
        ellipsoid('Wing roots · oval blue-green opal',(sign*.365,.705,2.643),(.105,.046,.128),gems,c)
        for i in range(8):
            a=TAU*i/8
            ellipsoid('Wing roots · filigree prong',(sign*.365+.123*cos(a),.702,2.643+.147*sin(a)),
                      (.027,.025,.026),gold['gold'],c,segments=14,rings=8)
