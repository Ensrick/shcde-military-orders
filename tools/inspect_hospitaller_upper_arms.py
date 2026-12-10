"""Inspect evaluated upper-arm skin, articulation and continuity in a review scene."""
import bpy
import json
import math
import os
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'out', 'hospitaller-trial')
PREFIX = os.environ.get('UPPER_ARM_PREFIX', 'hospitaller-overhead-body-led-v12')
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, PREFIX + '.blend'))
rig, body = bpy.data.objects['Templar'], bpy.data.objects['Body']
groups = {g.index: g.name for g in body.vertex_groups}
selected = {}
result = {'bones': {}, 'weights': {}, 'frames': {}}
for side in ('Right', 'Left'):
    for part in ('Shoulder', 'Arm', 'ForeArm', 'Hand'):
        name = 'mixamorig:' + side + part
        bone = rig.pose.bones[name]
        result['bones'][name] = dict(parent=bone.parent.name, connected=bone.bone.use_connect,
            deform=bone.bone.use_deform, constraints=[(c.name, c.type, c.mute) for c in bone.constraints])
    index = body.vertex_groups['mixamorig:' + side + 'Arm'].index
    selected[side] = [v.index for v in body.data.vertices if any(g.group == index and g.weight > .65 for g in v.groups)]
    result['weights'][side] = {'count': len(selected[side]), 'dominant': {}}
    for i in selected[side]:
        for g in body.data.vertices[i].groups:
            name = groups[g.group]
            result['weights'][side]['dominant'][name] = result['weights'][side]['dominant'].get(name, 0) + g.weight
previous = {}
for frame in [12, 40, 44, 46, 48, 50, 52, 56, 64, 72, 78, 79.75, 79.875, 80, 80.125, 82, 86, 89.75, 89.875, 90, 90.125, 96]:
    bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    record = {}
    chest = (rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix).to_quaternion()
    for side in selected:
        arm, fore = [rig.pose.bones['mixamorig:' + side + part] for part in ('Arm', 'ForeArm')]
        shoulder, elbow, wrist = [rig.matrix_world @ v for v in (arm.head, arm.tail, fore.tail)]
        points = [evaluated.matrix_world @ mesh.vertices[i].co for i in selected[side]]
        center = sum(points, Vector()) / len(points)
        q = (rig.matrix_world @ arm.matrix).to_quaternion()
        hinge = (elbow-shoulder).cross(wrist-elbow).normalized()
        local_hinge = q.inverted() @ hinge
        record[side] = dict(shoulder=list(shoulder), elbow=list(elbow), wrist=list(wrist),
            upper_axis=list(chest.inverted() @ (elbow-shoulder).normalized()),
            skin_center=list(center), skin_center_bone_local=list(q.inverted() @ (center-shoulder)),
            hinge_roll=math.degrees(math.atan2(local_hinge.z, local_hinge.x)),
            shoulder_local_rotation=list(rig.pose.bones['mixamorig:' + side + 'Shoulder'].rotation_quaternion),
            upper_quaternion=list(q))
        if side in previous:
            pq, pts = previous[side]
            record[side]['bone_step_degrees'] = math.degrees(2*math.acos(min(1, abs(q.normalized().dot(pq.normalized())))))
            record[side]['skin_max_step'] = max((a-b).length for a,b in zip(points, pts))
        previous[side] = (q.copy(), points)
    result['frames'][str(frame)] = record
    evaluated.to_mesh_clear()
with open(os.path.join(OUT, PREFIX + '-upper-arm-inspection.json'), 'w') as f:
    json.dump(result, f, indent=2)
print('UPPER_ARM_WEIGHTS',json.dumps(result['weights']))
print('UPPER_ARM_INSPECTION_SAVED',PREFIX+'-upper-arm-inspection.json')
