# Retarget CMU motion capture (BVH) onto an MPFB "game_engine" rig and bake glTF-ready actions.
#
# Method (same idea as runtime retargeting in big open-world games): for every mapped bone we take the
# source bone's world-space rotation *relative to its rest pose* and apply it to the target bone's rest
# pose after first aligning the target's rest direction to the source's rest direction (T-pose vs A-pose).
# Root motion is scaled by leg length, drift is removed so clips play in place, and loops are cross-faded.
import bpy, math, os
from mathutils import Matrix, Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); MOCAP = os.path.join(HERE, "mocap")
CMU_SCALE = 0.056444
DEBUG = False
MAP = {"Hips": "pelvis", "LowerBack": "spine_01", "Spine": "spine_02", "Spine1": "spine_03", "Neck": "neck_01", "Neck1": "head",
       "LeftArm": "upperarm_l", "LeftForeArm": "lowerarm_l", "LeftHand": "hand_l",
       "RightArm": "upperarm_r", "RightForeArm": "lowerarm_r", "RightHand": "hand_r",
       "LeftUpLeg": "thigh_l", "LeftLeg": "calf_l", "LeftFoot": "foot_l", "LeftToeBase": "ball_l",
       "RightUpLeg": "thigh_r", "RightLeg": "calf_r", "RightFoot": "foot_r", "RightToeBase": "ball_r"}
INV = {v: k for k, v in MAP.items()}
# how strongly each bone is pulled upright by the posture option (1 = fully)
POSTURE = {"spine_01": 0.5, "spine_02": 0.8, "spine_03": 1.0, "neck_01": 0.9, "head": 0.6}
# how much of each bone's motion survives the calm option (0..1 of `calm` strength): limbs keep more, head / torso less
CALM_W = {"head": 1.0, "neck_01": 1.0, "spine_02": 0.8, "spine_03": 0.9, "upperarm_l": 0.7, "upperarm_r": 0.7, "lowerarm_l": 0.6, "lowerarm_r": 0.6, "hand_l": 0.9, "hand_r": 0.9}

def import_bvh(clip):
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=os.path.join(MOCAP, clip + ".bvh"), global_scale=CMU_SCALE, frame_start=0, use_fps_scale=False, update_scene_fps=False,
                            update_scene_duration=False, rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y')
    src = [o for o in bpy.data.objects if o not in before][0]
    return src

def yaw_of(m):
    f = m.to_3x3() @ Vector((0, 0, 1))   # CMU hips local +Z ~ character forward after import? measured below
    return math.atan2(f.x, -f.y)

def retarget(tgt, clip, t0, t1, name, fps=30, loop=True, inplace="drift", fade=0.45, face_yaw=None, posture=0.0, calm=1.0, smooth=0):
    """bake clip[t0:t1] (seconds) onto armature tgt as action `name`."""
    sc = bpy.context.scene
    src = import_bvh(clip); sa = src.animation_data.action
    n0, n1 = int(t0 * 120), int(t1 * 120)
    frames = list(range(n0, n1, int(120 / fps)))
    sp = src.pose.bones; tp = tgt.pose.bones
    # rest data
    def rest_world(ob, b): return ob.matrix_world @ b.bone.matrix_local
    # direction alignment target-rest -> source-rest
    align = {}
    for tb in tp:
        sn = INV.get(tb.name)
        if not sn: continue
        sb = sp[sn]
        ds = (rest_world(src, sb).to_3x3() @ Vector((0, 1, 0))).normalized()
        dt = (rest_world(tgt, tb).to_3x3() @ Vector((0, 1, 0))).normalized()
        # CMU hip/shoulder "joint" bones are tiny or oddly oriented; trust the target's own rest for those
        align[tb.name] = dt.rotation_difference(ds) if sn not in ("Hips", "LowerBack") else Quaternion()
    # character scale from leg length
    def leg(ob, a, b): return (rest_world(ob, ob.pose.bones[a]).translation - rest_world(ob, ob.pose.bones[b]).translation).length
    k = (leg(tgt, "thigh_l", "foot_l")) / max(1e-4, leg(src, "LeftUpLeg", "LeftFoot"))
    hips_rest_t = rest_world(tgt, tp["pelvis"]).translation
    # sample source
    samples = []
    for f in frames:
        sc.frame_set(f)
        samples.append({b.name: (src.matrix_world @ b.matrix) for b in sp})
    # facing: average hips forward over the clip -> rotate everything so the character faces -Y (MPFB forward)
    if face_yaw is None:
        fx = fy = 0
        for s in samples:
            m = s["Hips"].to_3x3(); rest = rest_world(src, sp["Hips"]).to_3x3(); d = m @ rest.inverted() @ Vector((0, -1, 0)); fx += d.x; fy += d.y
        yaw = math.atan2(fx, -fy)
    else: yaw = face_yaw
    Ryaw = Matrix.Rotation(-yaw, 4, 'Z')
    # root path: remove drift (low-pass) or straight-line progress (walk)
    P = [Ryaw @ s["Hips"].translation for s in samples]
    n = len(P)
    if inplace == "walk":
        a, b = P[0], P[-1]; trend = [a.lerp(b, i / max(1, n - 1)) for i in range(n)]
        speed = ((b - a).xy.length / ((n - 1) / fps)) * k
    else:
        W = int(fps * 1.5); trend = []
        for i in range(n):
            lo, hi = max(0, i - W), min(n, i + W + 1); c = sum((P[j] for j in range(lo, hi)), Vector()) / (hi - lo); trend.append(c)
        speed = 0
    roots = []
    for i in range(n):
        d = P[i] - trend[i]; d.z = P[i].z
        roots.append(Vector((d.x * k, d.y * k, d.z * k)))
    # bake
    act = bpy.data.actions.new(name); tgt.animation_data_create(); tgt.animation_data.action = act
    order = [b for b in tp]  # bones are stored parent-first
    curves = {}
    def fc(path, idx, grp):
        key = (path, idx)
        if key not in curves: curves[key] = act.fcurves.new(path, index=idx, action_group=grp)
        return curves[key]
    TI = tgt.matrix_world.inverted(); TQ = tgt.matrix_world.to_quaternion().inverted()
    data = {b.name: [] for b in order}; rootloc = []
    for i, s in enumerate(samples):
        des = {}
        for tb in order:
            lb = tb.bone.matrix_local
            par = tb.parent
            if par is None: base = Matrix()
            else: base = des[par.name] @ (par.bone.matrix_local.inverted() @ lb)
            sn = INV.get(tb.name)
            if sn:
                Ws0 = rest_world(src, sp[sn]).to_quaternion(); Ws = (Ryaw @ s[sn]).to_quaternion()
                Wt0 = (tgt.matrix_world @ lb).to_quaternion()
                D = Ws @ Ws0.inverted()
                Wq = TQ @ (D @ align[tb.name] @ Wt0)          # back into the target's armature space
                if posture and tb.name in POSTURE:
                    d0 = Wq @ Vector((0, 1, 0)); up = Vector((0, 0, 1)); d1 = d0.lerp(up, posture * POSTURE[tb.name]).normalized()
                    Wq = d0.rotation_difference(d1) @ Wq
                M = Wq.to_matrix().to_4x4(); M.translation = base.translation
                if tb.name == "pelvis":
                    M.translation = TI @ Vector((roots[i].x, roots[i].y, roots[i].z))
                des[tb.name] = M
            else:
                des[tb.name] = base
            par_m = (des[par.name] @ (par.bone.matrix_local.inverted() @ lb)) if par else lb
            basis = par_m.inverted() @ des[tb.name]
            data[tb.name].append(basis)
            if DEBUG and i == 0 and tb.name in ('upperarm_l', 'thigh_l', 'lowerarm_l'):
                sn2 = INV[tb.name]; print('DBG', tb.name, 'des', tuple(round(x, 2) for x in (des[tb.name].to_3x3() @ Vector((0, 1, 0))).normalized()), 'src', tuple(round(x, 2) for x in ((Ryaw @ s[sn2]).to_3x3() @ Vector((0, 1, 0))).normalized()), 'yaw', round(yaw, 2))
    # poise: pull fidgety motion toward the clip's average pose, then low-pass to remove capture jitter
    if calm < 1.0 or smooth:
        for name_, arr in data.items():
            qs = [M.to_quaternion() for M in arr]
            for j in range(1, len(qs)):
                if qs[j].dot(qs[0]) < 0: qs[j].negate()
            if calm < 1.0 and name_ in CALM_W:
                mq = Quaternion((sum(q.w for q in qs), sum(q.x for q in qs), sum(q.y for q in qs), sum(q.z for q in qs))).normalized()
                kk = 1.0 - (1.0 - calm) * CALM_W[name_]
                qs = [mq.slerp(q, kk) for q in qs]
            if smooth:
                r = smooth; w = [math.exp(-(i * i) / (2 * (r * 0.6) ** 2)) for i in range(-r, r + 1)]
                sq = []
                for j in range(len(qs)):
                    acc = Quaternion((0, 0, 0, 0)); tw = 0
                    for o, ww in zip(range(-r, r + 1), w):
                        q = qs[min(len(qs) - 1, max(0, j + o))]; acc = Quaternion((acc.w + q.w * ww, acc.x + q.x * ww, acc.y + q.y * ww, acc.z + q.z * ww)); tw += ww
                    sq.append(acc.normalized())
                qs = sq
                if name_ == "pelvis":
                    ts = [M.translation.copy() for M in arr]
                    ts = [sum((ts[min(len(ts) - 1, max(0, j + o))] * ww for o, ww in zip(range(-r, r + 1), w)), Vector()) / sum(w) for j in range(len(ts))]
                    for j in range(len(arr)): arr[j].translation = ts[j]
            for j in range(len(arr)):
                M = qs[j].to_matrix().to_4x4(); M.translation = arr[j].translation; arr[j] = M
    # which hand comes up to the face (cup hand) -- reported for the runtime props
    try:
        dl = min((s_["LeftHand"].translation - s_["Head"].translation).length for s_ in samples)
        dr = min((s_["RightHand"].translation - s_["Head"].translation).length for s_ in samples)
        act_hand = "l" if dl < dr else "r"
    except Exception: act_hand = "r"
    # loop cross-fade: blend the last `fade` seconds toward the first frames
    if loop:
        m = min(int(fade * fps), n // 3)
        for name_, arr in data.items():
            for j in range(m):
                w = (j + 1) / (m + 1); w = w * w * (3 - 2 * w)
                i = n - m + j; q = arr[i].to_quaternion().slerp(arr[0].to_quaternion(), w); t = arr[i].translation.lerp(arr[0].translation, w)
                M = q.to_matrix().to_4x4(); M.translation = t; arr[i] = M
    for tb in order:
        grp = tb.name; arr = data[tb.name]
        qs = [M.to_quaternion() for M in arr]
        for j in range(1, len(qs)):           # keep quaternions on one hemisphere
            if qs[j].dot(qs[j - 1]) < 0: qs[j].negate()
        for c in range(4):
            f = fc(f'pose.bones["{tb.name}"].rotation_quaternion', c, grp); f.keyframe_points.add(len(qs))
            f.keyframe_points.foreach_set("co", [v for j, q in enumerate(qs) for v in (j, q[c])])
        if tb.name == "pelvis":
            for c in range(3):
                f = fc(f'pose.bones["{tb.name}"].location', c, grp); f.keyframe_points.add(len(arr))
                f.keyframe_points.foreach_set("co", [v for j, M in enumerate(arr) for v in (j, M.translation[c])])
    for f in act.fcurves:
        for kp in f.keyframe_points: kp.interpolation = 'LINEAR'
        f.update()
    for tb in tp: tb.rotation_mode = 'QUATERNION'
    act["speed"] = speed; act["hand"] = act_hand; act.use_fake_user = True
    # clean up the source
    bpy.data.objects.remove(src); bpy.data.actions.remove(sa)
    tgt.animation_data.action = None
    return act, speed

def push_nla(tgt, acts):
    """glTF 'ACTIONS' export picks up every action assigned to the armature's NLA"""
    tgt.animation_data_create()
    for a in acts:
        tr = tgt.animation_data.nla_tracks.new(); tr.name = a.name; st = tr.strips.new(a.name, 0, a); st.name = a.name
