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
    for side in (-1, 1):
        for col in range(8):
            points, texcoords = [], []
            for u, t in ((col/8,0),((col+1)/8,0),((col+1)/8,1),(col/8,1)):
                x = side * (.165 + u*((.741 if t == 0 else .798)-.165))
                y = .763 if t == 0 else .633
                hits = [native.profundidad(v,f,'atras',x,y) for v,f in (high,low)]
                depth = max(value for value in hits if value is not None)
                points.append((x,y,depth+.003))
                texcoords.append((u*(127/128)+.5/128, t*(31/32)+.5/32))
            native._cuad(model,0,index,points,0xffffffff,texcoords)


def reactor(model, vertices, faces, ratio):
    """Reconstruir el contorno visible de Mr. Fusion por secciones del STL."""
    tri = vertices[faces]
    center = tri.mean(1)
    tri = tri[(abs(center[:,0]) < .151) & (center[:,2] > 1.38)
              & (center[:,2] < 1.70) & (center[:,1] > 1.07)]
    heights = (1.087,1.099,1.112,1.145,1.154,1.168,1.18,1.194,
               1.204,1.216,1.235,1.265,1.30,1.34,1.365,1.374)
    sectors = 16 if ratio == 1 else 12
    if ratio < 1:
        heights = tuple(heights[i] for i in (0,2,4,6,8,10,12,15))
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
            value = (64 if height < 1.113 else 211)
            colors = (value*(.85+.14*np.cos(angles-.7))).astype(int)
            loop = np.arange(len(ring)+1) % len(ring)
            strip = np.stack((previous[loop], ring[loop]), axis=1).reshape(-1,3)
            tint = np.repeat(colors[loop].astype(np.uint32),2)
            model.malla(0,-1,strip,0xff000000 | tint*0x010101)
        previous = ring
    for i in range(1,len(ring)-1):
        model.malla(0,-1,ring[[0,i,i+1]],0xffd8d7ce)


def front_panel(model, source, source_faces, low, low_faces):
    """Proyectar la calandra y los cuatro faros sobre la superficie de ambos LOD."""
    from PIL import Image, ImageDraw, ImageFont
    width, height = 256, 32
    image = Image.new("RGB",(width,height),(36,37,37))
    draw = ImageDraw.Draw(image)
    for y in range(3,30,4):
        draw.line((70,y,185,y),fill=(83,86,86))
    font = ImageFont.truetype("DejaVuSansCondensed-Bold.ttf",12)
    draw.text((128,16),"DMC",font=font,anchor="mm",fill=(197,197,187),stroke_width=1,stroke_fill=(38,39,39))
    for left,right in ((4,34),(37,65),(190,218),(221,251)):
        draw.rectangle((left,4,right,27),fill=(95,96,88),outline=(150,151,143))
        for x in range(left+2,right-1):
            t=(x-left)/(right-left)
            for y in range(6,26):
                shade=int(120+44*np.sin(np.pi*t)+16*np.cos(x*1.7)+14*np.cos(y*.55))
                image.putpixel((x,y),(shade,shade,shade-8))
    tex = model.textura_rgba('calandra y faros',np.asarray(image.convert('RGBA')),0,1)
    surfaces=[]
    for v,f in ((source,source_faces),(low,low_faces)):
        tri=v[f]
        select=(tri[:,:,2].min(1)<-2.0)&(tri[:,:,1].min(1)<.665)&(tri[:,:,1].max(1)>.519)
        surfaces.append((v,f[select]))
    rows=[]
    for y in (.525,.55,.60,.648):
        row=[]
        for x in np.linspace(-.773,.773,17):
            depth=min(hit for v,f in surfaces if (hit:=native.profundidad(v,f,'frente',x,y)) is not None)
            row.append((x,y,depth-.003))
        rows.append(row)
    for r in range(len(rows)-1):
        for c in range(len(rows[r])-1):
            corners=((r,c),(r,c+1),(r+1,c+1),(r+1,c))
            points=[rows[i][j] for i,j in corners]
            uv=[((x/.773+1)*.5*255/256+.5/256,(.648-y)/.123*31/32+.5/32) for x,y,z in points]
            native._cuad(model,0,tex,points,0xffffffff,uv)


def rear_ducts(model):
    """Retopología de las paredes y lamas. Cotas locales medidas en el STL R2."""
    for side in (-1, 1):
        def panel(points, color):
            oriented = [(side * x, y, z) for x, y, z in points]
            native._cuad(model, 0, -1, oriented, color)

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
    y, x = np.mgrid[-1:1:64j,-1:1:64j]
    radius = np.sqrt(x*x+y*y)
    value = 162 + 32*np.exp(-((radius-.53)/.22)**2) + 13*(1-radius)
    rgba = np.full((64,64,4), 255, np.uint8)
    rgba[:,:,:3] = np.clip(value[:,:,None] + np.array([-1,0,1]),0,255)
    return model.textura_rgba('acero satinado',rgba,0,1)
