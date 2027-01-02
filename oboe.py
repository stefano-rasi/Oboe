import math

from enum import Enum, auto
from functools import cached_property

import cadquery as cq

class Tenon(Enum):
    FLAT = auto()
    TAPERED = auto()
    RECESSED = auto()

class Oboe:
    BULB_LIP = 1
    BULB_RISES = (11, 8)
    BULB_POWER = 1.4
    BULB_SWELL = 4.5

    BODY_LENGTH = 561.6

    PROFILE_STEP = 1

    SOCKET_TAPER = 0.15

    BELL_WALL = 3
    BELL_POWER = 2.5
    BELL_SWELL = 14.8
    BELL_LENGTH = 127
    BELL_LIP_DEPTH = 3.4
    BELL_STEEPNESS = 0.9
    BELL_LIP_POWER = 3
    BELL_LIP_LENGTH = 18

    JOINT_DEPTH = 12
    JOINT_CLEARANCE = 0.05

    FINIAL_CAP_POWER = 2
    FINIAL_CAP_SWELL = 6.6
    FINIAL_CAP_LENGTH = 18

    SWALLOWTAIL_SPAN = 6
    SWALLOWTAIL_LOBE = 3.6
    SWALLOWTAIL_ROOT = 2.2
    SWALLOWTAIL_JOIN = 4
    SWALLOWTAIL_NOTCH = 2
    SWALLOWTAIL_CROTCH = 8
    SWALLOWTAIL_LENGTH = 6
    SWALLOWTAIL_ROOT_SPAN = 1.5
    SWALLOWTAIL_INNER_ROUND = 2.5
    SWALLOWTAIL_OUTER_ROUND = 1.2
    SWALLOWTAIL_NOTCH_OFFSET = 2

    PAD_MARGIN = 1
    PAD_END_WALL = 1.5
    PAD_SEAT_WALL = 1.5
    PAD_SEAT_DEPTH = 2
    PAD_PLUG_TAPER = 0.6
    PAD_STEM_REACH = 1
    PAD_SEAT_HEIGHT = 1
    PAD_PLUG_LENGTH = 1.2
    PAD_SLOT_CLEARANCE = 0.4
    PAD_PLUG_CLEARANCE = 0.4

    VENT_HOLE_DIAMETER = 7
    VENT_HOLE_POSITION = 456

    SPLIT_HOLES = (3, 5)
    SPLIT_BRIDGE_WIDTH = 1.2
    SPLIT_BRIDGE_DEPTH = 1.8

    KEY_WIDTH = 5
    KEY_RINGS = (0, 1)
    KEY_PAD_LIFTS = (3.5, 3.5)
    KEY_THICKNESS = 4
    KEY_RECESS_DEPTH = 2
    KEY_TOUCH_RADIUS = 4.5
    KEY_TOUCH_LENGTH = 7
    KEY_PIVOT_OFFSETS = (1.2, 0)
    KEY_TILTS_DEGREES = (4.5, 6.5)
    KEY_OPEN_STANDING = (False, True)
    KEY_HOLE_POSITIONS = (358.9, 385.4)
    KEY_HOLE_DIAMETERS = (9.5, 9.5)
    KEY_ANGLES_DEGREES = (-60, 0)
    KEY_TOUCH_POSITIONS = (326.4, 355.9)
    KEY_MAGNET_POSITIONS = (348, 363.4)

    LEVER_RING = 0
    LEVER_NUB_RADIUS = 1
    LEVER_TILT_DEGREES = 5.5
    LEVER_PIVOT_OFFSET = -1.2
    LEVER_LAP_CLEARANCE = 1
    LEVER_TAIL_THICKNESS = 2
    LEVER_TOUCH_POSITION = 325
    LEVER_CONTACT_POSITION = 357.9

    RING_SINK = 0.1
    RING_POWER = 0.3
    RING_LENGTH = 8
    RING_POSITIONS = (340.2, 371.4)
    RING_PIN_MARGIN = 3
    RING_SLOT_CLEARANCE = 0.4

    NECK_TAPER = 0.15
    NECK_LENGTH = 18
    NECK_CHAMFER = 0.5
    NECK_DIAMETER = 15.5

    CONE_TOP_DIAMETER = 7.2

    UPPER_BORE_LENGTH = 80
    UPPER_BORE_DIAMETERS = (4.8, 6.4)
    UPPER_BORE_POSITIONS = (0, 40)

    MOUTHPIECE_VOLUME = 2250
    MOUTHPIECE_CHAMBER_LENGTH = 40

    BODY_SPLIT_AFTER_HOLE = 3

    OUTER_TOP_DIAMETER = 13.2
    OUTER_BOTTOM_DIAMETER = 29.9

    BRASS_DIAMETER = 1
    BRASS_KEY_CLEARANCE = 0.3
    BRASS_RING_CLEARANCE = 0.4

    BORE_HALF_ANGLE_DEGREES = 0.85

    TONE_HOLE_MARGIN = 5
    TONE_HOLE_POSITIONS = (120.4, 158.4, 196.4, 249, 275.1, 310.9)
    TONE_HOLE_MIN_COLLAR = 0.8
    TONE_HOLE_OUTER_RATIO = 0.5
    TONE_HOLE_INNER_DIAMETERS = (5.4, 4.1, 4.8, 6.3, 6.7, 4.2)

    MAGNET_GAP = 0.5
    MAGNET_DIAMETER = 4
    MAGNET_BOSS_WALL = 1
    MAGNET_THICKNESS = 2
    MAGNET_POCKET_CLEARANCE = 0.1

    TENON_TAPER = 0.2
    TENON_CHAMFER = 0.5
    TENON_THICKNESS = 1.6
    TENON_RECESS_DEPTH = 0.3
    TENON_RECESS_TIP_MARGIN = 1.5
    TENON_RECESS_SHOULDER_MARGIN = 1.5

    def __init__(self, tenon=Tenon.FLAT):
        self.tenon = tenon

        self.length = self.BODY_LENGTH - self.NECK_LENGTH

        self.bore_taper = 2 * math.tan(math.radians(self.BORE_HALF_ANGLE_DEGREES))

        self.bulb_lengths = [self.JOINT_DEPTH + self.BULB_LIP + rise for rise in self.BULB_RISES]

        bell_bulb, self.bulb_length = self.bulb_lengths

        split = self.BODY_SPLIT_AFTER_HOLE

        above = self.z(self.TONE_HOLE_POSITIONS[split - 1]) - self.hole_outer_diameter(split - 1)/2
        below = self.z(self.TONE_HOLE_POSITIONS[split]) + self.hole_outer_diameter(split)/2

        self.body_joint_z = (above + below)/2 + self.bulb_length/2

        vent = self.z(self.VENT_HOLE_POSITION) + self.VENT_HOLE_DIAMETER/2

        bottom = self.z(self.KEY_HOLE_POSITIONS[-1]) - self.pad_radius(self.KEY_HOLE_DIAMETERS[-1])

        self.bell_joint_z = (bottom + vent)/2 + bell_bulb/2

        self.joints = (self.bell_joint_z, self.body_joint_z)

    def z(self, position_from_neck):
        return self.BODY_LENGTH - position_from_neck

    def cone_radius(self, z):
        return (self.CONE_TOP_DIAMETER + (self.BODY_LENGTH - z) * self.bore_taper) / 2

    @cached_property
    def upper_bore(self):
        nodes = [(diameter/2, self.z(position)) for diameter, position in zip(self.UPPER_BORE_DIAMETERS, self.UPPER_BORE_POSITIONS)]

        bottom = self.z(self.UPPER_BORE_LENGTH)

        return [(self.cone_radius(bottom), bottom), *reversed(nodes)]

    def bore_radius(self, z):
        for (below, bottom), (above, top) in zip(self.upper_bore, self.upper_bore[1:]):
            if bottom < z <= top:
                return below + (above - below) * (z - bottom) / (top - bottom)

        flare = self.tube_radius(0) + self.BELL_SWELL - self.BELL_WALL - self.cone_radius(0)

        return self.cone_radius(z) + flare * self.bell_swell(z) / self.BELL_SWELL

    def tube_radius(self, z):
        top = self.OUTER_TOP_DIAMETER/2
        bottom = self.OUTER_BOTTOM_DIAMETER/2

        return top + (bottom - top) * (self.BODY_LENGTH - min(z, self.BODY_LENGTH)) / self.BODY_LENGTH

    def tenon_radius(self, joint):
        return self.cone_radius(joint) + self.TENON_THICKNESS

    def hole_outer_diameter(self, index):
        return self.TONE_HOLE_OUTER_RATIO * 2 * self.cone_radius(self.z(self.TONE_HOLE_POSITIONS[index]))

    def hole_collar(self, z, outer_diameter):
        radius = self.outer_radius(z)

        return radius - math.sqrt(radius**2 - (outer_diameter/2)**2) + self.TONE_HOLE_MIN_COLLAR

    def ease(self, t):
        t = min(max(t, 0), 1)

        return (1 - math.cos(math.pi * t)) / 2

    def onion(self, z, bottom, top, height, sweep, power):
        if not bottom < z <= top:
            return 0

        return height * math.sin(math.pi * sweep * (z - bottom) / (top - bottom)) ** power

    def bulb(self, z, joint, length):
        return self.onion(z, joint - length, joint, self.BULB_SWELL, 1, self.BULB_POWER)

    def bell_swell(self, z):
        if z >= self.BELL_LENGTH:
            return 0

        lip = self.BELL_LIP_DEPTH * max(1 - z / self.BELL_LIP_LENGTH, 0) ** self.BELL_LIP_POWER

        rise = self.ease(self.BELL_STEEPNESS * (1 - max(z, 0) / self.BELL_LENGTH)) / self.ease(self.BELL_STEEPNESS)

        return self.BELL_SWELL * rise ** self.BELL_POWER - lip

    def outer_radius(self, z):
        radius = self.tube_radius(z)

        for joint, length in zip(self.joints, self.bulb_lengths):
            radius += self.bulb(z, joint, length)

        cap = self.length - self.FINIAL_CAP_LENGTH

        radius += self.FINIAL_CAP_SWELL * min(max((z - cap) / self.FINIAL_CAP_LENGTH, 0), 1) ** self.FINIAL_CAP_POWER

        return radius + self.bell_swell(z)

    def revolve(self, points):
        return cq.Workplane('XZ').polyline(points).close().revolve(360, (0, 0, 0), (0, 1, 0))

    def ring(self, inner_radius, outer_radius, z_from, z_to):
        return self.revolve([
            (inner_radius(z_from), z_from),
            (outer_radius(z_from), z_from),
            (outer_radius(z_to), z_to),
            (inner_radius(z_to), z_to)
        ])

    def slab(self, z_from, z_to):
        radius = self.tube_radius(0) + self.BELL_SWELL + 10

        return cq.Workplane('XY').circle(radius).extrude(z_to - z_from).translate((0, 0, z_from))

    def hole(self, diameter, z):
        return cq.Workplane('YZ').circle(diameter/2).extrude(self.outer_radius(z) + 1).translate((0, 0, z))

    def hole_section(self, diameter, x, z):
        return cq.Wire.makeCircle(diameter/2, cq.Vector(x, 0, z), cq.Vector(1, 0, 0))

    def hole_loft(self, inner_diameter, inner_x, outer_diameter, outer_x, z):
        return cq.Solid.makeLoft([self.hole_section(inner_diameter, inner_x, z), self.hole_section(outer_diameter, outer_x, z)], True)

    def tapered_hole(self, inner_diameter, outer_diameter, z):
        if inner_diameter == outer_diameter:
            return self.hole(outer_diameter, z)

        bore = self.bore_radius(z)

        top = self.outer_radius(z) + 1

        collar_bottom = self.outer_radius(z) - self.hole_collar(z, outer_diameter)

        bottom = self.hole_loft(inner_diameter, 0, inner_diameter, bore, z)

        cone = self.hole_loft(inner_diameter, bore, outer_diameter, collar_bottom, z)

        collar = self.hole_loft(outer_diameter, collar_bottom, outer_diameter, top, z)

        return bottom.fuse(cone).fuse(collar)

    def split_hole(self, hole, outer_diameter, z):
        hole = hole.val() if hasattr(hole, 'val') else hole

        bridge = cq.Solid.makeBox(
            self.SPLIT_BRIDGE_DEPTH + 1, self.SPLIT_BRIDGE_WIDTH, outer_diameter + 2,
            cq.Vector(self.outer_radius(z) - self.SPLIT_BRIDGE_DEPTH, -self.SPLIT_BRIDGE_WIDTH/2, z - outer_diameter/2 - 1)
        )

        return hole.cut(bridge)

    def pad_radius(self, hole_diameter):
        return hole_diameter/2 + self.PAD_SEAT_WALL + self.PAD_MARGIN

    def turn(self, shape, index):
        return shape.rotate((0, 0, 0), (0, 0, 1), self.KEY_ANGLES_DEGREES[index])

    def pad_seat(self, index):
        z = self.z(self.KEY_HOLE_POSITIONS[index])

        radius = self.KEY_HOLE_DIAMETERS[index]/2

        seat = (
            cq.Workplane('YZ')
            .circle(radius)
            .circle(radius + self.PAD_SEAT_WALL)
            .extrude(self.PAD_SEAT_DEPTH + self.PAD_SEAT_HEIGHT)
            .translate((self.outer_radius(z) - self.PAD_SEAT_DEPTH, 0, z))
        )

        return self.turn(seat, index)

    def key_hole(self, index):
        return self.turn(self.hole(self.KEY_HOLE_DIAMETERS[index], self.z(self.KEY_HOLE_POSITIONS[index])), index)

    def key_frame(self, index):
        pad = self.z(self.KEY_HOLE_POSITIONS[index])
        pivot = self.z(self.RING_POSITIONS[self.KEY_RINGS[index]] + self.KEY_PIVOT_OFFSETS[index])
        touch = self.z(self.KEY_TOUCH_POSITIONS[index])
        magnet = self.z(self.KEY_MAGNET_POSITIONS[index])

        face = self.outer_radius(pad) + self.PAD_SEAT_HEIGHT

        closed = not self.KEY_OPEN_STANDING[index]

        bottom = face

        side = math.copysign(1, pad - pivot)

        end = pad + side * (self.pad_radius(self.KEY_HOLE_DIAMETERS[index]) - self.PAD_END_WALL)

        tilt = self.KEY_TILTS_DEGREES[index] * math.copysign(1, touch - pad)

        return pad, pivot, touch, magnet, face, bottom, closed, end, tilt

    def swing(self, z, x, center_z, center_x, degrees):
        angle = math.radians(degrees)

        dz, dx = z - center_z, x - center_x

        return center_z - dx * math.sin(angle) + dz * math.cos(angle), center_x + dx * math.cos(angle) + dz * math.sin(angle)

    def key_point(self, index, z, x):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        return self.swing(z, x, end, bottom, tilt)

    def key_axis(self, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        return self.key_point(index, pivot, bottom + self.KEY_THICKNESS/2)

    def key_lift(self, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        return math.copysign(math.degrees(math.atan(self.KEY_PAD_LIFTS[index] / abs(pad - pivot))), pad - pivot)

    def rest_point(self, index, z, x):
        z, x = self.key_point(index, z, x)

        if not self.KEY_OPEN_STANDING[index]:
            return z, x

        return self.swing(z, x, *self.key_axis(index), self.key_lift(index))

    def tilted(self, shape, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        return shape.rotate((bottom, 0, end), (bottom, 1, end), tilt)

    def magnet_pocket(self, x_from, z):
        diameter = self.MAGNET_DIAMETER + self.MAGNET_POCKET_CLEARANCE * 2

        return cq.Workplane('YZ').circle(diameter/2).extrude(self.MAGNET_THICKNESS + self.MAGNET_POCKET_CLEARANCE).translate((x_from, 0, z))

    def magnet_seat(self, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        radius = self.MAGNET_DIAMETER/2 + self.MAGNET_POCKET_CLEARANCE + self.MAGNET_BOSS_WALL

        top = bottom - self.MAGNET_GAP

        z, axis = self.key_axis(index)

        lift = 0 if closed else self.key_lift(index)

        surface = self.rest_point(index, magnet, top)[0]

        base = self.swing(*self.swing(surface, self.outer_radius(surface) - 1, z, axis, -lift), end, bottom, -tilt)[1] - radius

        boss = (
            cq.Workplane('YZ')
            .circle(radius)
            .extrude(top - base)
            .translate((base, 0, magnet))
        )

        pocket = self.magnet_pocket(top - self.MAGNET_THICKNESS - self.MAGNET_POCKET_CLEARANCE, magnet)

        return self.turn(self.rested(boss, index), index), self.turn(self.rested(pocket, index), index)

    def rested(self, shape, index):
        shape = self.tilted(shape, index)

        if not self.KEY_OPEN_STANDING[index]:
            return shape

        z, axis = self.key_axis(index)

        return shape.rotate((axis, 0, z), (axis, 1, z), self.key_lift(index))

    def key_ring(self, number):
        center = self.z(self.RING_POSITIONS[number])

        axes = [(index, *self.key_axis(index)) for index, ring in enumerate(self.KEY_RINGS) if ring == number]

        axes += [(index, *self.lever_axis(index)) for index in range(len(self.KEY_RINGS)) if self.KEY_OPEN_STANDING[index] and self.LEVER_RING == number]

        pin = (self.BRASS_DIAMETER + self.BRASS_RING_CLEARANCE)/2

        height = max(axis for index, z, axis in axes) + pin + self.RING_PIN_MARGIN - self.outer_radius(center)

        bottom = center - self.RING_LENGTH/2

        count = max(2, math.ceil(self.RING_LENGTH / self.PROFILE_STEP * 4))

        heights = [bottom + self.RING_LENGTH * i / count for i in range(count + 1)]

        ring = (
            cq.Workplane('XZ')
            .moveTo(self.outer_radius(bottom) - 1, bottom)
            .spline([(self.outer_radius(z) - self.RING_SINK + (height + self.RING_SINK) * math.sin(math.pi * (z - bottom) / self.RING_LENGTH) ** self.RING_POWER, z) for z in heights], includeCurrent=True)
            .lineTo(self.outer_radius(heights[-1]) - 1, heights[-1])
            .close()
            .revolve(360, (0, 0, 0), (0, 1, 0))
        )

        radius = self.outer_radius(center) + height + 1

        for index, z, axis in axes:
            slot = cq.Workplane('XY').box(radius, self.KEY_WIDTH + self.RING_SLOT_CLEARANCE, self.RING_LENGTH + 2, centered=(False, True, True)).translate((0, 0, center))

            hole = cq.Workplane('XZ').cylinder(2 * radius, pin).translate((axis, 0, z))

            ring = ring.cut(self.turn(slot.union(hole), index), clean=False)

        return ring

    def lobe(self, big_center, big_radius, small_center, small_radius):
        (y1, z1), (y2, z2) = big_center, small_center

        distance = math.hypot(y2 - y1, z2 - z1)

        direction = math.atan2(z2 - z1, y2 - y1)

        spread = math.acos((big_radius - small_radius) / distance)

        def point(y, z, radius, angle):
            return (y + radius * math.cos(angle), z + radius * math.sin(angle))

        return (
            cq.Workplane('YZ')
            .moveTo(*point(y1, z1, big_radius, direction + spread))
            .lineTo(*point(y2, z2, small_radius, direction + spread))
            .threePointArc(point(y2, z2, small_radius, direction), point(y2, z2, small_radius, direction - spread))
            .lineTo(*point(y1, z1, big_radius, direction - spread))
            .threePointArc(point(y1, z1, big_radius, direction + math.pi), point(y1, z1, big_radius, direction + spread))
            .close()
            .extrude(self.KEY_THICKNESS)
        )

    def drop(self, touch, toward):
        return self.lobe((0, touch), self.KEY_TOUCH_RADIUS, (0, touch - toward * self.KEY_TOUCH_LENGTH), self.KEY_WIDTH/2)

    def outline(self, shape):
        return shape.clean().faces('<X').val().outerWire()

    def rounded(self, wire, radius):
        return wire.offset2D(radius, 'arc')[0].offset2D(-radius, 'arc')[0]

    def plate(self, wire):
        return cq.Workplane('YZ').add(cq.Face.makeFromWires(wire)).wires().toPending().extrude(self.KEY_THICKNESS)

    def smoothed(self, shape):
        return self.plate(self.rounded(self.rounded(self.outline(shape), self.SWALLOWTAIL_INNER_ROUND), -self.SWALLOWTAIL_OUTER_ROUND))

    def swallowtail(self, touch, toward):
        root = -self.SWALLOWTAIL_LENGTH

        tip = root - self.KEY_TOUCH_LENGTH - self.SWALLOWTAIL_OUTER_ROUND * 4

        arms = cq.Workplane('YZ').rect(self.KEY_WIDTH, -tip).extrude(self.KEY_THICKNESS).translate((0, 0, tip/2))

        for side in (1, -1):
            arms = arms.union(self.lobe((side * self.SWALLOWTAIL_SPAN, 0), self.SWALLOWTAIL_LOBE, (side * self.SWALLOWTAIL_ROOT_SPAN, root), self.SWALLOWTAIL_ROOT))

        notch = cq.Workplane('YZ').circle(self.SWALLOWTAIL_NOTCH).extrude(self.KEY_THICKNESS).translate((0, 0, self.SWALLOWTAIL_NOTCH_OFFSET))

        lower = self.smoothed(self.plate(self.rounded(self.outline(arms), self.SWALLOWTAIL_CROTCH)).cut(notch))

        upper = self.smoothed(arms.union(self.drop(root, 1)).cut(notch))

        size = 4 * (self.SWALLOWTAIL_SPAN + self.SWALLOWTAIL_LOBE) - 2 * tip

        below = cq.Workplane('YZ').rect(size, size).extrude(self.KEY_THICKNESS).translate((0, 0, -self.SWALLOWTAIL_JOIN - size/2))

        tail = lower.intersect(below).union(upper.cut(below)).clean()

        if toward < 0:
            tail = tail.mirror('XY')

        return tail.translate((0, 0, touch))

    def key(self, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        toward = math.copysign(1, touch - pivot)

        side = math.copysign(1, pad - pivot)

        stem = pad + side * self.PAD_STEM_REACH

        tip = touch - toward * self.KEY_TOUCH_LENGTH if closed else touch

        ends = [stem, pivot, tip, magnet - self.KEY_WIDTH/2, magnet + self.KEY_WIDTH/2]

        low = min(ends)
        high = max(ends)

        bar = cq.Workplane('YZ').rect(self.KEY_WIDTH, high - low).extrude(self.KEY_THICKNESS).translate((0, 0, (low + high)/2))

        if closed:
            bar = bar.union(self.drop(touch, toward))
        else:
            step = self.z(self.LEVER_CONTACT_POSITION) - toward * (self.LEVER_NUB_RADIUS + self.LEVER_LAP_CLEARANCE)

            bar = bar.cut(cq.Workplane('YZ').rect(self.KEY_WIDTH + 2, abs(tip - step) + 2).extrude(self.KEY_RECESS_DEPTH).translate((0, 0, (step + tip + toward * 2)/2)))

        key = (
            bar
            .translate((bottom, 0, 0))
            .cut(cq.Workplane('XZ').cylinder(self.KEY_WIDTH + 2, (self.BRASS_DIAMETER + self.BRASS_KEY_CLEARANCE)/2).translate((bottom + self.KEY_THICKNESS/2, 0, pivot)))
            .cut(self.magnet_pocket(bottom, magnet))
        )

        hole_radius = self.KEY_HOLE_DIAMETERS[index]/2 - self.PAD_PLUG_CLEARANCE

        plug = cq.Solid.makeCone(hole_radius - self.PAD_PLUG_TAPER, hole_radius, self.PAD_PLUG_LENGTH, cq.Vector(face - self.PAD_PLUG_LENGTH, 0, pad), cq.Vector(1, 0, 0))

        radius = self.pad_radius(self.KEY_HOLE_DIAMETERS[index])

        slot_start = stem + side * self.PAD_SLOT_CLEARANCE

        slot_end = pad - side * (radius + 1)

        slot = (
            cq.Workplane('XY')
            .box(self.KEY_THICKNESS + 2, self.KEY_WIDTH, abs(slot_end - slot_start), centered=(False, True, True))
            .translate((bottom, 0, (slot_start + slot_end)/2))
        )

        cushion = (
            cq.Workplane('YZ')
            .circle(radius)
            .extrude(self.KEY_THICKNESS)
            .translate((face, 0, pad))
            .union(plug)
            .cut(self.tilted(slot, index))
        )

        key = self.tilted(key, index)

        if not closed:
            z, axis = self.key_axis(index)

            key = key.rotate((axis, 0, z), (axis, 1, z), self.key_lift(index))

            cushion = cushion.rotate((axis, 0, z), (axis, 1, z), self.key_lift(index))

        return self.turn(key, index), self.turn(cushion, index)

    def lever_frame(self, index):
        pad, pivot, touch, magnet, face, bottom, closed, end, tilt = self.key_frame(index)

        contact = self.z(self.LEVER_CONTACT_POSITION)

        (z1, x1), (z2, x2) = self.rest_point(index, end, bottom + self.KEY_RECESS_DEPTH), self.rest_point(index, touch, bottom + self.KEY_RECESS_DEPTH)

        top = x1 + (contact - z1) * (x2 - x1) / (z2 - z1) - self.LEVER_NUB_RADIUS

        return contact, top, self.z(self.RING_POSITIONS[self.LEVER_RING] + self.LEVER_PIVOT_OFFSET), self.z(self.LEVER_TOUCH_POSITION)

    def lever_point(self, index, z, x):
        contact, top, pivot, touch = self.lever_frame(index)

        return self.swing(z, x, contact, top, self.LEVER_TILT_DEGREES)

    def lever_axis(self, index):
        contact, top, pivot, touch = self.lever_frame(index)

        return self.lever_point(index, pivot, top - self.LEVER_TAIL_THICKNESS + self.KEY_THICKNESS/2)

    def lever(self, index):
        contact, top, pivot, touch = self.lever_frame(index)

        toward = math.copysign(1, touch - pivot)

        tail = contact - toward * self.LEVER_NUB_RADIUS

        tip = touch - toward * (self.SWALLOWTAIL_LENGTH + self.KEY_TOUCH_LENGTH)

        low = min(tail, pivot, tip)
        high = max(tail, pivot, tip)

        bar = cq.Workplane('YZ').rect(self.KEY_WIDTH, high - low).extrude(self.KEY_THICKNESS).translate((0, 0, (low + high)/2))

        bottom = top - self.LEVER_TAIL_THICKNESS

        step = self.z(self.KEY_TOUCH_POSITIONS[index]) + toward * self.LEVER_LAP_CLEARANCE

        notch = cq.Workplane('YZ').rect(self.KEY_WIDTH + 2, abs(step - tail) + 1).extrude(self.KEY_THICKNESS).translate((top, 0, (step + tail - toward)/2))

        lever = (
            bar.union(self.swallowtail(touch, toward))
            .translate((bottom, 0, 0))
            .cut(notch)
            .union(cq.Workplane('XZ').cylinder(self.KEY_WIDTH, self.LEVER_NUB_RADIUS).translate((top, 0, contact)))
            .cut(cq.Workplane('XZ').cylinder(self.KEY_WIDTH + 2, (self.BRASS_DIAMETER + self.BRASS_KEY_CLEARANCE)/2).translate((bottom + self.KEY_THICKNESS/2, 0, pivot)))
            .rotate((top, 0, contact), (top, 1, contact), self.LEVER_TILT_DEGREES)
        )

        return self.turn(lever, index)

    def vent_holes(self):
        z = self.z(self.VENT_HOLE_POSITION)

        return cq.Workplane('XZ').circle(self.VENT_HOLE_DIAMETER/2).extrude(self.outer_radius(z) + 1, both=True).translate((0, 0, z))

    @cached_property
    def outside(self):
        bounds = [0, *self.joints, self.length - self.FINIAL_CAP_LENGTH, self.length]

        outline = cq.Workplane('XZ').moveTo(0, 0).lineTo(self.outer_radius(0), 0)

        for start, end in zip(bounds, bounds[1:]):
            count = max(2, math.ceil((end - start) / self.PROFILE_STEP))

            heights = [start + (end - start) * i / count for i in range(count + 1)]

            points = [(self.outer_radius(z), z) for z in heights]

            outline = outline.spline(points[1:], includeCurrent=True)

        neck = self.NECK_DIAMETER/2

        tip = neck - self.NECK_TAPER

        outline = (
            outline
            .lineTo(neck, self.length)
            .lineTo(tip, self.BODY_LENGTH - self.NECK_CHAMFER)
            .lineTo(tip - self.NECK_CHAMFER, self.BODY_LENGTH)
        )

        return outline.lineTo(0, self.BODY_LENGTH).close().revolve(360, (0, 0, 0), (0, 1, 0))

    @cached_property
    def tube(self):
        overshoot = 1

        count = math.ceil(self.BELL_LENGTH / self.PROFILE_STEP)

        flare = [(self.bore_radius(self.BELL_LENGTH * i / count), self.BELL_LENGTH * i / count) for i in range(count + 1)]

        bore = (
            cq.Workplane('XZ')
            .polyline([(0, -overshoot), (flare[0][0], -overshoot), flare[0]])
            .spline(flare[1:], includeCurrent=True)
            .polyline(self.upper_bore, includeCurrent=True)
            .lineTo(self.upper_bore[-1][0], self.BODY_LENGTH + overshoot)
            .lineTo(0, self.BODY_LENGTH + overshoot)
            .close()
            .revolve(360, (0, 0, 0), (0, 1, 0))
        )

        tube = self.outside

        keys = range(len(self.KEY_HOLE_POSITIONS))

        for index in keys:
            boss, pocket = self.magnet_seat(index)

            tube = tube.union(self.pad_seat(index)).union(boss).cut(pocket)

        for number in range(len(self.RING_POSITIONS)):
            tube = tube.union(self.key_ring(number))

        tube = tube.cut(bore).cut(self.vent_holes())

        for index in keys:
            tube = tube.cut(self.key_hole(index))

        for index, (position, inner_diameter) in enumerate(zip(self.TONE_HOLE_POSITIONS, self.TONE_HOLE_INNER_DIAMETERS)):
            z = self.z(position)

            outer_diameter = self.hole_outer_diameter(index)

            hole = self.tapered_hole(inner_diameter, outer_diameter, z)

            if index + 1 in self.SPLIT_HOLES:
                hole = self.split_hole(hole, outer_diameter, z)

            tube = tube.cut(hole)

        return tube

    def piece(self, bottom, top):
        return self.tube.intersect(self.slab(bottom, top))

    def tenon_tube(self, joint):
        tip = joint - self.JOINT_DEPTH

        tenon = self.ring(self.cone_radius, lambda z: self.tenon_radius(joint), tip, joint)

        chamfer = self.ring(
            lambda z: self.tenon_radius(joint) - self.TENON_CHAMFER + (z - tip),
            lambda z: self.tenon_radius(joint) + 1,
            tip,
            tip + self.TENON_CHAMFER
        )

        tenon = tenon.cut(chamfer)

        if self.tenon is Tenon.RECESSED:
            recess = self.ring(
                lambda z: self.tenon_radius(joint) - self.TENON_RECESS_DEPTH,
                lambda z: self.tenon_radius(joint) + 1,
                tip + self.TENON_RECESS_TIP_MARGIN,
                joint - self.TENON_RECESS_SHOULDER_MARGIN
            )

            tenon = tenon.cut(recess)
        elif self.tenon is Tenon.TAPERED:
            taper = self.ring(
                lambda z: self.tenon_radius(joint) - self.TENON_TAPER * (joint - z) / self.JOINT_DEPTH,
                lambda z: self.tenon_radius(joint) + 1,
                tip,
                joint
            )

            tenon = tenon.cut(taper)

        return tenon

    def socket(self, joint):
        bottom = joint - self.JOINT_DEPTH

        return self.revolve([
            (0, bottom),
            (self.tenon_radius(joint) + self.JOINT_CLEARANCE - self.SOCKET_TAPER, bottom),
            (self.tenon_radius(joint) + self.JOINT_CLEARANCE, joint),
            (0, joint)
        ])

    def upper_body(self):
        return self.piece(self.body_joint_z, self.BODY_LENGTH).union(self.tenon_tube(self.body_joint_z))

    def lower_body(self):
        return (
            self.piece(self.bell_joint_z, self.body_joint_z)
            .cut(self.socket(self.body_joint_z))
            .union(self.tenon_tube(self.bell_joint_z))
        )

    def bell(self):
        return self.piece(0, self.bell_joint_z).cut(self.socket(self.bell_joint_z))

if __name__ == '__main__':
    BLUE = 'hsl(240, 100%, 60%)'
    YELLOW = 'hsl(55, 100%, 50%)'

    OPACITY = 1

    oboe = Oboe()

    show_object(oboe.upper_body(), BLUE, OPACITY)
    show_object(oboe.lower_body(), BLUE, OPACITY)
    show_object(oboe.bell(), BLUE, OPACITY)

    for index in range(len(oboe.KEY_HOLE_POSITIONS)):
        key, pad = oboe.key(index)

        show_object(key, YELLOW, OPACITY)
        show_object(pad, YELLOW, OPACITY)

        if oboe.KEY_OPEN_STANDING[index]:
            show_object(oboe.lever(index), YELLOW, OPACITY)
