"""Articulate the shoulder girdle and keep the upper-arm bend plane anatomical."""
import bpy
import json
import math
import os
from mathutils import Matrix, Quaternion, Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'out', 'hospitaller-trial')
SOURCE = os.environ.get('SHOULDER_SOURCE', 'hospitaller-overhead-body-led-v12')
PREFIX = os.environ.get('SHOULDER_PREFIX', 'hospitaller-overhead-body-led-v18')
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, SOURCE + '.blend'))
rig, scene = bpy.data.objects['Templar'], bpy.context.scene
Y = Vector((0, 1, 0))


def ease(t):
    t = max(0, min(1, t))
    return t**3 * (10 - 15*t + 6*t*t)


def worldq(bone):
    return (rig.matrix_world @ bone.matrix).to_quaternion()


def rotate(bone, q):
    parent = worldq(bone.parent)
    rest = (bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode = 'QUATERNION'
    bone.rotation_quaternion = (parent @ rest).inverted() @ q
    bpy.context.view_layer.update()


def frame_basis(upper, lower):
    hinge = upper.cross(lower).normalized()
    return Matrix((hinge, upper, hinge.cross(upper))).transposed().to_quaternion()


poses, calibration = {}, {}
for tick in range(8, 1025):
    frame = tick / 8
    scene.frame_set(int(frame), subframe=frame % 1)
    poses[tick] = {}
    for side in ('Right', 'Left'):
        clavicle, arm, fore, hand = [rig.pose.bones['mixamorig:' + side + p] for p in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]
        points = [rig.matrix_world @ p for p in (clavicle.head, arm.head, fore.head, hand.head)]
        poses[tick][side] = dict(points=points, shoulder_q=worldq(clavicle), upper_q=worldq(arm), fore_q=worldq(fore), hand_q=worldq(hand))
        if frame == 12:
            upper, lower = [(b-a).normalized() for a,b in zip(points[1:3], points[2:4])]
            calibration[side] = dict(l1=(points[2]-points[1]).length, l2=(points[3]-points[2]).length,
                upper_frame=frame_basis(upper, lower).inverted() @ worldq(arm))
        upper, lower = [(b-a).normalized() for a,b in zip(points[1:3],points[2:4])]
        local_hinge = worldq(arm).inverted() @ upper.cross(lower).normalized()
        poses[tick][side]['hinge_angle'] = math.atan2(local_hinge.z,local_hinge.x)


def twist_correction(tick,side):
    return (poses[96][side]['hinge_angle']-poses[tick][side]['hinge_angle']+math.pi)%(2*math.pi)-math.pi


last = {}
stats = {'socket_error': 0, 'hand_position_error': 0, 'hinge_alignment_error': 0}
for tick in range(97, 720):
    frame = tick/8
    scene.frame_set(int(frame), subframe=frame % 1)
    rise, drive, recover = ease((frame-12)/28), ease((frame-40)/16), ease((frame-64)/26)
    lift = 15*rise*(1-drive)*(1-recover)+5*math.sin(math.pi*recover)
    for side in ('Right', 'Left'):
        source, ref = poses[tick][side], calibration[side]
        clavicle, arm, fore, hand = [rig.pose.bones['mixamorig:' + side + p] for p in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]
        original = source['points']
        outward = (original[1]-original[0]).normalized()
        wrist, hand_q = original[3], source['hand_q']
        # Axial clavicular rotation articulates the shoulder cap without moving
        # the socket into a different inverse-kinematics branch at full reach.
        sign = -1 if side == 'Right' else 1
        shoulder_q = Quaternion(outward, math.radians(sign*lift)) @ source['shoulder_q']
        rotate(clavicle, shoulder_q)
        shoulder = rig.matrix_world @ arm.head
        elbow = original[2]
        # Regularize axial humeral rotation, not the previously screened elbow
        # positions. Exact hinge matching can amplify pole noise into sleeve snaps.
        correction, total = 0, 0
        for offset in range(-18,19):
            weight = math.exp(-.5*(offset/6)**2)
            correction += twist_correction(max(8,min(1024,tick+offset)),side)*weight
            total += weight
        smooth_weight = ease((56-frame)/3) if frame < 56 else ease((frame-64)/3)
        correction = twist_correction(tick,side)*(1-smooth_weight)+correction/total*smooth_weight
        upper, lower = (elbow-shoulder).normalized(), (wrist-elbow).normalized()
        basis = frame_basis(upper,lower)
        # The elbow hinge turns with the humerus rather than twisting under a fixed sleeve.
        anatomical = basis @ ref['upper_frame']
        influence = rise*(1-ease((frame-80)/10))
        if side == 'Left':
            # This finish is already within four degrees of the calibrated plane.
            # Its weighted inner sleeve needs that small latitude to clear the chest.
            influence *= 1-.8*ease((frame-50)/6)*(1-ease((frame-64)/2))
        upper_q = Quaternion(upper,correction*influence) @ source['upper_q']
        fore_q = source['fore_q']
        for bone,q in ((clavicle,shoulder_q),(arm,upper_q),(fore,fore_q),(hand,hand_q)):
            rotate(bone,q)
            if bone.name in last and bone.rotation_quaternion.dot(last[bone.name]) < 0:
                bone.rotation_quaternion.negate()
            last[bone.name] = bone.rotation_quaternion.copy()
            bone.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        stats['socket_error'] = max(stats['socket_error'],(rig.matrix_world @ fore.head-rig.matrix_world @ arm.tail).length)
        stats['hand_position_error'] = max(stats['hand_position_error'],(rig.matrix_world @ hand.head-wrist).length)
        if 40 <= frame <= 80:
            difference = anatomical.rotation_difference(worldq(arm)).angle
            stats['hinge_alignment_error'] = max(stats['hinge_alignment_error'],math.degrees(min(difference,2*math.pi-difference)))
        if stats['hand_position_error'] > .0001:
            raise RuntimeError('Shoulder refit displaced the sword grasp')
for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                if any('"mixamorig:'+s+p+'"' in curve.data_path for s in ('Right','Left') for p in ('Shoulder','Arm','ForeArm','Hand')):
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
scene['overhead_shoulder_review_source'] = SOURCE
scene['overhead_shoulder_review'] = 'Axial clavicular articulation; regularized humerus bend-plane roll; source socket, elbow, sword and palm paths preserved'
scene.frame_set(128)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,PREFIX+'.blend'))
with open(os.path.join(OUT,PREFIX+'-shoulder-fit.json'),'w') as f:
    json.dump(stats,f,indent=2)
print('SHOULDER_FIT',stats,flush=True)
