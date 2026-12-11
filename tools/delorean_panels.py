"""Chapa exterior por secciones y arcos concéntricos a las ruedas del R2."""
import numpy as np


# Longitud, semianchura de la línea de cintura y altura del hombro.
STATIONS = np.array([
    (-2.23,.810,.596),(-2.10,.851,.657),(-1.85,.878,.688),
    (-1.43,.910,.728),(-1.03,.911,.748),(-.67,.889,.783),
    (0,.890,.791),(.63,.891,.799),(.86,.908,.805),
    (1.10,.918,.809),(1.54,.901,.802),(1.84,.869,.769),(2.00,.829,.694)])
AXLES = ((-1.425,.341),(1.080,.361))


def profile(z):
    width=np.interp(z,STATIONS[:,0],STATIONS[:,1])
    top=np.interp(z,STATIONS[:,0],STATIONS[:,2])
    return width,top


def replaces(points):
    x,y,z=points.T
    width,top=profile(z)
    flank=((z>STATIONS[0,0]) & (z<STATIONS[-1,0]) & (abs(x)>width-.105)
           & (y>.185) & (y<top+.012))
    sill=(abs(x)>.68)&(z>-1.055)&(z<.696)&(y>.10)&(y<.242)
    roof=(abs(x)<.546)&(z>-.237)&(z<.575)&(y>1.060)
    return flank|sill|roof


def astillas(points):
    """(ronda 5) caras del STL reducido que asoman por fuera de la chapa por secciones (mas de 2 cm fuera de la
    linea de cintura por debajo del techo, entre los extremos) o cuelgan bajo el estribo entre los pasos de rueda"""
    x,y,z=points.T
    width,top=profile(z)
    fuera=(z>STATIONS[0,0]+.05)&(z<STATIONS[-1,0]-.05)&(abs(x)>width+.02)&(y<top+.30)
    faldon=(abs(x)>.70)&(z>-1.0)&(z<.66)&(y<.15)
    return fuera|faldon


def emit(model, steel, ratio=1.0):
    # Puntos por arco y lados del mazo: menos en el ligero (el de carrera).
    arc=13 if ratio==1 else 9
    stations=list(STATIONS[:,0])+[-.655,-.646,.619,.628]
    for axle,radius in AXLES:
        stations.extend(axle+radius*np.cos(np.linspace(0,np.pi,arc)))
        stations.extend([axle-radius-.024,axle+radius+.024])
    z=np.unique(stations)
    width,top=profile(z)
    bottom=np.full(len(z),.218)
    for axle,radius in AXLES:
        distance=abs(z-axle)
        active=distance<=radius+1e-8
        bottom[active]=.33+np.sqrt(np.maximum(radius**2-distance[active]**2,0))
    def line(side,y,inset):
        return np.column_stack((side*(width-inset),y,z))

    # La moldura y los pliegues se cortan contra el paso de rueda; los puntos
    # repetidos en la parte vacía forman triángulos degenerados.
    for side in (-1,1):
        rows=[line(side,bottom,.017),
              line(side,np.maximum(bottom,.285),.009),
              line(side,np.maximum(bottom,.493),0),
              line(side,np.maximum(bottom,.523),0),
              line(side,np.maximum(bottom,.557),.002),
              line(side,top-.036,.047),
              line(side,top,.080),
              line(side,top+.001,.137)]
        # El hombro y la chapa vertical reciben diferente luz en la foto diurna.
        tones=[(54,73),(111,145),(45,51),(146,151),(151,178),(178,193),(193,182)]
        if ratio<1:
            # En el ligero la franja .523-.557 se une a la de encima (una tira menos por lado).
            del rows[4]
            tones=[(54,73),(111,145),(45,51),(146,178),(178,193),(193,182)]
        # Inclinaciones de cada borde del pliegue. La normal depende de la
        # sección de chapa, incluso donde un arco recorta la tira a altura cero.
        slopes=(0,.025,.025,.05,.12,.33,.78,3.8)
        if ratio<1:
            slopes=(0,.025,.025,.05,.33,.78,3.8)
        dz=np.gradient(width,z)
        normals=[]
        for slope in slopes:
            n=np.column_stack((np.full(len(z),side),np.full(len(z),slope),-dz))
            normals.append(n/np.linalg.norm(n,axis=1,keepdims=True))
        for band,(low,high) in enumerate(tones):
            # Cortar una tira larga sólo en los cambios de material.
            factors=np.ones(len(z)-1)
            start=z[:-1]
            factors[((start>=-.655)&(start<-.646))|((start>=.619)&(start<.628))]=.42
            if band<3:
                factors[(start<-2.10)|(start>=1.84)]=.67
            cuts=np.r_[0,np.flatnonzero(np.diff(factors))+1,len(factors)]
            for a,b in zip(cuts,cuts[1:]):
                points=np.stack((rows[band][a:b+1],rows[band+1][a:b+1]),axis=1).reshape(-1,3)
                shades=np.tile([low,high],b-a+1)*factors[a]
                if band in ((1,3,4,5,6) if ratio==1 else (1,3,4,5)) and factors[a]==1:
                    n=np.stack((normals[band][a:b+1],normals[band+1][a:b+1]),axis=1).reshape(-1,3)
                    model.malla(0,steel,points,0xffd2d8e0,esp=(2,0,0),N=n)
                else:
                    model.malla(0,-1,points,0xff000000|shades.astype('uint32')*0x010101)
        # Labio del arco con retorno hacia el interior del guardabarros.
        for axle,radius in AXLES:
            theta=np.linspace(0,np.pi,arc)
            track=axle+radius*np.cos(theta)
            w,_=profile(track)
            a=np.column_stack((side*(w-.017),.33+radius*np.sin(theta),track))
            b=a.copy()
            b[:,0]-=side*.09
            model.malla(0,-1,np.stack((a,b),axis=1).reshape(-1,3),0xff454747)
        # Mazo lateral: sobre el arco delantero, por el estribo y hacia la
        # instalación trasera. Un tubo continuo evita quiebros entre triángulos.
        front,r=AXLES[0]
        angle=np.linspace(np.pi,0,arc)
        route=[(-2.17,.423),(-2.03,.449),(-1.86,.447)]
        route.extend(zip(front+(r+.027)*np.cos(angle),.33+(r+.027)*np.sin(angle)))
        route.extend([(-1.01,.26),(-.90,.206),(-.66,.196),(.43,.198),
                      (.55,.224),(.63,.352),(.68,.537),(.71,.718),(.74,.805)])
        rz,ry=np.array(route).T
        rw,_=profile(rz)
        path=np.column_stack((side*(rw+.001),ry,rz))
        tangent=np.gradient(path,axis=0)
        tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
        cross=np.cross(tangent,[side,0,0])
        cross/=np.linalg.norm(cross,axis=1,keepdims=True)
        outward=np.cross(cross,tangent)
        # Sección triangular (dos caras a la vista): el mazo mide 2 cm.
        sides=4 if ratio==1 else 3
        rings=[]
        for t in np.linspace(0,2*np.pi,sides+1)+.5:
            rings.append(path+.011*(outward*np.cos(t)+cross*np.sin(t)))
        for j in range(sides):
            shade=(65,48,41,70)[j]
            model.malla(0,-1,np.stack(rings[j:j+2],axis=1).reshape(-1,3),
                        0xff000000|shade*0x010101)


def finish(model, steel):
    # Dos quiebros bajo las puertas mantienen recto el estribo entre los arcos.
    # El retorno inferior oculta las paredes interiores del ensamblaje impreso.
    for side in (-1,1):
        for (x0,y0),(x1,y1),tone in (
                ((.871,.222),(.880,.191),66),((.880,.191),(.853,.156),48),
                ((.853,.156),(.790,.135),40),((.790,.135),(.661,.154),47)):
            strip=[]
            for z,taper in [(-1.047,.034),(-.98,.006),(-.68,0),(.57,0),(.697,.032)]:
                strip.extend(([side*(x0-taper),y0,z],[side*(x1-taper),y1,z]))
            model.malla(0,-1,strip,0xff000000|tone*0x010101)
        # Láminas de techo y junta longitudinal de las puertas de ala de gaviota.
        zvals=np.array([-.243,-.206,-.125,.36,.51,.582])
        center_y=np.array([1.073,1.095,1.111,1.119,1.116,1.099])
        span=np.array([.518,.528,.543,.551,.551,.541])
        edges=(0,.285,.299,.305,.88,1.04)   # (ronda 5: el borde tapa el canto de la puerta: sin ranura)
        for a,b,color in zip(edges,edges[1:],(163,78,120,168,158)):
            strip=[]
            for z,y,width in zip(zvals,center_y,span):
                for f in (a,b):
                    strip.append((side*f*width,y-.026*f*f,z))
            if color in (78,120):
                model.malla(0,-1,strip,0xff000000|color*0x010101)
            else:
                normals=[(side*.052*f/width,1.,-slope)
                         for width,slope in zip(span,np.gradient(center_y,zvals)) for f in (a,b)]
                n=np.array(normals)
                model.malla(0,steel,strip,0xffd2d8e0,esp=(2,0,0),
                            N=n/np.linalg.norm(n,axis=1,keepdims=True))
