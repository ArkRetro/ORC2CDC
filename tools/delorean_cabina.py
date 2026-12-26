"""Habitáculo de la máquina del tiempo. Coordenadas ORD7, morro en -Z."""
import math
import numpy as np
from PIL import Image, ImageDraw
import fuentes
import conv_stl_coche as native
import vq

CABIN = 13
WHEEL = 1
HUB = np.array([-.345, .530, -.281])


ASIENTO = (-.040, -.180, .055, 1.0)  # KT2 aplica X en espejo al acompañante.


def instruments(model):
    im = Image.new("RGB", (512,512), "#343537")
    d = ImageDraw.Draw(im)
    def label(x,y,s,size=10,color='#ddded4',bold=False):
        # Solo la DejaVu Sans Bold del paquete (tools/fuentes.py): ninguna fuente del sistema.
        d.text((x,y),s,font=fuentes.cargar('DejaVuSans-Bold.ttf',size),fill=color,anchor='mm')
    def bezel(box):
        x,y,X,Y=box
        d.rounded_rectangle(box,4,fill='#60605c',outline='#92918a',width=2)
        d.rounded_rectangle((x+4,y+4,X-4,Y-4),3,fill='#181b1a',outline='#30312f')
        for u in (x+5,X-5):
            for v in (y+5,Y-5):
                d.ellipse((u-2,v-2,u+2,v+2),fill='#999992',outline='#3c3b39')
    def dial(x,y,r,legend,limit):
        d.ellipse((x-r,y-r,x+r,y+r),fill='#121717',outline='#575b57',width=2)
        for k in range(31):
            a=math.radians(136+268*k/30)
            def pt(rad): return x+rad*math.cos(a),y+rad*math.sin(a)
            d.line((pt(r-3),pt(r-(8 if k%5==0 else 5))),fill='#d8d6bc')
            if k%5==0:
                u,v=pt(r-14);label(u,v,str(round(limit*k/30)),8)
        d.line(((x,y),(x-r*.61,y+r*.25)),fill='#df8462',width=2)
        d.ellipse((x-3,y-3,x+3,y+3),fill='#8f8c7c')
        label(x,y+r*.53,legend,8)
    bezel((0,0,295,99))
    dial(103,48,42,'MPH',85);dial(199,48,40,'RPM x1000',8)
    for x,y in [(33,28),(33,68),(263,28),(263,68)]: dial(x,y,16,'',6)
    bezel((0,104,295,147))
    for x in (24,272):
        d.ellipse((x-12,112,x+12,136),fill='#525655',outline='#9b9f95',width=2)
        d.ellipse((x-8,116,x+8,132),fill='#202422')
    d.rectangle((47,112,245,126),fill='#141d1b',outline='#717873')
    label(147,118,'FM   88   92   96   100   104   108',9,'#b9beaa')
    for x in range(55,240,26): d.rectangle((x,131,x+18,138),fill='#474b47',outline='#77796f')
    bezel((0,152,295,315))
    rows=[('OCT 21 2015 04 29','DESTINATION TIME','#ff5840'),
          ('OCT 26 1985 01 22','PRESENT TIME','#74ed72'),
          ('OCT 26 1985 01 21','LAST TIME DEPARTED','#ffb54b')]
    for j,(date,caption,col) in enumerate(rows):
        y=157+51*j
        for x,w,header,val in zip((10,65,112,182,237),(47,40,62,47,45),('MONTH','DAY','YEAR','HOUR','MIN'),date.split()):
            d.rectangle((x,y+10,x+w,y+33),fill='#141712',outline='#4c4941')
            label(x+w/2,y+5,header,8)
            label(x+w/2,y+22,val,20,col,True)
        label(148,y+41,caption,10,'#e1dccc',True)
    bezel((304,0,508,98))
    dial(345,49,32,'TEMP',80);dial(418,49,32,'VOLTS',16)
    d.rectangle((457,22,497,76),fill='#e3d6af',outline='#85847b',width=3)
    d.line((475,70,485,36),fill='#6f3022',width=2)
    bezel((307,108,402,228))
    for j in range(4):
        for i in range(3):
            x,y=318+i*24,119+j*23
            d.rectangle((x,y,x+18,y+16),fill='#75776c',outline='#aaa99e')
            label(x+9,y+8,'123456789*0#'[3*j+i],13,'#161b18',True)
    # Vinilo de grano fino y costura prensada; el atlas se comparte entre ambas puertas.
    rng=np.random.default_rng(1985)
    grain=rng.normal(0,2.1,(112,256))
    ramp=67+9*np.cos(np.linspace(-.8,2.2,112))[:,None]+grain
    leather=np.stack([ramp+2,ramp+1,ramp],axis=2).astype('uint8')
    im.paste(Image.fromarray(leather),(0,392))
    d.line((2,477,253,477),fill='#373737',width=2)
    d.line((2,479,253,479),fill='#535353')
    # Placa de la palanca y fuelle concéntrico.
    d.rounded_rectangle((310,245,446,315),8,fill='#696962',outline='#92938b',width=2)
    for k in range(5):
        d.rounded_rectangle((329+k*4,252+k*3,426-k*4,307-k*3),6,
                            fill='#343633',outline='#51524c')
    # Se dibuja a 512 y se guarda a 256x256 VQ (18 KB de VRAM en vez de 66): las
    # coordenadas de textura van normalizadas, así que los rectángulos no cambian.
    rgba=np.asarray(im.convert('RGBA').resize((256,256),Image.Resampling.LANCZOS))
    data,_=vq.codifica(rgba,1,tiempo=float('inf'))
    return model.textura('instrumentos',256,256,(255<<16)|0x101,0,data)


def build(model,pivots,ratio,luz=None):
    atlas=instruments(model)
    def quad(points,color,piece=CABIN,rect=None):
        uv=None
        if rect:
            x,y,X,Y=rect
            uv=[((u+.5)/512,(v+.5)/512) for u,v in ((x,y),(X,y),(X,Y),(x,Y))]
        native._cuad(model,0,atlas if rect else -1,points,color,uv,pieza=piece)
    def housing(x0,x1,y0,y1,z,deep,color,rect=None,tilt=.02,piece=CABIN):
        a,b,c,d=[(x0,y1,z-tilt),(x1,y1,z-tilt),(x1,y0,z),(x0,y0,z)]
        back=np.array([a,b,c,d])-[0,0,deep]
        quad([a,b,c,d],0xffffffff if rect else color,piece,rect)
        for i,tone in enumerate((1.17,.77,.57,.84)):
            if i==2 and piece==CABIN: continue      # (la cara de abajo: desde el ojo, a la altura de la cabeza, no se ve)
            j=(i+1)%4
            rgb=[min(255,int(((color>>shift)&255)*tone)) for shift in (16,8,0)]
            quad([[a,b,c,d][i],back[i],back[j],[a,b,c,d][j]],0xff000000|(rgb[0]<<16)|(rgb[1]<<8)|rgb[2],piece)
    def tube(path,r,color,piece=CABIN,count=6,closed=False):
        # Menos lados en el ligero (el de carrera): un tubo fino se lee igual con tres o cuatro.
        count=max(3,count-(1 if ratio==1 else 2))
        path=np.array(path,float)
        tangent=(np.roll(path,-1,0)-np.roll(path,1,0)) if closed else np.gradient(path,axis=0)
        tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
        ref=np.eye(3)[np.argmin(np.max(abs(tangent),axis=0))]
        u=np.cross(tangent,ref);u/=np.linalg.norm(u,axis=1,keepdims=True)
        v=np.cross(tangent,u)
        rgb=np.array([(color>>shift)&255 for shift in (16,8,0)])
        def edge(t):
            n=u*np.cos(t)+v*np.sin(t)
            p=path+r*n
            shade=np.clip(.76+.26*(n @ [-.42,.82,.39]),.48,1.05)
            c=(shade[:,None]*rgb).astype(np.uint32)
            tint=0xff000000|(c[:,0]<<16)|(c[:,1]<<8)|c[:,2]
            return (np.vstack([p,p[0]]),np.r_[tint,tint[0]]) if closed else (p,tint)
        for j in range(count):
            a,ca=edge(2*np.pi*j/count);b,cb=edge(2*np.pi*(j+1)/count)
            model.malla(0,-1,np.stack((a,b),1).reshape(-1,3),np.stack((ca,cb),1).ravel(),pieza=piece)
    # Salpicadero debajo del borde inferior del parabrisas y visera sobre el cuadro.
    def padded(x0,x1,profile):
        for (y,z),(Y,Z) in zip(profile,profile[1:]):
            quad([(x0,Y,Z),(x1,Y,Z),(x1,y,z),(x0,y,z)],0xffffffff,
                 rect=(2,393,253,500))
    padded(-.71,.71,[(.445,-.626),(.474,-.581),(.652,-.564),
                       (.691,-.573),(.711,-.595),(.721,-.644),(.708,-.805)])
    # La guantera queda embutida en el lado derecho del salpicadero.
    housing(.209,.649,.493,.627,-.565,.014,0xff50514e,tilt=-.012)
    housing(.387,.460,.597,.608,-.548,.012,0xff30312f,tilt=0)
    for sign in (-1,1):
        outline=[(.48,.642),(.56,.626),(.625,.636),(.681,.677),(.703,.701)]
        for (y,x),(Y,X) in zip(outline,outline[1:]):
            quad([(sign*X,Y,-.50),(sign*X,Y,.49),(sign*x,y,.49),(sign*x,y,-.50)],
                 0xffffffff,rect=(2,393,253,500))
        quad([(sign*.642,.48,-.5),(sign*.642,.48,.49),(sign*.665,.23,.49),
              (sign*.665,.23,-.5)],0xff464746)
        tube([(sign*.632,.463,-.22),(sign*.596,.477,-.16),
              (sign*.591,.478,.19),(sign*.631,.454,.26)],.026,0xff53544f,count=6)
        quad([(sign*.09,.207,-.66),(sign*.67,.219,-.66),(sign*.66,.219,.46),
              (sign*.09,.207,.46)],0xff393a37)
    padded(-.603,-.100,[(.746,-.548),(.755,-.505),(.772,-.508),(.784,-.54),(.773,-.685)])
    housing(-.586,-.115,.557,.751,-.541,.145,0xff454644,(0,0,295,99))
    housing(-.125,.177,.663,.733,-.530,.11,0xff434542,(0,104,295,147))
    housing(-.139,.183,.487,.660,-.480,.123,0xff696962,(0,152,295,315),.043)
    housing(-.090,-.004,.378,.486,-.454,.07,0xff54564f,(307,108,402,228))
    housing(.235,.625,.684,.780,-.579,.1,0xff73736d,(304,0,508,98))
    # Cubrir la cara de la consola y bajar los mazos hasta el túnel central.
    housing(-.094,.108,.216,.327,.055,.49,0xff494a46,tilt=.045)
    for j,col in enumerate((0xffad3932,0xffc7a746,0xff425f86,0xff4b5851)):
        k=.008*j
        tube([(.16+k,.743,-.632),(.215+k,.694,-.561),(.206+k,.575,-.497),
              (.185+k,.447,-.443),(.140+k,.339,-.359),(.108+k,.322,-.225),
              (.113+k,.321,-.074)],.0037,col,count=4)
        tube([(.339+k,.768,-.659),(.533+k,.785,-.673),(.644+k,.700,-.594),
              (.672+k,.579,-.546),(.682+k,.455,-.488)],.0041,col,count=4)
    for x in (.19,.215):
        housing(x,x+.012,.713,.728,-.575,.035,0xff40413f)
    # Fuelle de cambio y caja del mando entre los asientos.
    quad([(-.066,.328,-.359),(.085,.328,-.359),(.085,.328,-.167),(-.066,.328,-.167)],
         0xffffffff,rect=(310,245,446,315))
    housing(-.076,.103,.288,.344,.22,.20,0xff555750,tilt=0)
    arch=[(-.050,.345),(-.050,.375),(-.04,.399),(-.02,.413),(.01,.418),
          (.041,.413),(.061,.396),(.070,.372),(.070,.345)]
    for (x,y),(X,Y) in zip(arch,arch[1:]):
        quad([(x,y,.046),(X,Y,.046),(X,Y,.14),(x,y,.14)],0xff777b76)
    for z in (.047,.138):
        tube([(x,y,z) for x,y in arch],.004,0xffb3b5ab,count=4)
    for x,col in ((-.05,0xffa03829),(.061,0xff366751)):
        housing(x-.009,x+.009,.345,.356,.193,.018,col,tilt=0)
    tube([(.035,.321,-.257),(.038,.409,-.281),(.040,.452,-.30)],.012,0xff333534)
    housing(.016,.064,.441,.477,-.280,.036,0xff353735)
    # Testigos opacos autoiluminados de la consola. KIT1 modula su color en carrera.
    housing(.010,.160,.460,.482,-.480,.018,0xff383838,tilt=.003)
    for j in range(8):
        x=.018+.017*j
        color=0xff52de83 if j<6 else (0xffffac37 if j==6 else 0xff8fdcff)
        lamp=[(x,.477,-.477),(x+.012,.477,-.477),(x+.012,.467,-.472),(x,.467,-.472)]
        # Apagados (barra vacía) quedan a media luz: en carrera los testigos siempre están vivos.
        apagado=0xff000000|((color>>2)&0x3f3f3f)+0x1a1a1a
        native._cuad(model,0,-1,lamp,apagado,pieza=CABIN,
                     kit=([120+j]*4,[255]*4,color,apagado))
    # Fila de pilotos que parpadean sobre los circuitos temporales (canales 96..101, siempre en carrera).
    for j,color in enumerate((0xffff4a30,0xff5cf070,0xffffb040,0xffff4a30,0xff5cf070,0xffffb040)):
        x=-.110+.045*j
        lamp=[(x,.676,-.493),(x+.026,.676,-.493),(x+.026,.664,-.488),(x,.664,-.488)]
        native._cuad(model,0,-1,lamp,0xff2a2522,pieza=CABIN,kit=([96+j]*4,[255]*4,color,0xff2a2522))
    # Testigo de freno delante del conductor (desde la vista 1 no se ve la zaga): rojo con el freno (grupo G_FRENO).
    # En la cara del borde de la visera que mira al conductor, a la derecha del aro (antes quedaba dentro de la visera).
    quad([(-.255,.771,-.5025),(-.165,.771,-.5025),(-.165,.754,-.5025),(-.255,.754,-.5025)],0xff2b2422)
    native._cuad(model,0,-1,[(-.248,.768,-.5015),(-.172,.768,-.5015),(-.172,.757,-.5015),(-.248,.757,-.5015)],
                 0xffff2a18,pieza=CABIN,grupo=native.G_FRENO)
    # Suelo, túnel, reposapiés y pedales: desde el ojo de la vista 1 ya no se ve la carretera bajo el salpicadero.
    suelo=0xff262725
    for x0,x1 in ((-.70,-.09),(.09,.70)):
        quad([(x0,.205,-.66),(x1,.205,-.66),(x1,.33,-.88),(x0,.33,-.88)],suelo)       # reposapiés inclinado
        quad([(x0,.33,-.88),(x1,.33,-.88),(x1,.47,-.86),(x0,.47,-.86)],0xff1e1f1d)   # mamparo bajo el salpicadero
        quad([(x0,.445,-.86),(x1,.445,-.86),(x1,.445,-.62),(x0,.445,-.62)],0xff2c2d2a)   # (bajos del salpicadero)
    housing(-.09,.09,.205,.36,-.10,.78,0xff30312e,tilt=0)            # el túnel central
    for x in (-.47,-.38,-.29)[:3 if ratio==1 else 0]:                # pedales (ronda 14: en el ligero, no se ven desde el ojo)
        housing(x,x+.055,.25,.32,-.70,.02,0xff3a3b38,tilt=.03)
    # Pilotos de servicio en el lateral del teclado, visibles también en carretera.
    for j,color in enumerate((0xfffcab3d,0xff8aea6d,0xfff55b3d)):
        y=.446-j*.019
        lamp=[(-.104,y,-.449),(-.093,y,-.449),(-.093,y-.011,-.449),(-.104,y-.011,-.449)]
        native._cuad(model,0,-1,lamp,0xff452e25,pieza=CABIN,
                     kit=([112+j]*4,[255]*4,color,0xff452e25))
    # Tres ramas del condensador en el mamparo, visibles a través del cristal.
    for x,y in [(-.060,.805),(.060,.805),(0,.642)]:
        dx,dy=x,y-.733
        length=math.hypot(dx,dy)
        a,b=.006*dy/length,-.006*dx/length
        lamp=[(-a,.733-b,.50),(a,.733+b,.50),(x+a,y+b,.50),(x-a,y-b,.50)]
        for piece in (0,CABIN):
            native._cuad(model,0,-1,lamp,0xff657568,pieza=piece,
                         kit=([127]*4,[255]*4,0xffe8fffc,0xff657568))
    # Columna fija y volante local a ANI1. El aro anterior estaba unos 30 cm más adelantado.
    pivots[WHEEL,:3]=HUB
    tube([(-.345,.646,-.554),(-.345,.596,-.410),HUB],.032,0xff444640,count=8)
    t=np.linspace(0,2*np.pi,20 if ratio==1 else 16,endpoint=False)
    ring=np.column_stack((.165*np.cos(t),.163*np.sin(t),-.036*np.sin(t)))
    tube(ring,.0155,0xff444744,WHEEL,6,True)
    for sign in (-1,1):
        quad([(sign*.054,.008,.001),(sign*.159,.034,-.007),
              (sign*.158,.009,-.002),(sign*.049,-.031,.006)],0xff464845,WHEEL)
    quad([(-.028,-.028,.007),(.028,-.028,.007),(.015,-.156,.035),(-.015,-.156,.035)],0xff414440,WHEEL)
    housing(-.065,.065,-.038,.037,.020,.032,0xff474946,tilt=.008,piece=WHEEL)
    # Marcos del parabrisas, techo y ventanillas vistos desde dentro (vista 1; ronda 4). Las cotas son las de la luna
    # del exterior (delorean_exterior.windshield: muy tumbada, unos 66 grados desde la vertical) un centimetro hacia
    # dentro. Negro mate; el cristal, una sola capa translucida casi sin tinte (lista 2) con algo mas de luz arriba.
    luna=[(.24,.518,1.062),(.40,.575,.986),(.59,.652,.892),(.84,.725,.797)]
    negro=0xff1b1c1c
    cristal=[]
    for z,x,y in luna:
        cristal+= [(-x,y-.012,-z+.004),(x,y-.012,-z+.004)]   # (ronda 12: hasta el montante, sin rendija)
    alfa=[0x30,0x30,0x26,0x26,0x1e,0x1e,0x18,0x18]
    model.malla(2,-1,np.array(cristal),[(a<<24)|0x8a9690 for a in alfa],pieza=CABIN)
    for sign in (-1,1):
        # Montante A: cara interior y canto, de la base del parabrisas al techo.
        fuera=[(sign*x,y-.012,-z) for z,x,y in luna][::-1]
        dentro=[(sign*(x-.045),y-.03,-z+.025) for z,x,y in luna][::-1]
        tira=[v for par in zip(fuera,dentro) for v in par]
        model.malla(0,-1,np.array(tira),negro,pieza=CABIN)
        # Marco de la puerta de ala de gaviota: borde superior (riel del techo), alfeizar y la ventanilla practicable.
        sec=[(-.74,.794,.806),(-.40,.790,.935),(-.08,.790,1.075),(.47,.790,1.090),(.623,.795,1.025)]   # (ronda 6: la ventanilla de delorean_exterior.side_glass)
        px=lambda z,y,d=0.0: (sign*(.801-.81*(y-.79)-.02-d),y,z)
        riel=[v for z,b0,t0 in sec for v in (px(z,t0),px(z,t0-.045,.03))]
        model.malla(0,-1,np.array(riel),negro,pieza=CABIN)
        sill=[v for z,b0,t0 in sec for v in (px(z,b0+.025),px(z,b0-.02,.05))]
        model.malla(0,-1,np.array(sill),0xff2a2b2a,pieza=CABIN)
        native._cuad(model,0,-1,[px(.47,.80),px(.47,1.04),px(.43,1.045),px(.43,.80)],negro,pieza=CABIN)   # el montante B
        corredera=[px(-.36,.80),px(-.12,.889),px(.13,.913),px(.335,.912),px(.40,.893),px(.47,.80)]
        tira=[v for q in corredera for v in (q,(q[0],q[1]+.012,q[2]))]
        model.malla(0,-1,np.array(tira),0xff3a3c3c,pieza=CABIN)    # el marco de la ventanilla pequena
        lateral=[v for z,b0,t0 in sec for v in (px(z,b0-.005,-.01),px(z,t0+.005,-.01))]   # (ronda 12: de marco a marco, sin rendijas)
        model.malla(2,-1,np.array(lateral),0x1e8a9690,pieza=CABIN)  # el cristal lateral, apenas tintado
        # (ronda 12, pedido: "parece que las puertas estén abiertas") la cabina cerrada: el panel de la puerta del suelo
        # al alféizar, de la mampara del salpicadero hasta detrás del asiento, y el marco entre el montante A y la
        # ventanilla (por ahí se veía la carretera). Delante, el panel llega hasta las esquinas del salpicadero.
        native._cuad(model,0,-1,[(sign*.735,.80,-.90),(sign*.735,.80,.70),(sign*.685,.19,.70),(sign*.685,.19,-.90)],0xff3a3b39,
                     pieza=CABIN)
        marco=[v for z,x,y in luna for v in ((sign*x,y-.012,-z),px(-z,y))]
        model.malla(0,-1,np.array(marco),negro,pieza=CABIN)
        # Y el montante por fuera, en el plano de la luna, 14 cm más allá del borde del cristal (entre cristal y montante
        # se colaba la vista de fuera).
        ala=[v for z,x,y in luna for v in ((sign*(x-.005),y-.012,-z+.002),(sign*(x+.14),y-.012,-z+.002))]
        model.malla(0,-1,np.array(ala),negro,pieza=CABIN)
    # Marco superior y techo (forro gris), parasoles y retrovisor; el borde inferior de la luna sobre el salpicadero.
    quad([(-.72,1.078,-.235),(.72,1.078,-.235),(.51,1.03,-.25),(-.51,1.03,-.25)],negro)   # (ronda 12: hasta el forro)
    quad([(-.72,1.075,.70),(.72,1.075,.70),(.72,1.072,-.36),(-.72,1.072,-.36)],0xff3c3d3b)   # (ronda 12: hasta el riel; solo vista 1)
    for x0,x1 in ((-.52,-.12),(.12,.52)):
        quad([(x0,1.064,-.08),(x1,1.064,-.08),(x1,1.058,-.23),(x0,1.058,-.23)],0xff4a4a46)   # (plegados)
    housing(-.08,.08,.99,1.022,-.300,.02,0xff1e1f1f,tilt=.008)
    quad([(-.074,1.018,-.2995),(.074,1.018,-.2995),(.074,.994,-.2995),(-.074,.994,-.2995)],0xff5d6670)
    housing(-.01,.01,1.02,1.05,-.29,.01,negro,tilt=0)
    quad([(-.725,.816,-.80),(.725,.816,-.80),(.71,.722,-.70),(-.71,.722,-.70)],negro)   # (ronda 6: hasta la base de la luna nueva)
    for x,col in ((-.037,0xff37986c),(.010,0xffb8372c),(.036,0xffbd3c31)):
        housing(x-.006,x+.006,-.002,.016,.026,.008,col,tilt=.002,piece=WHEEL)

    # En vista exterior el motor dibuja la pareja y oculta los nodos 1 y 13.
    # El aro exterior ocupa el mismo plano que el volante móvil de cabina.
    tube(HUB+ring[::2],.014,0xff444744,0,4,True)
    housing(-.403,-.287,.497,.559,-.265,.033,0xff474946,piece=0)
    for sign in (-1,1):
        quad(HUB+np.array([(sign*.051,.010,0),(sign*.158,.030,-.006),
                           (sign*.158,.009,0),(sign*.049,-.021,.005)]),
             0xff464845,0)
    housing(-.66,.65,.502,.698,-.588,.14,0xff6a6b68,piece=0)   # (ronda 12: más claro, de 0x51 a 0x6A)
    habitaculo_fuera(model,ratio,luz,quad,housing,tube)


def habitaculo_fuera(model,ratio,luz,quad,housing,tube):
    """(ronda 11, pedido del usuario: "falta todo el interior del coche") lo que se ve por los cristales desde fuera, en
    la pieza 0 (la vista 1 no la dibuja: allí va la cabina, pieza 13): cuadro con visera, consola de los circuitos
    temporales (la textura de la vista 1), túnel, paneles de las puertas, la caja del condensador tras los asientos con
    su Y luminosa, mazos de cables y pilotos. Los asientos son los del STL (conv_delorean). En el ligero, menos."""
    import delorean_luces as luces
    normal=ratio==1
    housing(-.139,.183,.487,.660,-.480,.123,0xff696962,(0,152,295,315),.043,piece=0) # circuitos temporales
    if normal:                      # (ronda 14: en el ligero, sin visera, cuadro ni tunel: pagan los brazos de las ruedas)
        housing(-.586,-.115,.700,.762,-.541,.10,0xff4a4b49,tilt=.03,piece=0)          # visera del cuadro
        housing(-.586,-.115,.557,.700,-.541,.02,0xff454644,(0,0,295,99),piece=0)     # el cuadro
        housing(-.09,.09,.205,.36,-.10,.78,0xff545552,tilt=0,piece=0)                 # túnel
        housing(-.076,.103,.288,.344,.22,.20,0xff555750,tilt=0,piece=0)              # caja del mando
        for sg in (-1,1):                                                           # paneles de las puertas
            quad([(sg*.70,.74,-.62),(sg*.70,.74,.45),(sg*.70,.26,.45),(sg*.70,.26,-.62)],0xff5a5b58,0)
            quad([(sg*.695,.56,-.55),(sg*.695,.56,.35),(sg*.695,.52,.35),(sg*.695,.52,-.55)],0xff2a2b2a,0)   # el reposabrazos
    # La caja del condensador entre los asientos, detrás (cara hacia delante), y su Y luminosa.
    housing(-.135,.135,.46,.82,.66,.05,0xff686a66,tilt=0,piece=0)
    quad([(-.12,.805,.6595),(.12,.805,.6595),(.12,.475,.6595),(-.12,.475,.6595)],0xff1d1f1e,0)
    if luz is not None:
        c=(0,.64,.655)
        for x,y in ((-.075,.775),(.075,.775),(0,.50)):
            d=np.array([x-c[0],y-c[1]]); d/=np.linalg.norm(d); n=np.array([-d[1],d[0]])*.011
            q=[(c[0]+n[0],c[1]+n[1],c[2]),(x+n[0],y+n[1],c[2]),(c[0]-n[0],c[1]-n[1],c[2]),(x-n[0],y-n[1],c[2])]
            luces.aditiva(model,luz,q,0xfff0fff8,canal=255,ganancia=[200]*4)                   # siempre
            luces.aditiva(model,luz,q,0xff90b8ff,canal=96,ganancia=[120]*4)                    # su chisporroteo
            n2=n*2.6
            halo=[(c[0]+n2[0],c[1]+n2[1],c[2]-.002),(x+n2[0],y+n2[1],c[2]-.002),(c[0]-n2[0],c[1]-n2[1],c[2]-.002),(x-n2[0],y-n2[1],c[2]-.002)]
            luces.aditiva(model,luz,halo,0xff4a70a8,grupo=native.G_NOCHE)                      # de noche, más
        # De noche, los circuitos temporales algo más vivos.
        luces.aditiva(model,luz,[(-.13,.655,-.474),(.175,.655,-.474),(-.13,.49,-.482),(.175,.49,-.482)],0xff5a3420,
                      grupo=native.G_NOCHE)
    # Pilotos de la consola (parpadeo del KIT 96..103, siempre en marcha).
    for j,color in enumerate((0xffff4a30,0xff5cf070,0xffffb040,0xff5cf070,0xffff4a30,0xff8fdcff)[:6 if normal else 3]):
        x=-.10+.04*j
        lamp=[(x,.47,-.474),(x+.02,.47,-.474),(x+.02,.458,-.470),(x,.458,-.470)]
        native._cuad(model,0,-1,lamp,0xff2a2522,pieza=0,kit=([97+j]*4,[255]*4,color,0xff2a2522))
    # Mazos de cables: por el túnel, tras los asientos hasta la caja y bajo el salpicadero. Colores sobrios.
    rutas=[[(-.05,.365,-.45),(-.05,.37,0.0),(-.06,.40,.45),(-.10,.55,.64)],
           [(.05,.365,-.45),(.05,.37,0.0),(.06,.40,.45),(.10,.55,.64)]]
    if normal:
        rutas+=[[(-.60,.47,-.53),(-.30,.47,-.50),(-.10,.42,-.47)],[(.62,.47,-.53),(.35,.47,-.50),(.17,.43,-.47)],
                [(-.45,.30,.62),(-.25,.34,.64),(-.14,.50,.66)],[(.45,.30,.62),(.25,.34,.64),(.14,.50,.66)]]
    for k,r in enumerate(rutas if normal else []):   # (en el ligero, sin mazos: no caben en los 8000 vértices)
        for j,col in enumerate((0xff6a2c26,0xff2e4560,0xff4f4f35)[:3 if normal else 1]):
            tube([(x+.009*j,y,z) for x,y,z in r],.006,col,piece=0,count=4 if normal else 3)
