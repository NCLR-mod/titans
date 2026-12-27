#!/usr/bin/env python3
"""One-off converter: The Titans 1.21.4 NeoForge Java models/textures -> Horizon entity models/assets."""
import io, json, math, os, re, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CFR = Path('/tmp/titans_cfr/net/minecraft/thetitans/client/model/titan')
JAR = Path('/tmp/titans.jar')
TEXPREFIX = 'assets/thetitans/'

SPECS = {
    'zombie_titan':         ('ModelZombieTitan',         'textures/entity/titans/zombie_titan/zombie_titan.png', 16.0),
    'skeleton_titan':       ('ModelSkeletonTitan',       'textures/entity/titans/skeleton_titan/skeleton_titan.png', 16.0),
    'creeper_titan':        ('ModelCreeperTitan',        'textures/entity/titans/creeper_titan/creeper_titan.png', 16.0),
    'spider_titan':         ('ModelSpiderTitan',         'textures/entity/titans/spider_titan/spider_titan.png', 16.0),
    'iron_golem_titan':     ('ModelIronGolemTitan',      'textures/entity/titans/golem_titans/iron_golem_titan.png', 24.0),
    'blaze_titan':          ('ModelBlazeTitan',          'textures/entity/titans/blaze_titan/blaze_titan.png', 17.0),
    'ghast_titan':          ('ModelGhastTitan',          'textures/entity/titans/ghast_titan/ghast_titan.png', 100.0),
    'wither_skeleton_titan':('ModelWitherSkeletonTitan', 'textures/entity/titans/skeleton_titan/wither_skeleton_titan/wither_skeleton_titan.png', 28.0),
    'ender_colossus':       ('ModelEnderColossus',       'textures/entity/titans/ender_colossus/ender_colossus.png', 24.0),
    'witherzilla':          ('ModelWitherzilla',         'textures/entity/titans/god_titans/witherzilla.png', 512.0),
}

def nums(s):
    s = s.replace('(float)', '').replace('(double)', '')
    return [float(x) for x in re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', s)]

def new_part():
    return {'pose': [0.0,0.0,0.0,0.0,0.0,0.0,1.0,1.0,1.0], 'polygons': [], 'normals': [], 'children': {}}

def add_box(part, uv, dims, grow=0.0, mirror=False):
    if len(dims) >= 7:
        x, y, z, w, h, d, g = dims[:7]
    else:
        x, y, z, w, h, d = dims
        g = grow
    if w <= 0 or h <= 0 or d <= 0:
        return
    u, v = uv
    W, H, D = w + 2*g, h + 2*g, d + 2*g
    minx, maxx = x - g, x + w + g
    miny, maxy = y - g, y + h + g
    minz, maxz = z - g, z + d + g
    # UV regions in the model's texture-width/height space (64x64 etc.)
    a, b, c = u + D, u + D + W, u + D + W + D
    top_y, bot_y = v, v + D
    mid0, mid1 = v + D, v + D + H
    faces = [
        # polygon corners (same winding as legacy generator), uv corners (TL,TR,BR,BL selected individually)
        ([ (maxx,maxy,maxz),(maxx,maxy,minz),(maxx,miny,minz),(maxx,miny,maxz) ],
         [ (c,mid0),(c+D,mid0),(c+D,mid1),(c,mid1) ], [1,0,0]),                 # +X
        ([ (minx,maxy,minz),(minx,maxy,maxz),(minx,miny,maxz),(minx,miny,minz) ],
         [ (u,mid0),(u+D,mid0),(u+D,mid1),(u,mid1) ], [-1,0,0]),                # -X
        ([ (minx,maxy,maxz),(maxx,maxy,maxz),(maxx,maxy,minz),(minx,maxy,minz) ],
         [ (a,top_y),(b,top_y),(b,bot_y),(a,bot_y) ], [0,1,0]),                 # +Y
        ([ (minx,miny,minz),(maxx,miny,minz),(maxx,miny,maxz),(minx,miny,maxz) ],
         [ (b,top_y),(c,top_y),(c,bot_y),(b,bot_y) ], [0,-1,0]),                # -Y
        ([ (minx,maxy,maxz),(minx,miny,maxz),(maxx,miny,maxz),(maxx,maxy,maxz) ],
         [ (c,mid0),(c,mid1),(c+W,mid1),(c+W,mid0) ], [0,0,1]),                 # +Z (back)
        ([ (maxx,miny,minz),(minx,miny,minz),(minx,maxy,minz),(maxx,maxy,minz) ],
         [ (a,mid1),(b,mid1),(b,mid0),(a,mid0) ], [0,0,-1]),                    # -Z (front)
    ]
    return faces

def parse_model_java(src, special=None):
    if special == 'blaze':
        parts = {}
        def mk(x,y,z): return new_part()
        def setp(p, pose): p['pose'] = [pose[0],pose[1],pose[2],pose[3],pose[4],pose[5],1.0,1.0,1.0]
        root = {}
        body = new_part(); body['pose'] = [0,0,0,0,0,0,1,1,1]
        head = new_part()
        for f in add_box(head,(0,0),( -4,-4,-4,8,8,8,0)) or []:
            head['polygons'].append([[p[0],p[1],p[2],u[0],u[1]] for p,u in zip(f[0],f[1])]); head['normals'].append(f[2])
        mouth = new_part(); mouth['pose'] = [0,-1,-2,0,0,0,1,1,1]
        for f in add_box(mouth,(24,0),(-3,0,-4,6,2,1,0)) or []:
            mouth['polygons'].append([[p[0],p[1],p[2],u[0],u[1]] for p,u in zip(f[0],f[1])]); mouth['normals'].append(f[2])
        head['children']['Mouth'] = mouth; body['children']['head'] = head
        sticks = new_part(); sticks['pose'] = [0,0,0,0,0,0,1,1,1]
        for i in range(12):
            s = new_part(); ang = i*math.pi/6.0
            # vanilla blaze stick layout from ModelBlazeTitan.setupAnim
            s['pose'] = [math.cos(ang)*10.0, 4.0, math.sin(ang)*10.0, 0.0, math.sin(ang)*8.0, 0.0, 1,1,1]
            for f in add_box(s,(0,16),(-1,-4,-1,2,8,2,0)) or []:
                s['polygons'].append([[p[0],p[1],p[2],u[0],u[1]] for p,u in zip(f[0],f[1])]); s['normals'].append(f[2])
            sticks['children'][f'stick_{i}'] = s
        body['children']['blazeSticks'] = sticks
        root['Body'] = body
        return root
    if special == 'ghast':
        def box_part(texoff, dims, pose):
            p = new_part(); p['pose'] = [pose[0],pose[1],pose[2],pose[3],pose[4],pose[5],1,1,1]
            for f in add_box(p,texoff,(*dims,0)) or []:
                p['polygons'].append([[q[0],q[1],q[2],u[0],u[1]] for q,u in zip(f[0],f[1])]); p['normals'].append(f[2])
            return p
        body = box_part((0,0),( -8,-8,-8,16,16,16),(0,16,0,0,0,0))
        tx = [5.0,0.0,-5.0,5.0,0.0,-5.0,5.0,0.0,-5.0]
        tz = [-5.0,-5.0,-5.0,0.0,0.0,0.0,5.0,5.0,5.0]
        for i in range(9):
            t0 = box_part((0,0),(-1,0,-1,2,3,2),(tx[i],7.0,tz[i],0,0,0))
            t1 = box_part((0,3),(-1,0,-1,2,3,2),(0,3.0,0,0,0,0))
            t2 = box_part((0,6),(-1,0,-1,2,4,2),(0,3.0,0,0,0,0))
            t1['children'][f'tentacle{i+1}_2'] = t2
            if i % 3 == 0:
                t3 = box_part((0,10),(-1,0,-1,2,4,2),(0,4.0,0,0,0,0))
                t2['children'][f'tentacle{i+1}_3'] = t3
            t0['children'][f'tentacle{i+1}_1'] = t1
            body['children'][f'tentacle{i+1}'] = t0
        mouth = new_part(); mouth['pose'] = [0,4.5,-8,0,0,0,1,1,1]
        body['children']['Mouth'] = mouth
        return {'head_body': body}
    # generic line-based parser
    lines = src.splitlines()
    in_layer = False
    parent_var = None
    parts = {}
    root = {}
    root_children = {}
    def make_part(name, builder, pose_str):
        p = new_part()
        nn = nums(pose_str[pose_str.find('('):]) if '(' in pose_str else []
        if pose_str.strip() == 'PartPose.ZERO' or len(nn) < 3:
            rot = [0.0,0.0,0.0]; pos = [0.0,0.0,0.0]
        elif len(nn) >= 6:
            pos, rot = nn[:3], nn[3:6]
        else:
            pos, rot = nn[:3], [0.0,0.0,0.0]
        p['pose'] = pos + rot + [1.0,1.0,1.0]
        # boxes
        chunks = builder.split('.addBox(')
        for ch in chunks[1:]:
            # extract matched addBox args
            depth = 1; j = 0
            while j < len(ch) and depth:
                if ch[j] == '(': depth += 1
                elif ch[j] == ')': depth -= 1
                j += 1
            argstr = ch[:j-1]
            an = nums(argstr)
            if len(an) < 6: continue
            dims = an[:6]
            grow = an[6] if len(an) >= 7 else 0.0
            prefix = builder[:builder.find('.addBox(' + ch)]
            # better: find texOffs / mirror in the portion since previous addBox
            prev_end = 0
            idx = builder.find('.addBox(')
            cursor = 0
            # recompute per chunk using positions
        # simpler sequential scan respecting addBox chain
        cur_uv = None; cur_mirror = False
        i = 0
        token_re = re.compile(r'\.texOffs\(([^)]*)\)|\.mirror\(([^)]*)\)|\.addBox\(')
        while True:
            m = token_re.search(builder, i)
            if not m: break
            if m.group(0).startswith('.texOffs'):
                n = nums(m.group(1)); cur_uv = (n[0], n[1]); i = m.end()
            elif m.group(0).startswith('.mirror'):
                flag = m.group(2).strip()
                cur_mirror = (flag == '' or flag == 'true'); i = m.end()
            else:
                # parse balanced args
                start = m.end(); depth = 1; j = start
                while j < len(builder) and depth:
                    if builder[j] == '(': depth += 1
                    elif builder[j] == ')': depth -= 1
                    j += 1
                an = nums(builder[start:j-1])
                i = j
                if cur_uv is not None and len(an) >= 6:
                    grow = an[6] if len(an) >= 7 else 0.0
                    for face in add_box(p, cur_uv, an[:6], grow, cur_mirror) or []:
                        p['polygons'].append([[c[0],c[1],c[2],uv[0],uv[1]] for c,uv in zip(face[0],face[1])])
                        p['normals'].append(face[2])
        return p
    # ghast/blaze special already returned; other models: line parser, skip lines inside for/if loops
    var_to_part = {}
    for line in lines:
        if 'public static LayerDefinition createBodyLayer()' in line:
            in_layer = True; continue
        if in_layer and line.strip() == '}':
            # end of method (first top-level closing after start); heuristic: next line blank then }
            in_layer = False; continue
        if not in_layer: continue
        if 'for (' in line or 'if (' in line or 'float[] tentacle' in line:
            continue
        # may be multiple addOrReplaceChild calls on one line? usually one
        m = re.search(r'(?:PartDefinition\s+(\w+)\s*=\s*)?(\w+)\.addOrReplaceChild\("([^"]+)",\s*(.*?),\s*(PartPose\.(?:offsetAndRotation|offset|ZERO)\([^;]*?\)|PartPose\.ZERO)\);', line)
        if not m: continue
        var, parent, name, builder, pose = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        p = make_part(name, builder, pose)
        if parent == 'partdefinition':
            root_children[name] = p
        else:
            pp = var_to_part.get(parent)
            if pp is None:
                print('WARN unknown parent', parent, 'for', name)
            else:
                pp['children'][name] = p
        if var:
            var_to_part[var] = p
    return root_children

def mat_mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def tmat(x,y,z):
    return [[1,0,0,x],[0,1,0,y],[0,0,1,z],[0,0,0,1]]
def rmat(axis,ang):
    c,s=math.cos(ang),math.sin(ang)
    if axis==0: return [[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]]
    if axis==1: return [[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1]]
    return [[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]]
def apply(m,p):
    return [sum(m[i][k]*([p[0],p[1],p[2],1][k]) for k in range(4)) for i in range(3)]

def bbox(children, texW, texH, scale, base=None, out=None):
    if base is None: base=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
    if out is None: out=[1e9,-1e9,1e9,-1e9,1e9,-1e9]
    for name,p in children.items():
        px,py,pz,rx,ry,rz,sx,sy,sz=p['pose']
        local = tmat(px,py,pz)
        local = mat_mul(local, rmat(0,rx)); local = mat_mul(local, rmat(1,ry)); local = mat_mul(local, rmat(2,rz))
        m = mat_mul(base, local)
        for poly in p['polygons']:
            for v in poly:
                q=apply(m,v)
                out[0]=min(out[0],q[0]); out[1]=max(out[0] if False else out[1],q[0])
                out[2]=min(out[2],q[1]); out[3]=max(out[3],q[1])
                out[4]=min(out[4],q[2]); out[5]=max(out[5],q[2])
        bbox(p['children'],texW,texH,scale,m,out)
    return out

def main():
    z = zipfile.ZipFile(JAR)
    ent_dir = ROOT/'assets/titans/textures/entity'; ent_dir.mkdir(parents=True, exist_ok=True)
    model_dir = ROOT/'data/titans/horizon_entity_model'; model_dir.mkdir(parents=True, exist_ok=True)
    metrics = {}
    for name,(cls,texpath,scale) in SPECS.items():
        src = (CFR/f'{cls}.java').read_text()
        tw = th = None
        m = re.search(r'LayerDefinition\.create\([^,]+,\s*(?:\(int\))?\s*(\d+)\s*,\s*(?:\(int\))?\s*(\d+)\)', src)
        if m: tw, th = int(m.group(1)), int(m.group(2))
        special = 'blaze' if cls=='ModelBlazeTitan' else ('ghast' if cls=='ModelGhastTitan' else None)
        children = parse_model_java(src, special)
        # inject draw-texture UV dims into model function; store for uv normalization below
        # We normalize UVs now using layer texture size.
        def norm_uv(p):
            for poly in p['polygons']:
                for v in poly:
                    v[3] = v[3] / tw; v[4] = v[4] / th
            for ch in p['children'].values(): norm_uv(ch)
        for ch in children.values(): norm_uv(ch)
        root = new_part(); root['pose'] = [0.0,0.0,0.0,0.0,0.0,0.0,scale,scale,scale]; root['children'] = children
        doc = {f'titans:{name}#main': root}
        (model_dir/f'{name}.json').write_text(json.dumps(doc, ensure_ascii=False, separators=(',',':')))
        # texture
        raw = z.read(TEXPREFIX + texpath)
        im = Image.open(io.BytesIO(raw)); im.load()
        out_tex = ent_dir/f'{name}.png'; out_tex.write_bytes(raw)
        bb = bbox(children, tw, th, scale)
        # bounding box in blocks
        w = max(bb[1]-bb[0], bb[5]-bb[4])/16.0*scale
        h = (bb[3]-bb[2])/16.0*scale
        metrics[name] = {'tex': texpath, 'tex_size': im.size, 'layer_uv': [tw,th], 'scale': scale,
                         'parts': sum(1 for _ in []), 'boxes': len(root['children']), 'bbox_px': [round(v,2) for v in bb],
                         'visual_blocks_wh': [round(w,2), round(h,2)]}
        print(f'{name:22s} uv={tw}x{th} tex={im.size} scale={scale:g} boxes={sum(len(p["polygons"]) for ch in [root] for p in [])} bbox_px={[round(v,1) for v in bb]} blocks={w:.1f}x{h:.1f}')
    # --- bar textures (old default style) ---
    bars = {
        'zombie_titan': ('bossbars/zombie_titan/zombie_titan_bar.png', 'bossbars/zombie_titan/zombie_titan_bar_1.png'),
        'skeleton_titan': ('bossbars/skeleton_titan/skeleton_titan_bar.png', 'bossbars/skeleton_titan/skeleton_titan_bar_1.png'),
        'creeper_titan': ('bossbars/creeper_titan/creeper_titan_bar.png', 'bossbars/creeper_titan/creeper_titan_bar2.png'),
        'spider_titan': ('bossbars/spider_titan/spider_titan_bar.png', 'bossbars/spider_titan/spider_titan_bar_1.png'),
        'iron_golem_titan': ('bossbars/iron_golem_titan/ultima_iron_golem_titan_bar.png', 'bossbars/iron_golem_titan/ultima_iron_golem_titan_bar_1.png'),
        'blaze_titan': ('bossbars/blaze_titan/blaze_titan_bar.png', 'bossbars/blaze_titan/blaze_titan_bar_1.png'),
        'ghast_titan': ('bossbars/ghast_titan/ghast_titan_bar.png', 'bossbars/ghast_titan/ghast_titan_bar_1.png'),
        'wither_skeleton_titan': ('bossbars/skeleton_titan/wither_skeleton_titan/wither_skeleton_titan_bar.png', 'bossbars/skeleton_titan/wither_skeleton_titan/wither_skeleton_titan_bar_1.png'),
        'ender_colossus': ('bossbars/ender_colossus/ender_colossus_bar.png', 'bossbars/ender_colossus/ender_colossus_bar_1.png'),
        'witherzilla': ('bossbars/god/witherzilla_bar.png', 'bossbars/god/witherzilla_bar_1.png'),
    }
    for name,(f1,f2) in bars.items():
        for rel in (f1,f2):
            raw = z.read(TEXPREFIX+'textures/entity/'+rel)
            out = ent_dir/rel; out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(raw)
    (ROOT/'tools/model_metrics.json').write_text(json.dumps(metrics, indent=2))

if __name__ == '__main__':
    main()
