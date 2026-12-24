#!/usr/bin/env python3
"""One Year: a whole year passes over one tree on a floating island.

A 20 s seamless loop in 3D pixel art.
"""
import argparse, math, os, shutil, subprocess
import moderngl
import numpy as np

# ============================ SETTINGS: change these, save, and run again ============================
YEAR_SECONDS = 20                     # how long one year takes (higher = longer seasons)
SEED = 10                              # a different number grows a different tree
LEAVES = 14000                         # canopy density (3000 to 14000)
BLOSSOM_COLOR = (255, 158, 190)
SUMMER_COLOR = (62, 150, 62)
AUTUMN_COLORS = ((250, 186, 40), (232, 96, 26), (176, 36, 34))
CAMERA_TURNS = 1                      # whole circles around the island per loop (0, 1 or 2)
# =====================================================================================================

W, H, SCALE, FPS, LOOP = 540, 960, 2, 60, 20.0
TAU = math.tau
ISLAND = 2.1
LAND = np.array([0.95, 0.0, 0.75])    # where the last leaf lands and the frost begins

COMMON = "#version 330\n" + "".join(
    f"#define {n} vec3({c[0]/255:.3f},{c[1]/255:.3f},{c[2]/255:.3f})\n" for n, c in
    (("BLOSSOM", BLOSSOM_COLOR), ("SUMMER", SUMMER_COLOR), ("AUT0", AUTUMN_COLORS[0]),
     ("AUT1", AUTUMN_COLORS[1]), ("AUT2", AUTUMN_COLORS[2]))) + f"#define ISLAND {ISLAND}\n#define LAND vec2({LAND[0]},{LAND[2]})\n" + """
uniform float T;
uniform mat4 vp, lightvp;
uniform vec3 sunDir, sunCol, ambCol, eye, lamp;
uniform float night;
float h11(float p){ return fract(sin(p*127.1)*43758.5453); }
float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+1.),f.x), f.y); }
float sst(float a, float b, float x){ return smoothstep(a,b,x); }
float ground(vec2 p){ return .20*(1. - dot(p,p)/(ISLAND*ISLAND)); }
// snow cover at a point: melts in the thaw, returns as frost spreading from the last leaf
float snowAt(vec2 p){
  float melt = 1. - sst(0., .5, T - (3.4 + 1.6*noise(p*2.2) + .25*length(p)));
  float r = (T - 17.9)*2.9;
  float frost = sst(.0, .35, r - length(p - LAND) - .45*noise(p*3.5));
  return T < 10. ? melt : frost;
}
"""

SHADOW = """
uniform sampler2DShadow shadowMap;
float shadow(vec3 p){
  vec4 q = lightvp*vec4(p,1.); vec3 s = q.xyz/q.w*.5+.5;
  if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.;
  float a = 0.;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) a += texture(shadowMap, vec3(s.xy + vec2(i,j)/1024., s.z - .004));
  return a/9.;
}
vec3 shade(vec3 base, vec3 n, vec3 p, float thin){
  float d = dot(n, sunDir); d = mix(max(d,0.), abs(d)*.75+.15, thin);
  float lit = floor(d*shadow(p)*4. + .5)/4.;                                   // cel bands
  vec3 c = base*(ambCol*(.75 + .35*n.y) + sunCol*lit);
  vec3 l = lamp - p; float dl = length(l);
  c += base*vec3(1.6,.85,.30)*night*(.35 + .65*max(dot(n, l/dl), 0.))/(1. + 3.5*dl*dl);
  return c;
}
"""

# ---------------------------------------------------------------- solid meshes: island, trunk, lantern
MESH_VS = COMMON + """
in vec3 pos, nor; in float kind; out vec3 wp, wn; out float vk;
void main(){ wp = pos; wn = nor; vk = kind; gl_Position = vp*vec4(pos,1.); }
"""
MESH_FS = COMMON + SHADOW + """
in vec3 wp, wn; in float vk; out vec4 frag;
void main(){
  vec3 n = normalize(wn), base; int k = int(vk+.5);
  if(k==3){ float f = step(.012, abs(wp.x-lamp.x))*step(.012, abs(wp.z-lamp.z));
    frag = vec4(mix(vec3(.08,.04,.03), vec3(1.7,.95,.35), f*(.25+.75*night)), 1.); return; }
  if(k==0){                                   // island top
    vec2 p = wp.xz; float grass = sst(-.05,.3, (T-4.1)*.9 - length(p) - .4*noise(p*4.));
    base = mix(vec3(.23,.15,.09), vec3(.20,.42,.11), grass);
    base = mix(base, vec3(.42,.55,.14), step(.62, noise(p*9.))*grass*.7);
    float dry = sst(12.8,15.5,T); base = mix(base, vec3(.52,.34,.09), dry*(.5+.5*noise(p*3.)));
    base = mix(base, vec3(.82,.88,1.)*(.90+.10*noise(p*5.)) + .7*step(.985, h21(floor(p*55.))), snowAt(p));
  } else if(k==1){                            // rock under the island
    float band = noise(vec2(wp.y*6. + noise(wp.xz*3.), .5));
    base = mix(vec3(.16,.10,.11), vec3(.36,.24,.19), band);
    base *= .8 + .35*noise(wp.xz*9. + wp.y*7.);
    if(wp.y > -.10 - .08*noise(wp.xz*11.)) base = mix(vec3(.16,.30,.09), vec3(.82,.88,1.), snowAt(wp.xz*.97));
  } else {                                    // bark
    float a = atan(n.z, n.x);
    base = mix(vec3(.15,.075,.055), vec3(.36,.21,.13), step(.45, noise(vec2(a*5., wp.y*3.5))));
    base = mix(base, vec3(.85,.90,1.), snowAt(wp.xz)*sst(.45,.75, n.y + .2*noise(wp.xz*25.)));
  }
  vec3 c = shade(base, n, wp, 0.);
  c += sunCol*base*pow(1.-max(dot(n, normalize(eye-wp)),0.), 3.)*.6;
  frag = vec4(c, 1.);
}
"""

# ---------------------------------------------------------------- leaves and blossom
LEAF_VS = COMMON + """
in vec2 corner; in vec3 anchor, outw; in vec4 rnd; in float order;
out vec3 wp, wn, col; out vec2 uv;
void main(){
  float bloom = sst(0., .7, T - (5.1 + 1.9*order + .5*rnd.x));
  float green = sst(0., .8, T - (8.7 + 1.3*rnd.y));
  float turn  = sst(0., 1.2, T - (12.7 + 1.2*order + .6*rnd.x));
  float size = .050*(.7+.6*rnd.z)*bloom*(1. + .25*green);
  vec3 pink = mix(BLOSSOM, vec3(1.,.90,.93), step(.72, rnd.w));
  vec3 leaf = SUMMER*(.65+.75*rnd.z) + vec3(.10,.10,0.)*step(.8, rnd.w);
  vec3 aut = rnd.w < .4 ? AUT0 : rnd.w < .75 ? AUT1 : AUT2;
  col = mix(mix(pink, leaf, green), aut, turn);
  vec3 n = normalize(outw + (vec3(rnd.x,rnd.y,rnd.z)-.5)*1.4);
  vec3 p = anchor + vec3(sin(T*TAUF*6. + anchor.y*3. + rnd.x*6.), 0., cos(T*TAUF*5. + anchor.x*3.))*.018;
  float spin = rnd.w*6.28;
  // the autumn gust: tear loose, circle the island, settle on the grass
  float tf = 13.9 + 1.9*(.65*rnd.y + .35*(1.-order));
  float g = T - tf;
  if(g > 0.){
    float k = clamp(g/(1.3 + .7*rnd.x), 0., 1.), e = 1.-(1.-k)*(1.-k);
    float a0 = atan(anchor.z, anchor.x), r0 = length(anchor.xz);
    float a = a0 + e*(2.6 + 2.5*rnd.z), r = mix(r0, .25 + 1.75*sqrt(rnd.x), e) + 1.1*sin(3.14159*k)*(.4+rnd.w);
    float y = mix(anchor.y, ground(vec2(cos(a),sin(a))*r) + .02 + .02*rnd.y, k*k) + .5*sin(3.14159*k)*rnd.z;
    p = vec3(r*cos(a), y, r*sin(a));
    n = normalize(mix(vec3(sin(g*7.+rnd.x*9.), cos(g*5.), sin(g*6.+rnd.y*9.)), vec3(0.,1.,0.), k*k));
    spin += g*5.*(1.-k);
    size *= 1. - snowAt(p.xz)*step(10., T);
  }
  vec3 t = normalize(cross(n, abs(n.y)<.9 ? vec3(0,1,0) : vec3(1,0,0))), b = cross(n,t);
  vec3 u = t*cos(spin) + b*sin(spin), v = cross(n,u);
  wp = p + (u*corner.x*1.25 + v*corner.y*.85)*size; wn = n; uv = corner;
  gl_Position = vp*vec4(wp,1.);
}
""".replace("TAUF", "0.314159")
LEAF_FS = COMMON + SHADOW + """
in vec3 wp, wn, col; in vec2 uv; out vec4 frag;
void main(){
  if(abs(uv.y) > (1.-uv.x*uv.x)*.95) discard;
  vec3 n = normalize(wn); if(dot(n, eye-wp) < 0.) n = -n;
  vec3 base = col*(1. - .25*step(abs(uv.y), .09)) * (1. + .18*uv.x);
  vec3 c = shade(base, n, wp, 1.);
  c += base*sunCol*pow(max(dot(normalize(wp-eye), sunDir), 0.), 4.)*.7;         // backlight
  c = mix(c, vec3(.75,.82,1.)*(ambCol+sunCol*.6), snowAt(wp.xz)*step(10.,T)*step(wp.y,.4));
  frag = vec4(c,1.);
}
"""

# ---------------------------------------------------------------- grass and meadow flowers
GRASS_VS = COMMON + """
in vec2 corner; in vec3 anchor; in vec4 rnd; out vec3 wp, col; out float tip, flower;
void main(){
  float grow = sst(0., .8, (T-4.2)*.9 - length(anchor.xz) - .3*rnd.x) * (1. - snowAt(anchor.xz));
  flower = step(.93, rnd.w);
  float hgt = (.07+.10*rnd.y)*grow*(1. - .4*sst(13.,16.,T));
  float wind = sin(T*6.2831*.35 + anchor.x*2.5 + anchor.z*1.7)*.035 + .10*sst(14.2,14.8,T)*(1.-sst(16.2,17.2,T));
  vec3 side = normalize(cross(vec3(0,1,0), eye-anchor));
  float y = corner.y*.5+.5; tip = y;
  wp = anchor + side*corner.x*.013*(1.-y*.8) + vec3(wind*y*y, y*hgt, 0.);
  col = mix(vec3(.12,.30,.07), vec3(.55,.75,.20), y*(.6+.4*rnd.z));
  col = mix(col, mix(vec3(.35,.20,.06), vec3(.85,.62,.20), y), sst(12.8,15.,T));
  if(flower > .5){
    wp = anchor + vec3(wind, hgt*1.15, 0.) + (side*corner.x + vec3(0,corner.y,0))*.028*grow;
    col = rnd.z < .33 ? vec3(1.,.85,.25) : rnd.z < .66 ? vec3(1.,1.,.95) : vec3(.70,.50,1.);
    tip = corner.x; 
  }
  gl_Position = vp*vec4(wp,1.);
}
"""
GRASS_FS = COMMON + SHADOW + """
in vec3 wp, col; in float tip, flower; out vec4 frag;
void main(){ frag = vec4(shade(col, vec3(0,1,0), wp, 0.), 1.); }
"""

# ---------------------------------------------------------------- snow, fireflies, butterflies, drips
POINT_VS = COMMON + """
in vec3 pos; in vec4 color; in float radius; out vec4 col;
void main(){ gl_Position = vp*vec4(pos,1.); gl_PointSize = clamp(radius*1500./max(gl_Position.w,.1), 1.5, 34.); col = color; }
"""
POINT_FS = """#version 330
in vec4 col; out vec4 frag;
void main(){ vec2 q = gl_PointCoord-.5; float d = length(q); if(d>.5) discard;
  float a = col.a*(1.-sst); frag = vec4(col.rgb*a, a*.55); }
""".replace("(1.-sst)", "(1.-smoothstep(.2,.5,d))")

SKY_VS = """#version 330
out vec2 uv; void main(){ uv = vec2(gl_VertexID&1, gl_VertexID>>1)*2.; gl_Position = vec4(uv*2.-1., .999999, 1.); }"""
SKY_FS = COMMON + """
in vec2 uv; out vec4 frag; uniform mat3 cam; uniform vec3 top, horizon, cloud, orb;
uniform float tanF, aurora;
void main(){
  vec3 d = normalize(cam*vec3((uv.x*2.-1.)*tanF*.5625, (uv.y*2.-1.)*tanF, 1.));
  float az = atan(d.z, d.x);
  vec3 c = mix(horizon, top, sst(-.12, .38, d.y));
  vec2 sg = vec2(az*90., d.y*140.); float s = h21(floor(sg));
  c += vec3(.9,.95,1.)*step(.985, s)*step(length(fract(sg)-.5), .3)*night*(.5+.5*sin(T*6.2831*(.2+floor(s*900.)/20.)))*sst(-.05,.2,d.y);
  float wob = sin(az*3. + T*.6283)*.06 + sin(az*7. - T*.9425)*.03;
  float ribbon = exp(-pow((d.y - .13 - wob)*13., 2.)) + .6*exp(-pow((d.y - .24 + wob)*18., 2.));
  float rays = .55 + .45*noise(vec2(az*28., T*.8));
  c += mix(vec3(.05,.85,.55), vec3(.45,.20,.90), sst(.10,.26,d.y))*ribbon*rays*aurora*.55;
  vec3 od = normalize(orb); float od2 = distance(d, od);
  c = mix(c, mix(vec3(1.,.93,.70), vec3(.85,.90,1.), night)*1.5, sst(.028,.025,od2));
  c += mix(vec3(1.,.55,.20), vec3(.25,.35,.60), night)*exp(-od2*7.)*.35;
  // a sea of clouds far below
  if(d.y < -.04){
    vec2 p = d.xz/(-d.y)*2.2;
    float n = noise(p*.9 + vec2(sin(T*.31416), cos(T*.31416))*.6)*.65 + noise(p*2.7)*.35;
    float puff = sst(.42,.72,n);
    vec3 cc = mix(horizon*.75, cloud, floor(puff*4.+.5)/4.);
    c = mix(c, cc, sst(-.04,-.20,d.y));
  }
  frag = vec4(c,1.);
}
"""

POST_FS = """#version 330
in vec2 uv; out vec4 frag; uniform sampler2D scene, depth;
float lin(vec2 p){ float z = texture(depth,p).r*2.-1.; return 2.*.1*80./(80.+.1 - z*(80.-.1)); }
void main(){
  vec2 px = 1./vec2(textureSize(scene,0));
  vec3 c = texture(scene, uv).rgb, bloom = vec3(0.);
  float d = lin(uv), edge = 0.;
  for(int i=0;i<4;i++){ vec2 o = vec2[4](vec2(1,0),vec2(-1,0),vec2(0,1),vec2(0,-1))[i];
    edge = max(edge, lin(uv+o*px) - d); }
  c *= 1. - .45*smoothstep(.10, .35, edge/max(d*.12, .6))*step(d, 30.);          // ink outline
  for(int l=1;l<=5;l++){ vec2 q = px*exp2(float(l));
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) bloom += max(textureLod(scene, uv+vec2(i,j)*q, float(l)).rgb - .75, 0.)/45.; }
  c += bloom*1.2;
  c = c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
  c = pow(clamp(c,0.,1.), vec3(1./2.2));
  c *= 1. - .42*pow(length((uv-.5)*vec2(1.,1.15)), 2.4);
  ivec2 p = ivec2(gl_FragCoord.xy)&3;
  int b[16] = int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);
  c = floor(c*26. + (float(b[p.x+4*p.y])+.5)/16.)/26.;
  frag = vec4(c,1.);
}
"""


def sm(a, b, t):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


# time of day and season: t, sky top, horizon, clouds, sun colour, ambient, sun elevation, night, aurora
MOODS = [
    (0.0,  (.004,.008,.035), (.030,.060,.150), (.10,.14,.28), (.22,.34,.66), (.10,.14,.28), 38, 1.0, 1.0),
    (3.0,  (.006,.012,.045), (.050,.075,.170), (.13,.16,.30), (.24,.34,.62), (.11,.15,.29), 36, 1.0, .8),
    (4.6,  (.10,.13,.35),    (.70,.22,.18),    (1.0,.50,.36), (1.20,.60,.34), (.27,.22,.33), 14, .25, 0),
    (6.6,  (.015,.11,.45),   (.16,.36,.72),    (.90,.66,.78), (1.15,.98,.80), (.36,.42,.56), 40, 0, 0),
    (9.6,  (.004,.07,.38),   (.05,.29,.66),    (.66,.82,.96), (1.30,1.14,.88), (.34,.42,.55), 58, 0, 0),
    (11.3, (.07,.06,.24),    (.55,.10,.14),    (.80,.26,.34), (.95,.40,.22), (.24,.18,.35), 13, .45, 0),
    (12.5, (.006,.012,.06),  (.09,.05,.20),    (.30,.20,.42), (.30,.30,.62), (.15,.15,.32), 25, .9, 0),
    (13.6, (.16,.20,.46),    (.60,.22,.10),    (.95,.52,.24), (1.45,.88,.40), (.34,.27,.30), 27, .05, 0),
    (16.4, (.11,.10,.30),    (.80,.30,.24),    (.85,.42,.35), (1.05,.52,.28), (.27,.20,.30), 13, .35, 0),
    (18.6, (.006,.012,.045), (.045,.075,.170), (.12,.16,.30), (.24,.35,.66), (.10,.14,.29), 36, 1.0, .8),
]


def mood(t):
    keys = MOODS + [(LOOP, *MOODS[0][1:])]
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= t)
    a, b = keys[i], keys[i + 1]
    k = sm(a[0], b[0], t)
    return [np.array(x, float) * (1 - k) + np.array(y, float) * k for x, y in zip(a[1:], b[1:])]


class Tree:
    """Grows the trunk and branches, and remembers where the leaves go."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.verts, self.twigs = [], []
        for k in range(6):                                  # roots
            a = k * TAU / 6 + self.rng.normal(0, .2)
            end = np.array([math.cos(a) * .55, .14, math.sin(a) * .55])
            self.tube([np.array([0, .42, 0]), np.array([end[0] * .4, .22, end[2] * .4]), end], [.15, .09, .015])
        self.grow(np.array([0.0, 0.12, 0.0]), unit(np.array([.12, 1, .04])), 1.15, .23, 0)
        self.lamp = None

    def tube(self, pts, radii, sides=9):
        rings = []
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            u = unit(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]))
            v = np.cross(d, u)
            ang = np.linspace(0, TAU, sides + 1)
            n = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
            rings.append((p + n * radii[i], n))
        for (p0, n0), (p1, n1) in zip(rings, rings[1:]):
            for j in range(sides):
                for p, n in ((p0[j], n0[j]), (p1[j], n1[j]), (p0[j+1], n0[j+1]), (p0[j+1], n0[j+1]), (p1[j], n1[j]), (p1[j+1], n1[j+1])):
                    self.verts.append((*p, *n, 2))

    def grow(self, start, d, length, radius, depth):
        rng = self.rng
        bend = rng.normal(0, .22, 3)
        mid = start + d * length * .5 + bend * length * .25
        end = start + d * length + bend * length * .12
        self.tube([start, mid, end], [radius, radius * .82, radius * .66], 10 if depth < 2 else 6)
        if depth >= 2:
            for f in (.55, .85, 1.0):
                self.twigs.append((start + (end - start) * f, depth))
        if depth >= 5:
            return
        kids = 3 if depth in (0, 1) else 2
        phase = rng.uniform(0, TAU)
        for k in range(kids):
            a = phase + k * TAU / kids + rng.normal(0, .3)
            side = np.array([math.cos(a), 0, math.sin(a)])
            spread = rng.uniform(.65, 1.05)
            nd = unit(d * math.cos(spread) + side * math.sin(spread) + [0, .22, 0])
            self.grow(end, nd, length * rng.uniform(.66, .80), radius * (.62 if kids == 3 else .66), depth + 1)


def island_mesh(rng):
    """top disc and jagged rock underneath"""
    n_a, verts = 96, []
    ang = np.linspace(0, TAU, n_a + 1)
    wob = 1 + .05 * np.sin(ang * 3 + 1) + .03 * np.sin(ang * 7)
    def top(r, i):
        x, z = math.cos(ang[i]) * r * wob[i], math.sin(ang[i]) * r * wob[i]
        return np.array([x, .20 * (1 - r * r / ISLAND ** 2), z])
    rs = np.linspace(0, ISLAND, 18)
    for a, b in zip(rs, rs[1:]):
        for i in range(n_a):
            for p in (top(a, i), top(b, i), top(a, i + 1), top(a, i + 1), top(b, i), top(b, i + 1)):
                verts.append((*p, *unit(np.array([p[0] * .09, 1, p[2] * .09])), 0))
    levels = 16
    jag = rng.uniform(.72, 1.12, (levels, n_a))
    jag[0] = 1
    def rock(j, i):
        f = j / (levels - 1)
        r = ISLAND * (1 - f) ** .75 * jag[j, i % n_a] * wob[i] if j < levels - 1 else 0
        return np.array([math.cos(ang[i]) * r, -2.3 * f ** 1.1 * (jag[j, i % n_a] if j else 1), math.sin(ang[i]) * r])
    for j in range(levels - 1):
        for i in range(n_a):
            for tri in ((rock(j, i), rock(j, i+1), rock(j+1, i)), (rock(j+1, i), rock(j, i+1), rock(j+1, i+1))):
                n = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
                if n @ np.array([tri[0][0], -.3, tri[0][2]]) < 0:
                    n = -n
                verts.extend((*p, *n, 1) for p in tri)
    return verts


def box(c, sx, sy, sz, kind):
    out = []
    for axis in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[axis] = s
            u, v = np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3]
            q = [(n + u * a + v * b) * [sx, sy, sz] + c for a, b in ((-1,-1), (1,-1), (-1,1), (-1,1), (1,-1), (1,1))]
            out.extend((*p, *n, kind) for p in q)
    return out


class Renderer:
    def __init__(self, ctx, seed=SEED):
        self.ctx = ctx
        rng = np.random.default_rng(seed + 100)
        tree = Tree(seed)
        twigs = np.array([p for p, _ in tree.twigs])
        outer = twigs[(np.abs(np.hypot(twigs[:, 0], twigs[:, 2]) - 1.0) < .5) & (twigs[:, 1] > 1.3)]
        hang = outer[np.argmin(np.abs(outer[:, 1] - 1.85))] if len(outer) else twigs[0]
        self.lamp = hang - [0, .42, 0]
        solid = island_mesh(rng) + tree.verts
        solid += box(self.lamp, .075, .095, .075, 3) + box(self.lamp + [0, .11, 0], .095, .018, .095, 2)
        solid += box(self.lamp + [0, .27, 0], .006, .16, .006, 2)

        prog = lambda v, f: ctx.program(vertex_shader=v, fragment_shader=f)
        self.mesh, self.leaf, self.grass = prog(MESH_VS, MESH_FS), prog(LEAF_VS, LEAF_FS), prog(GRASS_VS, GRASS_FS)
        self.point, self.sky, self.post = prog(POINT_VS, POINT_FS), prog(SKY_VS, SKY_FS), prog(SKY_VS, POST_FS)
        buf = lambda a: ctx.buffer(np.asarray(a, "f4").tobytes())
        self.mesh_vao = ctx.vertex_array(self.mesh, [(buf(solid), "3f 3f 1f", "pos", "nor", "kind")])
        quad = buf([-1, -1, 1, -1, -1, 1, 1, 1])

        # leaves cluster around the twigs
        pick = rng.integers(len(twigs), size=LEAVES)
        off = rng.normal(0, 1, (LEAVES, 3))
        off /= np.linalg.norm(off, axis=1, keepdims=True)
        anchor = twigs[pick] + off * rng.uniform(.03, .23, (LEAVES, 1)) * [1.0, 1.55, 1.0]
        centre = twigs.mean(0)
        outw = anchor - centre
        outw /= np.linalg.norm(outw, axis=1, keepdims=True)
        outw = .6 * outw + .4 * off
        dist = np.linalg.norm(anchor - [0, 1.4, 0], axis=1)
        order = (dist - dist.min()) / (dist.max() - dist.min())
        leaves = np.column_stack([anchor, outw, rng.uniform(0, 1, (LEAVES, 4)), order])
        self.leaf_vao = ctx.vertex_array(self.leaf, [(quad, "2f", "corner"), (buf(leaves), "3f 3f 4f 1f/i", "anchor", "outw", "rnd", "order")])
        r, a = ISLAND * .97 * np.sqrt(rng.uniform(.01, 1, 2600)), rng.uniform(0, TAU, 2600)
        blades = np.column_stack([r * np.cos(a), .20 * (1 - r * r / ISLAND ** 2), r * np.sin(a), rng.uniform(0, 1, (2600, 4))])
        self.grass_vao = ctx.vertex_array(self.grass, [(quad, "2f", "corner"), (buf(blades), "3f 4f/i", "anchor", "rnd")])
        self.rand = rng.uniform(0, 1, (900, 5))
        self.pbuf = ctx.buffer(reserve=4000 * 32, dynamic=True)
        self.points = ctx.vertex_array(self.point, [(self.pbuf, "3f 4f 1f", "pos", "color", "radius")])
        self.sky_vao, self.post_vao = ctx.vertex_array(self.sky, []), ctx.vertex_array(self.post, [])

        self.tex = ctx.texture((W, H), 4, dtype="f2")
        self.depth = ctx.depth_texture((W, H))
        self.depth.compare_func = ""
        self.hdr = ctx.framebuffer([self.tex], self.depth)
        self.smap = ctx.depth_texture((1024, 1024))
        self.smap.compare_func = "<="
        self.sfbo = ctx.framebuffer(depth_attachment=self.smap)
        self.out = ctx.simple_framebuffer((W, H))

    @staticmethod
    def put(prog, **values):
        for name, v in values.items():
            if name in prog:
                if isinstance(v, np.ndarray) and v.ndim == 2:
                    prog[name].write(v.astype("f4").tobytes())
                else:
                    prog[name].value = tuple(v) if isinstance(v, (np.ndarray, list, tuple)) else v

    def particles(self, t, night):
        d = self.rand
        rows = []
        def add(p, col, alpha, size):
            n = len(p)
            rows.append(np.column_stack([p, np.broadcast_to(col, (n, 3)), np.broadcast_to(alpha, (n,)), np.broadcast_to(size, (n,))]))
        # falling snow
        snow = max(1 - sm(3.0, 4.6, t), sm(17.9, 19.0, t))
        if snow > 0:
            u = (d[:, 1] - t / LOOP * (4 + np.floor(d[:, 3] * 3))) % 1
            p = np.column_stack([(d[:, 0] - .5) * 6 + .15 * np.sin(TAU * (t / 4 + d[:, 4])), u * 5.5 - .8, (d[:, 2] - .5) * 6])
            add(p, (.9, .94, 1.), snow * np.sin(math.pi * u) * .9, .008 + .012 * d[:, 4])
        # meltwater dripping off the edge
        if 3.6 < t < 6.4:
            e = d[:60]
            a, u = e[:, 0] * TAU, (t * 1.3 + e[:, 1]) % 1
            p = np.column_stack([np.cos(a) * ISLAND * .99, -u * u * 2.6, np.sin(a) * ISLAND * .99])
            add(p, (.6, .85, 1.3), np.sin(math.pi * u) * sm(3.6, 4.2, t) * (1 - sm(5.6, 6.4, t)), .014)
        # butterflies: a body and two beating wings
        fly = sm(7.4, 8.4, t) * (1 - sm(11.0, 11.8, t))
        if fly > 0:
            for k in range(9):
                e = d[100 + k]
                a = e[0] * TAU + t * TAU / 10 * (1 if k % 2 else -1)
                c = np.array([math.cos(a) * (1.0 + .7 * e[1]), .7 + 1.9 * e[2] + .25 * math.sin(t * 3 + k), math.sin(a) * (1.0 + .7 * e[1])])
                side = np.array([math.cos(a), 0, math.sin(a)])
                flap = abs(math.sin(t * 17 + k * 2))
                pts = [c] + [c + side * s * j * .040 * (.25 + flap) + [0, .022 * j * (1 - flap), 0] for s in (-1, 1) for j in (1, 2)]
                col = ((1.6, .9, .15), (.35, .85, 1.7), (1.7, .45, .75))[k % 3]
                add(np.array(pts), col, fly, [.012, .030, .024, .030, .024])
        # fireflies at dusk
        glow = sm(10.9, 11.7, t) * (1 - sm(12.7, 13.4, t))
        if glow > 0:
            e = d[200:330]
            a = e[:, 0] * TAU + np.sin(t * .9 + e[:, 3] * 9) * .3
            r = .5 + 1.9 * e[:, 1]
            p = np.column_stack([np.cos(a) * r, .3 + 2.6 * e[:, 2] * glow + .1 * np.sin(t * 2 + e[:, 4] * 9), np.sin(a) * r])
            add(p, (3.0, 2.4, .4), glow * (.5 + .5 * np.abs(np.sin(t * 3 + e[:, 3] * 20))), .030)
        # lantern halo
        add(self.lamp[None], (1.3, .65, .2), .30 * night, .20)
        return np.concatenate(rows).astype("f4")

    def draw(self, t):
        """render time t; returns an (H, W, 3) array, top row first"""
        ctx = self.ctx
        t = (t % YEAR_SECONDS) * LOOP / YEAR_SECONDS      # real seconds to story time
        top, horizon, cloud, sun, amb, elev, night, aurora = mood(t)
        night, aurora, elev = float(night), float(aurora), math.radians(float(elev))
        orbit = TAU * CAMERA_TURNS * t / LOOP + .35
        close = sm(16.2, 17.6, t) * (1 - sm(18.2, 19.6, t))        # lean in for the last leaf
        dist = 12.6 - 3.8 * close
        eye = np.array([math.sin(orbit) * dist, 3.4 + .45 * math.sin(TAU * t / LOOP * 2), math.cos(orbit) * 11.2])
        target = np.array([0.0, 1.05, 0.0]) + (LAND * .5 - [0, .15, 0]) * close
        f = unit(target - eye); r = unit(np.cross(f, [0, 1, 0])); u = np.cross(r, f)
        tan_f = math.tan(math.radians(19))
        view = np.eye(4); view[:3, :3] = [r, u, -f]; view[:3, 3] = -view[:3, :3] @ eye
        proj = np.array([[H / W / tan_f, 0, 0, 0], [0, 1 / tan_f, 0, 0], [0, 0, -80.1 / 79.9, -16 / 79.9], [0, 0, -1, 0]])
        vp = (proj @ view).T
        # the sun and moon swing with the camera so the light stays dramatic
        az = orbit + 1.15
        sun_dir = unit(np.array([math.sin(az) * math.cos(elev), math.sin(elev), math.cos(az) * math.cos(elev)]))
        orb = unit(f * 1.0 - r * .11 + u * (.19 + .07 * math.sin(elev)))
        lf = -sun_dir; lr = unit(np.cross(lf, [0, 1, 0])); lu = np.cross(lr, lf)
        lview = np.eye(4); lview[:3, :3] = [lr, lu, -lf]; lview[:3, 3] = -lview[:3, :3] @ (sun_dir * 8 + [0, 1.2, 0])
        lproj = np.diag([1 / 3.0, 1 / 3.0, -2 / 14.0, 1.0]); lproj[2, 3] = -16 / 14.0
        lightvp = (lproj @ lview).T
        common = dict(T=float(t), vp=vp, lightvp=lightvp, sunDir=sun_dir, sunCol=sun, ambCol=amb, eye=eye,
                      lamp=self.lamp, night=night, shadowMap=0)

        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        self.sfbo.use(); ctx.clear(depth=1.0)
        for prog, vao, inst, mode in ((self.mesh, self.mesh_vao, 1, moderngl.TRIANGLES),
                                      (self.leaf, self.leaf_vao, LEAVES, moderngl.TRIANGLE_STRIP)):
            self.put(prog, **{**common, "vp": lightvp, "shadowMap": 1})
            vao.render(mode, instances=inst)
        self.hdr.use(); ctx.clear(depth=1.0)
        self.smap.use(0)
        self.put(self.sky, T=float(t), cam=np.array([r, u, f]), top=top, horizon=horizon, cloud=cloud, orb=orb,
                 tanF=tan_f, aurora=aurora, night=night)
        self.sky_vao.render(moderngl.TRIANGLES, vertices=3)
        for prog, vao, inst, mode in ((self.mesh, self.mesh_vao, 1, moderngl.TRIANGLES),
                                      (self.leaf, self.leaf_vao, LEAVES, moderngl.TRIANGLE_STRIP),
                                      (self.grass, self.grass_vao, 2600, moderngl.TRIANGLE_STRIP)):
            self.put(prog, **common)
            vao.render(mode, instances=inst)

        # the last leaf, and everything that floats
        data = self.particles(t, night)
        if 16.3 < t < 18.3:
            k = sm(16.3, 18.0, t)
            start = self.lamp + [.15, .9, .1]
            end = np.array([LAND[0], .20 * (1 - (LAND[0] ** 2 + LAND[2] ** 2) / ISLAND ** 2) + .04, LAND[2]])
            p = start + (end - start) * k + np.array([math.sin(k * 14), 0, math.cos(k * 11)]) * .22 * (1 - k)
            flap = .03 * math.sin(t * 9) * (1 - k)
            leaf = [(*(p + [dx, dx * flap * 10, 0]), 2.4, .75, .12, 1 - sm(18.05, 18.3, t), s)
                    for dx, s in ((-.07, .11), (0, .15), (.07, .10))]
            leaf.append((*p, 1.5, .55, .1, .25 * (1 - sm(18.05, 18.3, t)), .34))
            data = np.concatenate([data, np.array(leaf, "f4")])
        ctx.enable(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE)
        ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        self.put(self.point, **common)
        self.hdr.depth_mask = False
        self.pbuf.write(data.tobytes())
        self.points.render(moderngl.POINTS, vertices=len(data))
        self.hdr.depth_mask = True

        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.tex.build_mipmaps()
        self.out.use()
        self.tex.use(0); self.depth.use(1)
        self.put(self.post, scene=0, depth=1)
        self.post_vao.render(moderngl.TRIANGLES, vertices=3)
        return np.frombuffer(self.out.read(components=3), np.uint8).reshape(H, W, 3)[::-1]


def upscale(a, k):
    return a.repeat(k, 0).repeat(k, 1)


def export(renderer, path):
    if not shutil.which("ffmpeg"):
        raise SystemExit("FFmpeg not found. Install it, open a new terminal and try again (see README).")
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W * SCALE}x{H * SCALE}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                             "-pix_fmt", "yuv420p", "-crf", "17", path], stdin=subprocess.PIPE)
    total = int(YEAR_SECONDS * FPS)
    for n in range(total):
        proc.stdin.write(upscale(renderer.draw(n / FPS), SCALE).tobytes())
        if n % FPS == 0:
            print(f"frame {n}/{total}", flush=True)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("FFmpeg failed.")
    print("saved", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=SEED, help="grow a different tree")
    ap.add_argument("--video", metavar="FILE", help="export one loop as MP4")
    ap.add_argument("--snap", metavar="TIMES", help="save PNG stills, e.g. 1,7,10,15")
    ap.add_argument("--out", default="snaps")
    args = ap.parse_args()
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame

    renderer = Renderer(moderngl.create_standalone_context(require=330), args.seed)

    def surface(a):
        return pygame.surfarray.make_surface(a.swapaxes(0, 1))

    if args.video:
        return export(renderer, args.video)
    if args.snap:
        os.makedirs(args.out, exist_ok=True)
        for t in map(float, args.snap.split(",")):
            path = os.path.join(args.out, f"one_year_{t:05.2f}.png")
            pygame.image.save(surface(upscale(renderer.draw(t), SCALE)), path)
            print("saved", path)
        return
    pygame.init()
    fit = min(1.0, (pygame.display.Info().current_h - 90) / H)
    screen = pygame.display.set_mode((int(W * fit), int(H * fit)))
    pygame.display.set_caption("One Year")
    clock, start = pygame.time.Clock(), pygame.time.get_ticks()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                start = pygame.time.get_ticks()
        frame = surface(renderer.draw((pygame.time.get_ticks() - start) / 1000))
        screen.blit(pygame.transform.scale(frame, screen.get_size()), (0, 0))
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
