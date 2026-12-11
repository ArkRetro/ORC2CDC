"""Superficies ópticas, conductos y metal del ensamblaje R2 en el sistema nativo."""
import numpy as np
import conv_stl_coche as native


def rear_lights(model, vertices, faces, reduced, reduced_faces):
    """Adaptar las ópticas a la curvatura de la tapa en los dos LOD."""
    def rear_surface(points, triangles):
        corners = points[triangles]
        keep = ((corners[:,:,2].max(1) > 1.78) & (corners[:,:,1].min(1) < .78)
                & (corners[:,:,1].max(1) > .62))
        return points, triangles[keep]

    high = rear_surface(vertices, faces)
    low = rear_surface(reduced, reduced_faces)
    yy, xx = np.mgrid[:32,:128]
    cell = xx * 8 // 128
    interior = ((xx % 16 > 1) & (xx % 16 < 15) &
                (yy % 16 > 1) & (yy % 16 < 15))
    texture = np.full((32,128,4), 255, np.uint8)
    tint = np.tile([151,38,34], (32,128,1))
    tint[cell < 1] = [181,175,161]
    tint[cell >= 7] = [190,100,34]
    relief = .87+.15*np.sin(np.pi*(yy%16)/16)+.035*np.cos(np.pi*xx/2)
    texture[:,:,:3] = np.where(interior[:,:,None], tint*relief[:,:,None], [37,35,34])
    index = model.textura_rgba('pilotos traseros', texture, 0, 1)
    tiras = []
    for side in (-1, 1):
        # Una tira por lado: las ocho celdas comparten sus aristas verticales.
        points, texcoords = [], []
        for col in range(9):
            u = col/8
            for t in (0, 1):
                x = side * (.165 + u*((.741 if t == 0 else .798)-.165))
                y = .763 if t == 0 else .633
                hits = [native.profundidad(v,f,'atras',x,y) for v,f in (high,low)]
                depth = max(value for value in hits if value is not None)
                points.append((x,y,depth+.003))
                texcoords.append((u*(127/128)+.5/128, t*(31/32)+.5/32))
        model.malla(0,index,points,0xffffffff,uv=texcoords)
        tiras.append((points,texcoords))
    return tiras


def reactor(model, vertices, faces, ratio):
    """Reconstruir el contorno visible de Mr. Fusion por secciones del STL."""
    tri = vertices[faces]
    center = tri.mean(1)
    tri = tri[(abs(center[:,0]) < .151) & (center[:,2] > 1.38)
              & (center[:,2] < 1.70) & (center[:,1] > 1.07)]
    heights = (1.087,1.099,1.112,1.145,1.154,1.168,1.18,1.194,
               1.204,1.216,1.235,1.265,1.30,1.34,1.365,1.374)
    sectors = 12 if ratio == 1 else 10
    keep = (0,2,4,5,7,9,11,13,15) if ratio == 1 else (0,2,4,6,9,12,15)
    heights = tuple(heights[i] for i in keep)
    angles = np.arange(sectors) * (2*np.pi/sectors)
    rays = np.column_stack((np.cos(angles),np.sin(angles)))
    previous = None
    for height in heights:
        cut = tri[(tri[:,:,1].min(1) < height) & (tri[:,:,1].max(1) >= height)]
        segments = []
        for face in cut:
            edge = np.roll(face,-1,axis=0)
            hits = (face[:,1] < height) != (edge[:,1] < height)
            start, end = face[hits], edge[hits]
            if len(start) == 2:
                t = (height-start[:,1])/(end[:,1]-start[:,1])
                segments.append((start+t[:,None]*(end-start))[:,[0,2]] - [0,1.539])
        seg = np.array(segments)
        start, delta = seg[:,0], seg[:,1]-seg[:,0]
        ring = []
        for ray in rays:
            den = ray[0]*delta[:,1] - ray[1]*delta[:,0]
            den = np.where(abs(den)>1e-12, den, np.nan)
            distance = (start[:,0]*delta[:,1]-start[:,1]*delta[:,0])/den
            u = (start[:,0]*ray[1]-start[:,1]*ray[0])/den
            r = distance[(u>=0)&(u<=1)&(distance>0)].max()
            ring.append([ray[0]*r, height, 1.539+ray[1]*r])
        ring = np.array(ring)
        if previous is not None:
            if height <= 1.112:
                value = 48
            elif height < 1.169:
                value = 182 if height < 1.145 else 151
            else:
                value = 207

            normals = np.cross(np.roll(ring,-1,axis=0)-np.roll(ring,1,axis=0),previous-ring)
            normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
            colors=(value*np.clip(.75+.27*(normals @ np.array([-.65,.65,.39])),.5,1)).astype(int)
            loop = np.arange(len(ring)+1) % len(ring)
            strip = np.stack((previous[loop], ring[loop]), axis=1).reshape(-1,3)
            tint = np.repeat(colors[loop].astype(np.uint32),2)
            model.malla(0,-1,strip,0xff000000 | tint*0x010101)
        previous = ring
    # Tapa superior en una sola tira en zigzag (antes un triángulo por malla).
    order=[0]
    for k in range(1,len(ring)//2+1):
        order+= [k, len(ring)-k] if k != len(ring)-k else [k]
    model.malla(0,-1,ring[order],0xffd8d7ce)


def front_panel(model, source, source_faces, low, low_faces):
    """Proyectar la calandra y los cuatro faros sobre la superficie de ambos LOD."""
    from PIL import Image, ImageDraw
    import fuentes
    width, height = 256, 32
    image = Image.new("RGB",(width,height),(36,37,37))
    draw = ImageDraw.Draw(image)
    for y in range(3,30,4):
        draw.line((70,y,185,y),fill=(83,86,86))
    font = fuentes.cargar("DejaVuSans-Bold.ttf", 11)
    draw.text((128,16),"DMC",font=font,anchor="mm",fill=(197,197,187),stroke_width=1,stroke_fill=(38,39,39))
    for left,right in ((4,34),(37,65),(190,218),(221,251)):
        draw.rectangle((left,4,right,27),fill=(95,96,88),outline=(150,151,143))
        for x in range(left+2,right-1):
            t=(x-left)/(right-left)
            for y in range(6,26):
                shade=int(120+44*np.sin(np.pi*t)+16*np.cos(x*1.7)+14*np.cos(y*.55))
                image.putpixel((x,y),(shade,shade,shade-8))
    import vq
    data,_ = vq.codifica(np.asarray(image.convert('RGBA')),1,tiempo=float('inf'))
    tex = model.textura('calandra y faros',width,height,(255<<16)|0x101,0,data)
    surfaces=[]
    for v,f in ((source,source_faces),(low,low_faces)):
        tri=v[f]
        select=(tri[:,:,2].min(1)<-2.0)&(tri[:,:,1].min(1)<.665)&(tri[:,:,1].max(1)>.519)
        surfaces.append((v,f[select]))
    rows=[]
    for y in (.525,.55,.60,.648):
        row=[]
        for x in np.linspace(-.773,.773,13):
            depth=min(hit for v,f in surfaces if (hit:=native.profundidad(v,f,'frente',x,y)) is not None)
            row.append((x,y,depth-.003))
        rows.append(row)
    lamps=[]
    for left,right in ((4,34),(37,65),(190,218),(221,251)):       # los cuatro faros de la textura, sobre la superficie
        x=((left+right)/2/256*2-1)*.773; y=.648-15.5/32*.123
        depth=min(hit for v,f in surfaces if (hit:=native.profundidad(v,f,'frente',x,y)) is not None)
        lamps.append((x,y,depth-.006,(right-left)/256*.773*.92,.040))
    for r in range(len(rows)-1):
        # Una tira por fila de la rejilla proyectada.
        points=[p for pair in zip(rows[r],rows[r+1]) for p in pair]
        uv=[((x/.773+1)*.5*255/256+.5/256,(.648-y)/.123*31/32+.5/32) for x,y,z in points]
        model.malla(0,tex,points,0xffffffff,uv=uv)
    return lamps


def rear_ducts(model):
    """Retopología de las paredes y lamas. Cotas locales medidas en el STL R2."""
    for side in (-1, 1):
        def panel(points, color):
            oriented = [(side * x, y, z) for x, y, z in points]
            # Gradiente de oclusión hacia el fondo de la boca.
            points=np.array(oriented)[[0,1,3,2]]
            value=color&255
            shade=np.clip((points[:,2]-1.77)/.33,.12,1.)*value
            model.malla(0,-1,points,0xff000000|shade.astype(np.uint32)*0x010101)

        # Perfil de los costados por altura, desde la boca hacia la cubierta.
        profile = [(0.782, 1.76, 2.084), (.90, 1.76, 2.085),
                   (1.025, 1.76, 2.043), (1.10, 1.86, 2.019),
                   (1.19, 1.987, 1.994)]
        for x in (.202, .519):
            inner = x + (.014 if x < .3 else -.014)
            for (y0, a0, b0), (y1, a1, b1) in zip(profile, profile[1:]):
                for xx in (x, inner):
                    panel([(xx,y0,a0),(xx,y0,b0),(xx,y1,b1),(xx,y1,a1)], 0xff34373a)
                panel([(x,y0,b0),(inner,y0,b0),(inner,y1,b1),(x,y1,b1)], 0xff555659)
        # Las tres lamas sobresalen a distinta profundidad en la malla fuente.
        for y, back, lip in ((.818,1.77,2.085),(.890,1.79,2.160),
                             (.986,1.82,2.129),(1.095,1.87,2.096)):
            for yy, tone in ((y,0xff484b4d),(y-.013,0xff232629)):
                panel([(.205,yy,back),(.518,yy,back),(.518,yy,lip),(.205,yy,lip)], tone)
            panel([(.205,y,lip),(.518,y,lip),(.518,y-.013,lip),(.205,y-.013,lip)], 0xff57595a)
        panel([(.36,.79,1.79),(.36,.79,2.07),(.36,1.17,1.99),(.36,1.03,1.80)], 0xff2e3133)
        panel([(.207,.782,1.765),(.515,.782,1.765),(.515,1.025,1.765),(.207,1.025,1.765)], 0xff17191b)


def windshield(model):
    # Dos largueros delimitan la luna. Seguir las anchuras y alturas del marco
    # de R2, con un pequeño solape bajo la goma en los extremos.
    rows = [(.24,.518,1.062),(.40,.575,.986),(.59,.652,.892),(.84,.725,.797)]
    for (z0,x0,y0),(z1,x1,y1) in zip(rows, rows[1:]):
        native._cuad(model, 2, -1,
                     [(-x0,y0,-z0),(x0,y0,-z0),(x1,y1,-z1),(-x1,y1,-z1)],
                     0x70465662)


def satin_map(model):
    # Reflejo ancho sobre metal cepillado. El mapa se consulta con las normales
    # CEX2 del panel. Una base luminosa mantiene legibles las puertas a la sombra.
    # 32x32 (2 KB): en carrera el motor usa el mapa de entorno de la etapa.
    y, x = np.mgrid[-1:1:32j,-1:1:32j]
    horizon = y+.16*x
    # Ronda 5: acero cepillado con contraste (cielo claro y frio arriba, horizonte oscuro, suelo gris) y vetas
    # horizontales finas: brillo metalico, no plastico ni blanco liso.
    value = (150+48*np.tanh(-horizon/.25)
             +40*np.exp(-((horizon+.30)/.18)**2)
             -46*np.exp(-((horizon-.05)/.08)**2)
             +6*np.sin(y*40.0))
    rgba = np.full((32,32,4), 255, np.uint8)
    rgba[:,:,:3] = np.clip(value[:,:,None] + np.array([-6,0,8]),0,255)   # (tinte frio)
    return model.textura_rgba('acero satinado',rgba,0,1)


def side_glass(model, side):
    # Secciones entre el larguero y el borde inferior de la abertura del R2.
    sections = [(-.627,.789,.806),(-.49,.790,.870),(-.30,.790,.963),
                (-.08,.790,1.048),(.47,.790,1.065),(.585,.792,1.044),
                (.623,.795,1.005)]
    def point(z,y):
        return [side*(.801-.81*(y-.79)), y, z]

    for left,right in zip(sections,sections[1:]):
        z0,b0,t0=left
        z1,b1,t1=right
        for lower0,upper0,lower1,upper1,listed,color in (
                (b0,b0+.01,b1,b1+.01,0,0xff333637),
                (b0+.01,t0-.008,b1+.01,t1-.008,2,0xa44c6069),
                (t0-.008,t0,t1-.008,t1,0,0xff313437)):
            native._cuad(model,listed,-1,
                         [point(z0,lower0),point(z1,lower1),
                          point(z1,upper1),point(z0,upper0)],color)
    # Corredera del pequeño cristal móvil, visible en la vista lateral diurna.
    edge=[(-.36,.802),(-.12,.889),(.13,.913),(.335,.912),(.40,.893),(.47,.802)]
    for (z0,y0),(z1,y1) in zip(edge,edge[1:]):
        points=np.array([point(z0,y0),point(z1,y1),point(z1,y1+.007),point(z0,y0+.007)])
        points[:,0]+=side*.003
        native._cuad(model,0,-1,points,0xff404549)


def road_wheel(model, vertices, faces, center, piece, ratio, luz=None):
    """Perfil de revolución del neumático y relieve radial tomado de la llanta R2."""
    import delorean_atlas as atlas
    from scipy.ndimage import gaussian_filter
    import vq
    side=np.sign(center[0])
    low,high=vertices.min(0),vertices.max(0)
    _,depth=atlas.project(vertices,faces,vertices[faces].mean(1),low,high,
                          int(side>0),128)
    row,col=np.mgrid[:128,:128]
    ry=(row-63.5)/125*(high[1]-low[1])
    rz=(col-63.5)/125*(high[2]-low[2])
    rad=np.hypot(ry,rz)
    # El fondo real entre radios está hundido respecto a la cara del aro.
    outer=depth-abs(center[0])
    radial_index=np.minimum((rad/.0025).astype(int),200)
    envelope=np.zeros(201)
    np.maximum.at(envelope,radial_index,outer)
    recess=np.maximum(envelope[radial_index]-outer,0)
    dy,dz=np.gradient(gaussian_filter(depth,.6))
    alloy=np.clip(177-4500*recess+2400*(dz-dy),45,203)
    tire=47-200*np.maximum(rad-.24,0)
    gray=np.where(rad<.196,alloy,tire)
    # Llanta de turbina del DMC-12 (fotos 05 y 10): muchos radios finos algo curvados, aro pulido, buje con cuatro
    # tuercas y tapacubos claro. Dibujada aquí (el relieve del STL queda debajo, atenuado) sobre el neumático negro.
    R=.196; rn=rad/R; ang=np.arctan2(ry,rz)
    radios=.5+.5*np.cos(26*(ang+.35*rn))
    turbina=np.where(rn<1,118+62*radios**3,0)
    turbina=np.where((rn>.88)&(rn<1),196,turbina)                 # el aro
    turbina=np.where(rn<.36,150,turbina)                          # el buje
    tuercas=np.zeros_like(rn,bool)
    for k in range(4):
        a=k*np.pi/2+np.pi/4
        tuercas|=np.hypot(ry-.21*R*np.sin(a),rz-.21*R*np.cos(a))<.045*R
    turbina=np.where(tuercas,58,turbina)
    turbina=np.where(rn<.12,205,turbina)                          # el tapacubos
    gray=np.where(rn<1,.8*turbina+.2*np.clip(gray,0,255),np.minimum(tire,44))
    rgba=np.full((128,128,4),255,np.uint8)
    rgba[:,:,:3]=np.clip(gray,0,255)[:,:,None]
    # Una sola textura para las cuatro ruedas: las coordenadas van normalizadas a la caja de cada una.
    tex=model._tk.get('rueda')
    if tex is None:
        data,_=vq.codifica(rgba,1,tiempo=float('inf'))
        tex=model.textura('rueda',128,128,(255<<16)|0x101,0,data)
    relative=vertices-center
    radii=np.hypot(relative[:,1],relative[:,2])
    axial=side*relative[:,0]
    radius=radii.max()
    angles=np.linspace(0,2*np.pi,17 if ratio==1 else 11)
    profiles=[]
    for frac in (0,.17,.57,.64,.85,.96,1):
        r=frac*radius
        band=abs(radii-r)<.012
        if not band.any():
            band=abs(radii-r)<=np.min(abs(radii-r))+.002
        profiles.append((r,np.percentile(axial[band],95)))
    # Girar el dibujo con el mismo pivote que la banda de rodadura.
    def ring(r,x):
        return np.column_stack((np.full(len(angles),side*x),r*np.sin(angles),r*np.cos(angles)))

    for (ra,xa),(rb,xb) in zip(profiles,profiles[1:]):
        points=np.stack((ring(ra,xa),ring(rb,xb)),axis=1).reshape(-1,3)
        uv=atlas.coordinates(points+center,low,high,int(side>0),128)/128
        model.malla(0,tex,points,0xffffffff,uv=uv,pieza=piece)
    # Garganta del propulsor en la cara del buje: sigue su giro y su bisagra.
    r,x=profiles[1]
    halo=np.stack((ring(r*.84,x+.003),ring(r*1.04,x+.003)),axis=1).reshape(-1,3)
    model.malla(0,-1,halo,0xff747879,pieza=piece,
                kit=([127]*len(halo),[255]*len(halo),0xffb7f5ff,0xff747879))
    inner=np.percentile(axial,1)
    # Cara interior: el flanco y un disco; se ve poco desde las cámaras del juego.
    if luz is not None:                                           # el impulsor de la Hover Conversion (delorean_luces)
        import delorean_luces
        delorean_luces.impulsor(model, luz, piece, side, max(x for _, x in profiles), radius, 10 if ratio == 1 else 8)
    for (ra,xa),(rb,xb),tone in [(profiles[-1],(.88*radius,inner),46),
                                   ((.88*radius,inner),(0,inner),45)]:
        points=np.stack((ring(ra,xa),ring(rb,xb)),axis=1).reshape(-1,3)
        model.malla(0,-1,points,0xff000000|tone*0x010101,pieza=piece)


def engine_deck(model, vertices, faces, ratio):
    """Transmitir a la cubierta visible el relieve del STL con una proyección superior."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    import delorean_atlas as atlas
    import vq
    tri=vertices[faces]
    centroid=tri.mean(1)
    x,y,z=centroid.T
    duct=(abs(x)>.18)&(abs(x)<.55)&(z>1.51)&(y>.79)
    fusion=(abs(x)<.151)&(z>1.38)&(z<1.70)&(y>1.085)
    selection=(abs(x)<.86)&(z>.56)&(z<1.87)&~duct&~fusion
    subset=faces[selection]
    low,high=vertices.min(0),vertices.max(0)
    _,depth=atlas.project(vertices,subset,centroid[selection],low,high,3,384)

    def heights(x,z):
        col=1.5+(x-low[0])/(high[0]-low[0])*381-.5
        row=1.5+(z-low[2])/(high[2]-low[2])*381-.5
        return map_coordinates(depth,[row,col],order=1,mode='nearest')

    x0,x1,z0,z1=-.79,.79,.64,1.77
    tx,tz=256,128
    z,x=np.mgrid[z0:z1:128j,x0:x1:256j]
    surface=heights(x,z)
    dz,dx=np.gradient(gaussian_filter(surface,.65),(z1-z0)/(tz-1),(x1-x0)/(tx-1))
    norm=np.sqrt(1+dx*dx+dz*dz)
    exposure=np.clip(.55+.55*(.83-.34*dx-.39*dz)/norm,.34,1.12)
    groove=np.maximum(gaussian_filter(surface,3)-surface,0)
    exposure*=np.clip(1-5*groove,.55,1)
    ax=abs(x)
    metal=np.full((tz,tx,3),[106,107,103],dtype=float)
    # Tapa grafito, racores metálicos y tuberías de la malla fuente.
    metal[(z>1.28)&(ax<.35)]=[64,65,63]
    pipe=(ax>.065)&(ax<.195)&(z>.79)&(z<1.25)
    metal[pipe]=[157,155,146]
    metal[(ax>.63)]=[151,151,145]
    # En la vista de tres cuartos se distinguen los conectores azules y
    # los depósitos rojos junto al travesaño. Limitar el pigmento al relieve.
    fittings=(ax>.27)&(ax<.45)&(z>.80)&(z<.93)
    metal[fittings & (surface>gaussian_filter(surface,8)+.004)]=[129,49,39]
    metal[pipe & (z>1.105)&(z<1.166) & (surface>.85)]=[68,85,101]
    rgba=np.full((tz,tx,4),255,np.uint8)
    rgba[:,:,:3]=np.clip(metal*exposure[:,:,None],0,255)
    data,_=vq.codifica(rgba,1,tiempo=float('inf'))
    tex=model.textura('relieve cubierta',tx,tz,(255<<16)|0x101,0,data)
    # Las discontinuidades de altura entre un tubo y el fondo forman paredes
    # diagonales si se interpolan en una única rejilla. Dar a cada uno su malla.
    xs=np.array([x0,-.65,-.48,-.20,0,.20,.48,.65,x1])
    zs=np.array([z0,.79,1.10,1.29,1.44,1.61,z1])
    xx,zz=np.meshgrid(xs,zs)
    yy=np.interp(abs(xx),[0,.35,.60,.79],[.903,.889,.861,.816])
    yy+=np.interp(zz,[z0,.79,1.3,z1],[.02,0,0,-.012])
    points=np.stack((xx,yy,zz),axis=-1)
    u=.5/tx+(xx-x0)/(x1-x0)*(1-1/tx)
    v=.5/tz+(zz-z0)/(z1-z0)*(1-1/tz)
    uv=np.stack((u,v),axis=-1)
    for row in range(len(zs)-1):
        ps=points[row:row+2].transpose(1,0,2).reshape(-1,3)
        st=uv[row:row+2].transpose(1,0,2).reshape(-1,2)
        model.malla(0,tex,ps,0xffffffff,uv=st)

    def swept(path,radius,base,segments):
        path=np.array(path,dtype=float)
        axis=np.gradient(path,axis=0)
        axis/=np.linalg.norm(axis,axis=1,keepdims=True)
        reference=np.zeros_like(axis)
        reference[:,0 if abs(axis[0,0])<.9 else 2]=1
        tangent=np.cross(axis,reference)
        tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-8)
        bitangent=np.cross(axis,tangent)
        angle=np.linspace(0,2*np.pi,segments+1)
        n=tangent[:,None,:]*np.cos(angle)[None,:,None]+bitangent[:,None,:]*np.sin(angle)[None,:,None]
        rings=path[:,None,:]+radius*n
        value=np.clip(.68+.32*(n @ [-.52,.79,.33]),.40,1.05)
        rgb=(value[:,:,None]*np.array(base)).astype(np.uint32)
        color=0xff000000|(rgb[:,:,0]<<16)|(rgb[:,:,1]<<8)|rgb[:,:,2]
        for j in range(len(path)-1):
            ps=rings[j:j+2].transpose(1,0,2).reshape(-1,3)
            model.malla(0,-1,ps,color[j:j+2].T.ravel())

    # Travesaño de sección redondeada, ajustado a las secciones del R2 en z=.70–.78.
    cross=[(x,np.interp(abs(x),[0,.48,.61,.72,.79],[1.098,1.098,1.062,.966,.87]),.714)
           for x in [-.79,-.72,-.61,-.48,0,.48,.61,.72,.79]]
    swept(cross,.056,[154,155,151],6 if ratio==1 else 5)
    for side in (-1,1):
        path=[(.143,1.115,.735),(.144,1.123,.797),(.146,1.116,.881),
              (.147,1.105,.99),(.144,1.077,1.075),(.130,1.012,1.117),(.121,.939,1.126)]
        swept([(side*x,y,z) for x,y,z in path],.040,[157,158,150],6 if ratio==1 else 5)
        rail=[(.516,1.070,.775),(.53,1.050,.84),(.55,.997,1.02),(.58,.959,1.22),
              (.61,.953,1.40),(.645,.926,1.56),(.655,.888,1.71)]
        swept([(side*x,y,z) for x,y,z in rail],.024,[121,126,126],5 if ratio==1 else 4)
    # Pedestal oscuro medido justo debajo de las secciones del reactor.
    sides=13 if ratio==1 else 11
    angles=np.linspace(0,2*np.pi,sides)
    for (r0,h0),(r1,h1) in zip([(.143,.903),(.143,.96),(.126,1.045)],
                                  [(.143,.96),(.126,1.045),(.125,1.093)]):
        a=np.column_stack((r0*np.cos(angles),np.full(sides,h0),1.539+r0*np.sin(angles)))
        b=np.column_stack((r1*np.cos(angles),np.full(sides,h1),1.539+r1*np.sin(angles)))
        model.malla(0,-1,np.stack((a,b),axis=1).reshape(-1,3),0xff454646)
