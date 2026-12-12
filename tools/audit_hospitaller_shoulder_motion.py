"""Audit articulated shoulders using evaluated skin as well as bone transforms."""
import bpy
import json
import math
import os
import numpy as np
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'out', 'hospitaller-trial')
SOURCE = os.environ.get('SHOULDER_SOURCE', 'hospitaller-overhead-body-led-v12')
PREFIX = os.environ.get('SHOULDER_PREFIX', 'hospitaller-overhead-body-led-v18')


def angle(a,b):
    qa,qb = [np.array(tuple(m.to_quaternion()),dtype=np.float64) for m in (a,b)]
    return math.degrees(2*math.acos(min(1,abs(float(qa@qb/(np.linalg.norm(qa)*np.linalg.norm(qb)))))))


def capture(prefix):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,prefix+'.blend'))
    scene, rig, body = bpy.context.scene,bpy.data.objects['Templar'],bpy.data.objects['Body']
    indices = {}
    for side in ('Right','Left'):
        index = body.vertex_groups['mixamorig:'+side+'Arm'].index
        indices[side] = [v.index for v in body.data.vertices if any(g.group==index and g.weight>.65 for g in v.groups)]
    grip, blade = bpy.data.objects['SwordGrip_low'],bpy.data.objects['SwordBlade_low']
    result = {}
    for tick in range(8,1025):
        frame = tick/8
        scene.frame_set(int(frame),subframe=frame%1)
        evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        pose = dict(bones={b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones},
            weapon=[grip.matrix_world.copy(),blade.matrix_world.copy()], skin={}, hinge={}, lengths=[], wrist={}, socket=0)
        for side in ('Right','Left'):
            arm,fore,hand = [rig.pose.bones['mixamorig:'+side+p] for p in ('Arm','ForeArm','Hand')]
            upper,lower = [rig.matrix_world.to_3x3()@(b.tail-b.head) for b in (arm,fore)]
            pose['lengths'].extend((upper.length,lower.length))
            q = pose['bones']['mixamorig:'+side+'Arm'].to_quaternion()
            hinge = q.inverted()@upper.cross(lower).normalized()
            pose['hinge'][side] = math.degrees(math.atan2(hinge.z,hinge.x))
            pose['wrist'][side] = math.degrees((fore.tail-fore.head).angle(hand.tail-hand.head))
            pose['socket'] = max(pose['socket'],(arm.tail-fore.head).length,(fore.tail-hand.head).length)
            pose['skin'][side] = [evaluated.matrix_world@mesh.vertices[i].co for i in indices[side]]
        result[tick] = pose
        evaluated.to_mesh_clear()
    return result


old,new = capture(SOURCE),capture(PREFIX)
stats = dict(body_position=0,body_rotation=0,weapon_position=0,weapon_rotation=0,hand_position=0,hand_rotation=0,
    socket=0,length_error=0,ready_position=0,ready_rotation=0,hold_position=0,hold_rotation=0,upper_arms={})
for tick,pose in new.items():
    reference = old[tick]
    stats['socket'] = max(stats['socket'],pose['socket'])
    stats['length_error'] = max(stats['length_error'],max(abs(a-b) for a,b in zip(pose['lengths'],reference['lengths'])))
    for name,matrix in pose['bones'].items():
        if not any('mixamorig:'+side+part==name for side in ('Right','Left') for part in ('Shoulder','Arm','ForeArm')):
            stats['body_position'] = max(stats['body_position'],(matrix.translation-reference['bones'][name].translation).length)
            stats['body_rotation'] = max(stats['body_rotation'],angle(matrix,reference['bones'][name]))
        if tick <= 96 or tick >= 720:
            stats['ready_position'] = max(stats['ready_position'],(matrix.translation-reference['bones'][name].translation).length)
            stats['ready_rotation'] = max(stats['ready_rotation'],angle(matrix,reference['bones'][name]))
        if 448 <= tick <= 512:
            stats['hold_position'] = max(stats['hold_position'],(matrix.translation-new[448]['bones'][name].translation).length)
            stats['hold_rotation'] = max(stats['hold_rotation'],angle(matrix,new[448]['bones'][name]))
    for side in ('Right','Left'):
        name = 'mixamorig:'+side+'Hand'
        stats['hand_position'] = max(stats['hand_position'],(pose['bones'][name].translation-reference['bones'][name].translation).length)
        stats['hand_rotation'] = max(stats['hand_rotation'],angle(pose['bones'][name],reference['bones'][name]))
    for a,b in zip(pose['weapon'],reference['weapon']):
        stats['weapon_position'] = max(stats['weapon_position'],(a.translation-b.translation).length)
        stats['weapon_rotation'] = max(stats['weapon_rotation'],angle(a,b))
for side in ('Right','Left'):
    bones = ['mixamorig:'+side+p for p in ('Shoulder','Arm','ForeArm','Hand')]
    steps = [(angle(new[t]['bones'][b],new[t-1]['bones'][b]),t/8,b) for t in range(97,721) for b in bones]
    skin_steps = [(max((a-b).length for a,b in zip(new[t]['skin'][side],new[t-1]['skin'][side])),t/8) for t in range(97,721)]
    skin_acc = [(max((a-2*b+c).length for a,b,c in zip(new[t+1]['skin'][side],new[t]['skin'][side],new[t-1]['skin'][side])),t/8) for t in range(97,720)]
    hinge_errors = [(abs((new[t]['hinge'][side]-new[96]['hinge'][side]+180)%360-180),t/8) for t in range(320,641)]
    previous_hinge = [(abs((old[t]['hinge'][side]-old[96]['hinge'][side]+180)%360-180),t/8) for t in range(320,641)]
    shoulder_name = 'mixamorig:'+side+'Shoulder'
    excursion = max(angle(new[t]['bones'][shoulder_name],old[t]['bones'][shoulder_name]) for t in range(96,721))
    final_steps = [s for s in skin_steps if s[1]>=89.5]
    stats['upper_arms'][side] = dict(max_bone_step=max(steps),max_skin_step=max(skin_steps),max_skin_acceleration=max(skin_acc),
        hinge_error=max(hinge_errors),previous_hinge_error=max(previous_hinge),shoulder_excursion=excursion,final_skin_step=max(final_steps),
        skin_vertices=len(new[96]['skin'][side]),wrist_max=max(new[t]['wrist'][side] for t in range(320,721)))
with open(os.path.join(OUT,PREFIX+'-shoulder-audit.json'),'w') as f:
    json.dump(stats,f,indent=2)
print('SHOULDER_MOTION_AUDIT',json.dumps(stats,indent=2),flush=True)
positions = ('body_position','weapon_position','hand_position','socket','length_error','ready_position','hold_position')
rotations = ('body_rotation','weapon_rotation','hand_rotation','ready_rotation','hold_rotation')
if any(stats[k]>.001 for k in positions) or any(stats[k]>.1 for k in rotations):
    raise RuntimeError('Shoulder review changed a preserved grip, body, weapon, hold or ready pose')
if any(v['max_bone_step'][0]>6 or v['max_skin_acceleration'][0]>.025 or v['final_skin_step'][0]>.001 or v['hinge_error'][0]>8
       or v['shoulder_excursion']<5 or v['wrist_max']>35.1 for v in stats['upper_arms'].values()):
    raise RuntimeError('Shoulder/upper-arm articulation or evaluated-skin continuity screen failed')
print('SHOULDER_MOTION PASS: evaluated skin and connected limbs; not full collision certification',flush=True)
