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
    BULB_RISE = 8
    BULB_POWER = 1.4
    BULB_SWELL = 4.5

    BODY_LENGTH = 470

    PROFILE_STEP = 1

    SOCKET_TAPER = 0.15

    BELL_WALL = 3
    BELL_POWER = 2
    BELL_SWELL = 18
    BELL_LENGTH = 80
    BELL_LIP_DEPTH = 6
    BELL_LIP_POWER = 3
    BELL_LIP_LENGTH = 20

    JOINT_DEPTH = 12
    JOINT_CLEARANCE = 0.05

    FINIAL_CAP_SWELL = 4
    FINIAL_CAP_LENGTH = 10

    VENT_HOLE_DIAMETER = 5
    VENT_HOLE_POSITION = 376.5

    SPLIT_HOLES = (3, 5)
    SPLIT_BRIDGE_WIDTH = 1.2
    SPLIT_BRIDGE_DEPTH = 3

    REED_SOCKET_LENGTH = 20
    REED_SOCKET_DIAMETER = 7.2

    STAPLE_BORE_DIAMETER = 4.7

    BODY_SPLIT_AFTER_HOLE = 3

    OUTER_TOP_DIAMETER = 14
    OUTER_BOTTOM_DIAMETER = 24

    BORE_HALF_ANGLE_DEGREES = 0.71

    TONE_HOLE_MARGIN = 5
    TONE_HOLE_POSITIONS = (98.5, 138.5, 178.5, 231.5, 261.8, 301.8)
    TONE_HOLE_MIN_COLLAR = 0.8
    TONE_HOLE_OUTER_RATIO = 0.6
    TONE_HOLE_INNER_DIAMETERS = (3.8, 4.4, 5.5, 6.4, 6.7, 4.0)

    TENON_TAPER = 0.2
    TENON_CHAMFER = 0.5
    TENON_THICKNESS = 2.5
    TENON_RECESS_DEPTH = 0.3
    TENON_RECESS_TIP_MARGIN = 1.5
    TENON_RECESS_SHOULDER_MARGIN = 1.5

    def __init__(self, tenon=Tenon.FLAT):
        self.tenon = tenon

        self.length = self.BODY_LENGTH + self.REED_SOCKET_LENGTH

        self.bore_taper = 2 * math.tan(math.radians(self.BORE_HALF_ANGLE_DEGREES))

        self.bulb_length = self.JOINT_DEPTH + self.BULB_LIP + self.BULB_RISE

        first = self.z(self.TONE_HOLE_POSITIONS[0]) + self.hole_outer_diameter(0)/2

        self.finial_bottom = (self.length - self.FINIAL_CAP_LENGTH + first)/2 - self.bulb_length/2

        split = self.BODY_SPLIT_AFTER_HOLE

        last = len(self.TONE_HOLE_POSITIONS) - 1

        above = self.z(self.TONE_HOLE_POSITIONS[split - 1]) - self.hole_outer_diameter(split - 1)/2
        below = self.z(self.TONE_HOLE_POSITIONS[split]) + self.hole_outer_diameter(split)/2

        self.body_joint_z = (above + below)/2 + self.bulb_length/2

        vent = self.z(self.VENT_HOLE_POSITION) + self.VENT_HOLE_DIAMETER/2

        bottom = self.z(self.TONE_HOLE_POSITIONS[last]) - self.hole_outer_diameter(last)/2

        self.bell_joint_z = (bottom + vent)/2 + self.bulb_length/2

        self.joints = (self.bell_joint_z, self.body_joint_z)

    def z(self, position_from_reed_socket):
        return self.BODY_LENGTH - position_from_reed_socket

    def cone_radius(self, z):
        return (self.STAPLE_BORE_DIAMETER + (self.BODY_LENGTH - z) * self.bore_taper) / 2

    def bore_radius(self, z):
        flare = self.tube_radius(0) + self.BELL_SWELL - self.BELL_WALL - self.cone_radius(0)

        return self.cone_radius(z) + flare * self.bell_swell(z) / self.BELL_SWELL

    def tube_radius(self, z):
        top = self.OUTER_TOP_DIAMETER/2
        bottom = self.OUTER_BOTTOM_DIAMETER/2

        return top + (bottom - top) * (self.BODY_LENGTH - min(z, self.BODY_LENGTH)) / self.BODY_LENGTH

    def tenon_radius(self, z):
        return self.cone_radius(z) + self.TENON_THICKNESS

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

    def bulb(self, z, bottom):
        return self.onion(z, bottom, bottom + self.bulb_length, self.BULB_SWELL, 1, self.BULB_POWER)

    def bell_swell(self, z):
        if z >= self.BELL_LENGTH:
            return 0

        lip = self.BELL_LIP_DEPTH * max(1 - z / self.BELL_LIP_LENGTH, 0) ** self.BELL_LIP_POWER

        return self.BELL_SWELL * (1 - max(z, 0) / self.BELL_LENGTH) ** self.BELL_POWER - lip

    def outer_radius(self, z):
        radius = self.tube_radius(z)

        for joint in self.joints:
            radius += self.bulb(z, joint - self.bulb_length)

        radius += self.bulb(z, self.finial_bottom)

        cap = self.length - self.FINIAL_CAP_LENGTH

        radius += self.FINIAL_CAP_SWELL * min(max((z - cap) / self.FINIAL_CAP_LENGTH, 0), 1) ** self.BELL_POWER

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

        return outline.lineTo(0, self.length).close().revolve(360, (0, 0, 0), (0, 1, 0))

    @cached_property
    def tube(self):
        overshoot = 1

        count = math.ceil(self.BELL_LENGTH / self.PROFILE_STEP)

        flare = [(self.bore_radius(self.BELL_LENGTH * i / count), self.BELL_LENGTH * i / count) for i in range(count + 1)]

        bore = (
            cq.Workplane('XZ')
            .polyline([(0, -overshoot), (flare[0][0], -overshoot), flare[0]])
            .spline(flare[1:], includeCurrent=True)
            .lineTo(self.cone_radius(self.BODY_LENGTH), self.BODY_LENGTH)
            .lineTo(self.REED_SOCKET_DIAMETER/2, self.BODY_LENGTH)
            .lineTo(self.REED_SOCKET_DIAMETER/2, self.length + overshoot)
            .lineTo(0, self.length + overshoot)
            .close()
            .revolve(360, (0, 0, 0), (0, 1, 0))
        )

        tube = self.outside.cut(bore).cut(self.vent_holes())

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

        tenon = self.ring(self.cone_radius, self.tenon_radius, tip, joint)

        chamfer = self.ring(
            lambda z: self.tenon_radius(tip) - self.TENON_CHAMFER + (z - tip),
            lambda z: self.tenon_radius(tip) + 1,
            tip,
            tip + self.TENON_CHAMFER
        )

        tenon = tenon.cut(chamfer)

        if self.tenon is Tenon.RECESSED:
            recess = self.ring(
                lambda z: self.tenon_radius(z) - self.TENON_RECESS_DEPTH,
                lambda z: self.tenon_radius(z) + 1,
                tip + self.TENON_RECESS_TIP_MARGIN,
                joint - self.TENON_RECESS_SHOULDER_MARGIN
            )

            tenon = tenon.cut(recess)
        elif self.tenon is Tenon.TAPERED:
            taper = self.ring(
                lambda z: self.tenon_radius(z) - self.TENON_TAPER * (joint - z) / self.JOINT_DEPTH,
                lambda z: self.tenon_radius(z) + 1,
                tip,
                joint
            )

            tenon = tenon.cut(taper)

        return tenon

    def socket(self, joint):
        bottom = joint - self.JOINT_DEPTH

        return self.revolve([
            (0, bottom),
            (self.tenon_radius(bottom) + self.JOINT_CLEARANCE - self.SOCKET_TAPER, bottom),
            (self.tenon_radius(joint) + self.JOINT_CLEARANCE, joint),
            (0, joint)
        ])

    def upper_body(self):
        return self.piece(self.body_joint_z, self.length).union(self.tenon_tube(self.body_joint_z))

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

    OPACITY = 1

    oboe = Oboe()

    show_object(oboe.upper_body(), BLUE, OPACITY)
    show_object(oboe.lower_body(), BLUE, OPACITY)
    show_object(oboe.bell(), BLUE, OPACITY)
