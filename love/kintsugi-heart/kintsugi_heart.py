#!/usr/bin/env python3
"""Kintsugi Heart: a glass heart falls, shatters, and is drawn back together by a stream of gold.

A 16 s seamless loop in 3D pixel art.
"""
import argparse, math, os, shutil, subprocess
import moderngl
import numpy as np

# ============================ SETTINGS: change these, save, and run again ============================
GLASS_COLOR = (158, 5, 19)        # red, green, blue (0-255). Try (10, 90, 170) for a blue heart
GOLD_COLOR = (255, 158, 18)       # the seams and the stream. Try (200, 215, 235) for silver
MOON_COLOR = (50, 85, 190)        # light from the window. Try (190, 100, 40) for sunset
THREAD_COLOR = (140, 5, 13)
SHARDS = 24                       # number of pieces (8 to 40)
HEART_SIZE = 0.62                 # 0.4 small ... 0.8 large
SWING = 0.13                      # how far the heart swings (0 = still)
SEED = 3                          # a different number gives a different break
T_SNAP = 2.7                      # second at which the thread snaps (1.0 to 3.5)
T_GOLD = 6.6                      # second at which the gold starts (5.0 to 7.0)
GOLD_SECONDS = 3.4                # how long the gold takes to collect the shards (1.5 to 3.4)
# =====================================================================================================

W, H, SCALE, FPS, LOOP = 360, 640, 3, 60, 16.0
N, S = SHARDS, HEART_SIZE
HANG, LOW = 2.35, 1.05            # heart height when hanging / when reassembled
T_HIT = T_SNAP + 0.75             # the heart reaches the floor
TAU = math.tau

# ------------------------------------------------------------------ shaders
def _vec(rgb):
    return "vec3(%.4f,%.4f,%.4f)" % tuple(c / 255 for c in rgb)


COMMON = "#version 330\n" + "".join(f"#define {k} {_vec(v)}\n" for k, v in (
    ("GLASS", GLASS_COLOR), ("GOLD", GOLD_COLOR), ("MOON", MOON_COLOR), ("THREAD", THREAD_COLOR))) + """
const vec3 LDIR = normalize(vec3(0., -.55, .83));        // window light travels this way
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+1.),f.x), f.y); }
// arched window on the back wall, z = -4
float windowAt(vec2 w){
  vec2 q = w - vec2(0., 4.35);
  float d = q.y < .9 ? max(abs(q.x)-1.35, -q.y-1.75) : length(q-vec2(0,.9))-1.35;
  float bars = min(min(abs(q.x), abs(abs(q.x)-.68)), min(abs(q.y-.9), abs(q.y+.45)));
  return smoothstep(.04, -.04, d)*smoothstep(.025, .065, bars);
}
float lit(vec3 p){ float k = (p.z + 4.)/LDIR.z; return k > 0. ? windowAt((p - LDIR*k).xy) : 0.; }
"""

QUAD_VS = """#version 330
out vec2 uv; void main(){ uv = vec2(gl_VertexID&1, gl_VertexID>>1)*2.; gl_Position = vec4(uv*2.-1., 0., 1.); }"""

ROOM_FS = COMMON + """
#define NP %d
in vec2 uv; out vec4 frag;
uniform mat3 cam; uniform vec3 eye, heart; uniform float T, tanF, drawn, cool, shine;
uniform vec2 path[NP];
vec3 wallColor(vec3 p){
  float brick = step(.04, fract(p.y*2.2))*step(.02, fract(p.x*1.1 + .5*floor(p.y*2.2)));
  vec3 c = vec3(.030,.022,.040)*(.6 + .4*brick + .35*noise(p.xy*5.));
  float w = windowAt(p.xy);
  vec3 sky = mix(MOON*.8, MOON*1.5 + .25, smoothstep(2.6, 6.2, p.y));
  sky += vec3(.9,.95,1.)*smoothstep(.34,.30,length(p.xy-vec2(.55,5.1)));
  return mix(c, sky*.62, w);
}
void main(){
  vec3 rd = normalize(cam*vec3((uv.x*2.-1.)*tanF*.5625, (uv.y*2.-1.)*tanF, 1.));
  float tw = rd.z < 0. ? (-4. - eye.z)/rd.z : 1e3, tf = rd.y < 0. ? -eye.y/rd.y : 1e3;
  float tm = min(min(tw, tf), 40.);
  vec3 p = eye + rd*tm, c = vec3(.012,.008,.02);
  if(tw < tf && tw < 40.) c = wallColor(p);
  else if(tf < 40.){                                            // black lacquer floor
    float plank = step(.015, fract(p.x*1.6));
    c = vec3(.016,.010,.020)*(.7 + .5*noise(p.xz*vec2(14.,1.5)))*(.6+.4*plank);
    c += MOON*.26*lit(p)*(.7+.3*noise(p.xz*30.));
    vec3 rr = vec3(rd.x, -rd.y, rd.z);
    if(rr.z < 0.){ vec3 q = p + rr*((-4.-p.z)/rr.z); if(q.y < 7.) c += wallColor(q)*.22*pow(1.-abs(rd.y), 2.); }
    c *= 1. - .55*exp(-3.*dot(p.xz-heart.xz, p.xz-heart.xz))*smoothstep(2.8,.2,heart.y);
    // the stream of molten gold, drawn along the path through the shards
    float best = 9., along = 0., run = 0., head = 9.; vec2 tip = path[0];
    for(int i = 0; i < NP-1; i++){
      vec2 a = path[i], b = path[i+1], ab = b-a; float len = max(length(ab), 1e-4);
      vec2 wob = vec2(noise(p.xz*4.), noise(p.xz*4.+7.)) - .5;
      float h = clamp(dot(p.xz + wob*.14 - a, ab)/(len*len), 0., 1.), s = run + h*len;
      float d = length(p.xz + wob*.14 - a - ab*h);
      if(s < drawn && d < best){ best = d; along = s; }
      if(drawn > run && drawn <= run+len) tip = a + ab*(drawn-run)/len;
      run += len;
    }
    if(drawn > 0.){
      float wd = .028 + .020*noise(vec2(along*5., 3.));
      vec3 metal = mix(GOLD*.7, GOLD*1.3 + .25, smoothstep(.35,.75, noise(vec2(along*9.-T*5., best*40.))));
      metal = mix(metal, GOLD*.2, cool);
      c = mix(c, metal, step(best, wd)*(1.-smoothstep(.8,1.,cool)));
      c += GOLD*.5*exp(-best*11.)*.5*(1.-cool) + GOLD*1.3*exp(-40.*dot(p.xz-tip,p.xz-tip))*(1.-cool);
    }
  }
  // the mended seams cast a turning web of gold light on the floor and walls
  if(tm < 40. && shine > 0.){
    vec3 d = normalize(p - heart); float a = atan(d.z, d.x) + T*.7;
    vec2 g = vec2(a*5.0929, d.y*7.);                              // 32 noise cells per turn
    float n = noise(vec2(mod(g.x, 32.), g.y)), web = 1. - smoothstep(.0, .045, abs(n - .5));
    c += GOLD*.5*web*shine*exp(-.33*distance(p, heart));
  }
  // shaft of light: march through the air between the eye and the surface
  float fog = 0., dt = min(tm, 14.)/36.;
  float j = hash(gl_FragCoord.xy);
  for(int i = 0; i < 36; i++){
    vec3 q = eye + rd*dt*(float(i)+j);
    if(q.z > -3.9) fog += lit(q)*(.55 + .9*noise(q.xy*2.3 + vec2(T*TAUW, q.z)))*dt;
  }
  c += MOON*.37*fog*.085;
  frag = vec4(c, 1.);
}
""".replace("TAUW", ".3927")

SHARD_VS = """#version 330
in vec3 pos, nor; uniform mat3 rot; uniform vec3 shift, centre; uniform mat4 vp; uniform float size, mirror;
out vec3 lp, wp, wn;
void main(){
  lp = pos; wp = shift + rot*(pos - centre)*size; wn = rot*nor;
  if(mirror > .5){ wp.y = -wp.y; wn.y = -wn.y; }
  gl_Position = vp*vec4(wp, 1.);
}"""

SHARD_FS = COMMON + """
#define N %d
in vec3 lp, wp, wn; out vec4 frag;
uniform vec3 sites[N], eye; uniform int me; uniform float gold, T, mirror, broken, flash;
void main(){
  vec3 S = sites[me]; float own = dot(lp-S, lp-S), e = 9.;
  for(int j = 0; j < N; j++){
    if(j == me) continue;
    e = min(e, (dot(lp-sites[j], lp-sites[j]) - own)/(2.*distance(S, sites[j])));
  }
  if(e < 0.) discard;
  vec3 up = wp; if(mirror > .5) up.y = -up.y;
  vec3 v = normalize(eye - (mirror > .5 ? vec3(wp.x, wp.y, wp.z) : wp)), n = normalize(wn);
  bool inner = dot(n, v) < 0.; if(inner) n = -n;
  vec3 L = -LDIR; if(mirror > .5) L.y = -L.y;
  float light = .25 + .75*lit(up);
  float dif = max(dot(n, L), 0.), fres = pow(1. - max(dot(n, v), 0.), 2.5);
  vec3 r = reflect(-v, n);
  float spec = pow(max(dot(r, L), 0.), 60.), spec2 = pow(max(dot(r, normalize(vec3(.8,.5,.4))), 0.), 30.);
  float deep = .25 + .5*noise(lp.xy*1.6 + lp.z) + .25*lp.y;
  vec3 c = mix(GLASS*.16, GLASS, clamp(.55*dif*light + .45*deep + .25*fres, 0., 1.));
  c += (GLASS*1.3 + .06)*pow(max(dot(-v, -L)*.5+.5, 0.), 3.)*.35;            // light through the glass
  c = floor(c*11. + .5)/11.;                                                  // cel bands
  c += mix(GLASS, vec3(1.), .4)*fres*.7 + vec3(1.3)*step(.5, spec)*light + vec3(.45,.60,1.)*step(.45, spec2)*.8;
  if(inner) c = c*.4;
  if(broken > .5 && e < .014) c = mix(GLASS, vec3(1.), .6);                          // bright broken edge
  float g = gold*(1. - smoothstep(.0, .02, e - .030 - .012*noise(lp.xy*19.)));
  if(g > .02){
    float f = noise(lp.xy*38. + lp.z*31.);
    vec3 m = f > .62 ? GOLD*1.3 + .25 : f > .35 ? GOLD : GOLD*.5;
    m += (GOLD*.5 + .6)*step(abs(fract((lp.x+lp.y)*.4 - T*.25)-.5), .03);
    c = mix(c, m, g);
  }
  c += GOLD*flash;
  float a = mirror > .5 ? .30*exp(-up.y*.9) : 1.;
  frag = vec4(c*a, a);
}
"""

POINT_VS = """#version 330
in vec3 pos; in vec4 color; in float radius; uniform mat4 vp; out vec4 col;
void main(){ gl_Position = vp*vec4(pos,1.); gl_PointSize = clamp(radius*600./max(gl_Position.w,.1), 1., 6.); col = color; }"""
POINT_FS = """#version 330
in vec4 col; out vec4 frag;
void main(){ vec2 q = gl_PointCoord - .5; if(abs(q.x)+abs(q.y) > .55) discard; frag = vec4(col.rgb*col.a, 0.); }"""

LINE_VS = """#version 330
in vec3 pos; uniform mat4 vp; void main(){ gl_Position = vp*vec4(pos,1.); }"""
LINE_FS = COMMON + """
out vec4 frag; void main(){ frag = vec4(THREAD, 1.); }"""

POST_FS = """#version 330
in vec2 uv; out vec4 frag; uniform sampler2D scene;
void main(){
  vec3 c = texture(scene, uv).rgb, bloom = vec3(0.);
  for(int l = 1; l <= 5; l++){ vec2 px = exp2(float(l))/vec2(textureSize(scene, 0));
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) bloom += max(textureLod(scene, uv+vec2(i,j)*px, float(l)).rgb - .6, 0.)/45.; }
  c += bloom*1.3;
  c = c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
  c = pow(clamp(c,0.,1.), vec3(1./2.2));
  c *= 1. - .5*pow(length((uv-.5)*vec2(1.,1.2)), 2.2);
  ivec2 p = ivec2(gl_FragCoord.xy) & 3;
  int bayer[16] = int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);
  c = floor(c*22. + (float(bayer[p.x + 4*p.y])+.5)/16.)/22.;                    // pixel-art banding
  frag = vec4(c, 1.);
}
"""


# ------------------------------------------------------------------ maths
def sm(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


def quat(axis, angle):
    return np.array([math.cos(angle / 2), *(unit(np.asarray(axis, float)) * math.sin(angle / 2))])


def slerp(a, b, t):
    d = float(a @ b)
    if d < 0:
        b, d = -b, -d
    if d > 0.999:
        return unit(a + (b - a) * t)
    th = math.acos(d)
    return (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)


def qmul(a, b):
    return np.array([a[0] * b[0] - a[1:] @ b[1:], *(a[0] * b[1:] + b[0] * a[1:] + np.cross(a[1:], b[1:]))])


def mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def heart_f(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    return (x * x + 2.25 * z * z + y * y - 1) ** 3 - x * x * y ** 3 - 0.1125 * z * z * y ** 3


def heart_mesh(ns=150, nu=220):
    """vertices, normals and triangles of the heart surface"""
    th, ph = np.meshgrid(np.linspace(0, math.pi, ns), np.linspace(0, TAU, nu), indexing="ij")
    d = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1)
    lo, hi = np.zeros(th.shape), np.full(th.shape, 2.0)
    for _ in range(28):
        r = (lo + hi) / 2
        inside = heart_f(d * r[..., None]) < 0
        lo, hi = np.where(inside, r, lo), np.where(inside, hi, r)
    v = (d * lo[..., None]).reshape(-1, 3)
    n = np.stack([heart_f(v + e) - heart_f(v - e) for e in np.eye(3) * 1e-3], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    i = np.arange(ns * nu).reshape(ns, nu)
    a, b, c, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel()
    return v, n, np.concatenate([np.stack([a, b, c], 1), np.stack([c, b, e], 1)])


# ------------------------------------------------------------------ the story
class Story:
    """Where every shard, the camera and the gold are at time t."""

    def __init__(self, seed, verts):
        rng = np.random.default_rng(seed)
        sites = [verts[rng.integers(len(verts))]]
        for _ in range(N - 1):
            far = np.min([np.linalg.norm(verts - s, axis=1) for s in sites], axis=0)
            far *= rng.uniform(0.75, 1.0, len(far))
            sites.append(verts[far.argmax()])
        self.sites = np.array(sites)
        owner = np.argmin([np.linalg.norm(verts - s, axis=1) for s in sites], axis=0)
        self.cells = [verts[owner == i] for i in range(N)]
        self.cent = np.array([c.mean(0) for c in self.cells])
        self.rest_q, self.rest_p, self.burst = [], [], []
        radii = np.linspace(0.32, 1.85, N)
        angles = np.cumsum(0.62 / radii ** 0.8)          # one clean spiral, evenly spaced
        for i in range(N):
            normal = unit(self.sites[i] * [1, 1, 2.0])
            up = np.array([0.0, 1.0, 0.0])
            axis = np.cross(normal, up)
            q = quat(axis if np.linalg.norm(axis) > 1e-6 else (1, 0, 0), math.acos(np.clip(normal @ up, -1, 1)))
            q = qmul(quat(up, rng.uniform(0, TAU)), q)
            radius = radii[i]
            low = ((self.cells[i] - self.cent[i]) @ mat(q).T)[:, 1].min()
            self.rest_q.append(q)
            self.rest_p.append(np.array([radius * math.cos(angles[i]), -low * S + 0.008, radius * math.sin(angles[i]) * 0.85]))
            self.burst.append((unit(rng.normal(0, 1, 3)), rng.uniform(5, 11), rng.uniform(0.35, 0.8)))
        # the gold visits the shards in order of angle, spiralling outwards from the middle
        self.order = list(range(N))
        self.path = np.array([[0.0, 0.0]] + [self.rest_p[i][[0, 2]] for i in self.order])
        self.run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.path, axis=0), axis=1))])
        self.reach = [T_GOLD + GOLD_SECONDS * (k + 1) / N for k in range(N)]
        dust = rng.uniform(0, 1, (420, 4))
        self.dust = dust
        self.chips = rng.normal(0, 1, (260, 3))

    def hang_pose(self, t):
        """a slow pendulum on the thread; periodic over the loop"""
        swing = SWING * math.sin(TAU * t / 4.0)
        twist = 0.45 * math.sin(TAU * t / 8.0)
        q = qmul(quat((0, 0, 1), swing), quat((0, 1, 0), twist))
        pivot = np.array([0.0, 6.4, 0.0])
        return pivot + mat(quat((0, 0, 1), swing)) @ np.array([0, HANG - 6.4, 0]), q

    def heart_pose(self, t):
        """the whole heart: hanging, falling, or mended and rising"""
        if t < T_SNAP:
            return self.hang_pose(t)
        if t < T_HIT:
            p0, q0 = self.hang_pose(T_SNAP)
            k = (t - T_SNAP) / (T_HIT - T_SNAP)
            return p0 + (np.array([0, 0.62, 0]) - p0) * k * k, qmul(quat((1, 0, .4), 0.7 * k * k), q0)
        rise = sm(11.5, 13.2, t)
        p = np.array([0.0, LOW + (HANG - LOW) * rise, 0.0])
        q = quat((0, 1, 0), TAU * sm(11.3, 14.6, t))
        if t > 14.0:
            hp, hq = self.hang_pose(t)
            k = sm(14.0, 15.4, t)
            p, q = p + (hp - p) * k, slerp(q, hq, k)
        return p, q

    def shards(self, t):
        hp, hq = self.heart_pose(t)
        hit_p, hit_q = self.heart_pose(T_HIT - 1e-4)
        out = []
        for i in range(N):
            home_p = hp + mat(hq) @ self.cent[i] * S
            if t < T_HIT:
                out.append((home_p, hq, 0.0, 0.0))
                continue
            back = sm(self.reach[i], self.reach[i] + 0.85, t)
            # flight after impact: fast at first, then time seems to slow down
            k = 1 - (1 - min((t - T_HIT) / 2.4, 1.0)) ** 3
            start = hit_p + mat(hit_q) @ self.cent[i] * S
            p = start + (self.rest_p[i] - start) * k
            hop = (0.35 + 0.9 * self.burst[i][2]) * abs(math.sin(math.pi * min(k / 0.72, 1))) * (1 - 0.3 * k)
            p[1] = max(p[1] + hop * (1 - k ** 4), self.rest_p[i][1])
            q = slerp(hit_q, self.rest_q[i], k)
            axis, spin, _ = self.burst[i]
            q = qmul(quat(axis, spin * k * (1 - k)), q)
            if back > 0:
                p = p + (home_p - p) * back
                p[1] += 0.55 * math.sin(math.pi * back)
                q = slerp(q, hq, back)
            gold = sm(self.reach[i] + 0.5, self.reach[i] + 1.1, t) * (1 - sm(14.6, 15.8, t))
            flash = 0.5 * math.exp(-((t - self.reach[i] - 0.85) / 0.09) ** 2)
            out.append((p, q, gold, flash))
        return out

    def drawn(self, t):
        return float(np.interp(t, [T_GOLD] + self.reach, self.run)) if t > T_GOLD else 0.0

    def camera(self, t):
        keys = [(0.0, (0.0, 2.0, 6.6), (0, 2.45, 0)), (T_SNAP - 0.1, (0.7, 2.3, 5.0), (0, 2.35, 0)),
                (T_HIT + 0.1, (1.3, 1.5, 4.7), (0, 0.6, 0)), (5.0, (-2.3, 0.55, 2.7), (-0.2, 0.15, 0)),
                (6.8, (0.9, 0.75, 3.1), (0.2, 0.15, 0)), (8.6, (2.9, 2.9, 3.7), (0, 0.3, 0)),
                (10.8, (0.3, 1.9, 5.0), (0, 0.9, 0)), (12.6, (-3.3, 1.5, 3.4), (0, 1.9, 0)),
                (14.2, (-1.4, 2.6, 5.6), (0, 2.4, 0))]
        n = len(keys)
        i = max(k for k in range(n) if keys[k][0] <= t)
        def at(k):
            tt, e, g = keys[k % n]
            return tt + LOOP * (k // n), np.array(e + g, float)
        (t0, p0), (t1, p1), (t2, p2), (t3, p3) = at(i - 1), at(i), at(i + 1), at(i + 2)
        u, d = (t - t1) / (t2 - t1), t2 - t1
        m1, m2 = (p2 - p0) / (t2 - t0) * d, (p3 - p1) / (t3 - t1) * d
        v = ((2*u**3 - 3*u*u + 1) * p1 + (u**3 - 2*u*u + u) * m1 + (-2*u**3 + 3*u*u) * p2 + (u**3 - u*u) * m2)
        shake = 0.07 * math.exp(-(t - T_HIT) * 7) if t >= T_HIT else 0.0
        v[1] += shake * math.sin(t * 90)
        v[1] = max(v[1], 0.3)
        return v[:3], v[3:]

    def particles(self, t):
        """dust in the light, glass chips from the impact, sparks at the head of the gold"""
        d = self.dust
        u = (d[:, 1] - t / LOOP) % 1.0
        y = u * 5.0
        x = (d[:, 0] - 0.5) * 2.7 + 0.12 * np.sin(TAU * (t / 8 + d[:, 3]))
        z = (y - 4.3) * -0.66 * 1.5 - 4 + (d[:, 2] - 0.5) * 2.5 + 2.0
        a = (0.25 + 0.55 * np.abs(np.sin(TAU * (t / 4 + d[:, 3])))) * np.sin(math.pi * u)
        rows = [np.stack([x, y, z, np.full(420, .55), np.full(420, .7), np.ones(420), a, 0.006 + 0.008 * d[:, 2]], 1)]
        age = t - T_HIT
        if 0 < age < 2.5:
            v = self.chips * [1.3, 0.6, 1.3]
            v[:, 1] = np.abs(v[:, 1]) * 2.2
            tt = (1 - math.exp(-age * 2.2)) / 2.2
            p = np.array([0, 0.2, 0]) + v * tt
            p[:, 1] = np.maximum(p[:, 1] - 1.6 * tt * tt * 4, 0.01)
            fade = max(1 - age / 2.5, 0)
            rows.append(np.column_stack([p, np.tile([1.6, .7, .8, fade], (260, 1)), np.full(260, 0.012)]))
        if T_GOLD < t < self.reach[-1] + 1.0:
            length = self.drawn(t)
            tip = np.array([np.interp(length, self.run, self.path[:, k]) for k in (0, 1)])
            c = self.chips[:90]
            life = (t * 1.7 + np.arange(90) / 90) % 1.0
            p = np.column_stack([tip[0] + c[:, 0] * .12 * life, .03 + np.abs(c[:, 1]) * .35 * life, tip[1] + c[:, 2] * .12 * life])
            rows.append(np.column_stack([p, np.tile([2.2, 1.3, .3], (90, 1)), 1 - life, np.full(90, 0.010)]))
        return np.concatenate(rows).astype("f4")


# ------------------------------------------------------------------ rendering
class Renderer:
    def __init__(self, ctx, seed):
        self.ctx = ctx
        verts, normals, tris = heart_mesh()
        self.story = Story(seed, verts)
        self.room = ctx.program(vertex_shader=QUAD_VS, fragment_shader=ROOM_FS % (N + 1))
        self.shard = ctx.program(vertex_shader=SHARD_VS, fragment_shader=SHARD_FS % N)
        self.point = ctx.program(vertex_shader=POINT_VS, fragment_shader=POINT_FS)
        self.line = ctx.program(vertex_shader=LINE_VS, fragment_shader=LINE_FS)
        self.post = ctx.program(vertex_shader=QUAD_VS, fragment_shader=POST_FS)
        # each shard only needs the triangles near its own cell
        vbo = ctx.buffer(np.hstack([verts, normals]).astype("f4").tobytes())
        sites = self.story.sites
        dist = np.stack([np.linalg.norm(verts - s, axis=1) for s in sites])
        self.meshes = []
        for i in range(N):
            near = dist[i] - dist.min(0) < 0.09
            idx = ctx.buffer(tris[near[tris].any(1)].astype("i4").tobytes())
            self.meshes.append(ctx.vertex_array(self.shard, [(vbo, "3f 3f", "pos", "nor")], idx))
        self.pbuf = ctx.buffer(reserve=1200 * 32, dynamic=True)
        self.points = ctx.vertex_array(self.point, [(self.pbuf, "3f 4f 1f", "pos", "color", "radius")])
        self.lbuf = ctx.buffer(reserve=6 * 12, dynamic=True)
        self.lines = ctx.vertex_array(self.line, [(self.lbuf, "3f", "pos")])
        self.room_vao = ctx.vertex_array(self.room, [])
        self.post_vao = ctx.vertex_array(self.post, [])
        self.tex = ctx.texture((W, H), 4, dtype="f2")
        self.hdr = ctx.framebuffer([self.tex], ctx.depth_renderbuffer((W, H)))
        self.out = ctx.simple_framebuffer((W, H))
        self.shard["sites"].write(sites.astype("f4").tobytes())
        self.shard["size"].value = S
        self.room["path"].write(self.story.path.astype("f4").tobytes())

    def draw(self, t):
        """render time t; returns an (H, W, 3) array, top row first"""
        ctx, st = self.ctx, self.story
        t %= LOOP
        eye, target = st.camera(t)
        f = unit(target - eye)
        r = unit(np.cross(f, [0, 1, 0]))
        u = np.cross(r, f)
        tan_f, near, far = math.tan(math.radians(21)), 0.1, 60.0
        view = np.eye(4)
        view[:3, :3] = [r, u, -f]
        view[:3, 3] = -view[:3, :3] @ eye
        proj = np.array([[1 / (tan_f * W / H), 0, 0, 0], [0, 1 / tan_f, 0, 0],
                         [0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)], [0, 0, -1, 0]])
        vp = (proj @ view).T.astype("f4").tobytes()

        heart, hq = st.heart_pose(t)
        self.hdr.use()
        ctx.clear(0, 0, 0, 1, depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.room["cam"].write(np.array([r, u, f]).astype("f4").tobytes())
        for name, val in (("eye", tuple(eye)), ("heart", tuple(heart)), ("T", t), ("tanF", tan_f),
                          ("drawn", st.drawn(t)), ("cool", sm(12.5, 15.0, t)),
                          ("shine", sm(11.3, 12.4, t) * (1 - sm(14.4, 15.6, t)))):
            self.room[name].value = val
        self.room_vao.render(moderngl.TRIANGLES, vertices=3)

        poses = st.shards(t)
        ctx.enable(moderngl.DEPTH_TEST | moderngl.BLEND)
        ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        self.shard["vp"].write(vp)
        self.shard["eye"].value = tuple(eye)
        self.shard["T"].value = t
        self.shard["broken"].value = float(T_HIT <= t < st.reach[-1] + 0.9)
        for mirror in (1.0, 0.0):                  # reflection in the floor first
            self.shard["mirror"].value = mirror
            for i, (p, q, gold, flash) in enumerate(poses):
                self.shard["rot"].write(mat(q).T.astype("f4").tobytes())
                self.shard["shift"].value = tuple(p)
                self.shard["centre"].value = tuple(st.cent[i])
                self.shard["me"].value = i
                self.shard["gold"].value = gold
                self.shard["flash"].value = flash
                self.meshes[i].render(moderngl.TRIANGLES)

        # the red thread: holds the heart, hangs loose after the snap, comes back down to catch it
        top = np.array([0.0, 6.4, 0.0])
        if t < T_SNAP or t > 15.3:
            end = heart + mat(hq) @ np.array([0, 0.62, 0]) * S
        else:
            length = 2.3 - 1.0 * sm(T_SNAP, T_SNAP + 0.5, t)
            end = top + np.array([0.15 * math.sin(t * 2.5), -length, 0])
            if t > 13.6:
                hp, q2 = st.hang_pose(t)
                end = end + (hp + mat(q2) @ np.array([0, 0.62, 0]) * S - end) * sm(13.6, 15.3, t)
        seg = np.array([top + o for o in ((0, 0, 0), (0.008, 0, 0))] + [end, end + [0.008, 0, 0]])
        self.lbuf.write(seg[[0, 2, 1, 3]].astype("f4").tobytes())
        self.line["vp"].write(vp)
        self.lines.render(moderngl.LINES, vertices=4)

        data = st.particles(t)
        self.pbuf.write(data.tobytes())
        self.point["vp"].write(vp)
        ctx.enable(moderngl.PROGRAM_POINT_SIZE)
        self.points.render(moderngl.POINTS, vertices=len(data))

        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.tex.build_mipmaps()
        self.out.use()
        self.tex.use()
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
    total = int(LOOP * FPS)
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
    ap.add_argument("--seed", type=int, default=SEED, help="a different break")
    ap.add_argument("--video", metavar="FILE", help="export one loop as MP4")
    ap.add_argument("--size", type=float, default=HEART_SIZE, help="heart size, 0.4 to 0.8")
    ap.add_argument("--shards", type=int, default=SHARDS, help="number of pieces, 8 to 40")
    ap.add_argument("--snap", metavar="TIMES", help="save PNG stills, e.g. 1,5,9,13")
    ap.add_argument("--out", default="snaps")
    args = ap.parse_args()
    global N, S
    N, S = args.shards, args.size
    print(f"running {os.path.abspath(__file__)}")
    print(f"heart size {S}, shards {N} (shards show once the heart breaks, at {T_HIT:.1f} s)")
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
            path = os.path.join(args.out, f"kintsugi_{t:05.2f}.png")
            pygame.image.save(surface(upscale(renderer.draw(t), SCALE)), path)
            print("saved", path)
        return
    pygame.init()
    k = 2 if pygame.display.Info().current_h > H * 2 + 80 else 1
    screen = pygame.display.set_mode((W * k, H * k))
    pygame.display.set_caption("Kintsugi Heart")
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
