import math

from enum import Enum, auto
from functools import cached_property

import cadquery as cq

class Tenon(Enum):
    FLAT = auto()
    TAPERED = auto()
    RECESSED = auto()

class Oboe:
    BEAD_GAP = 2
    BEAD_RISE = 2
    BEAD_WIDTH = 1
    BEAD_HEIGHT = 1

    BELL_LIP = 1.5
    BELL_BELLY = 8
    BELL_HEIGHT = 11
    BELL_LENGTH = 40

    PROFILE_STEP = 1

    BODY_LENGTH = 395

    BULB_LIP = 1
    BULB_RISE = 8
    BULB_POWER = 1.5
    BULB_SWEEP = 0.75
    BULB_HEIGHT = 4.5

    SOCKET_TAPER = 0.15

    WALL_THICKNESS = 1.5

    FINIAL_RISE = 15
    FINIAL_POWER = 1.5
    FINIAL_SWEEP = 0.8
    FINIAL_HEIGHT = 6.25

    MARK_DEPTH = 0.3
    MARK_SPACING = 2.5
    MARK_DIAMETER = 1.5
    MARK_TIP_DISTANCE = 5

    JOINT_DEPTH = 12
    JOINT_CLEARANCE = 0.05

    BODY_SPLIT_AFTER_HOLE = 3

    REED_SOCKET_LENGTH = 20
    REED_SOCKET_DIAMETER = 7.2

    STAPLE_BORE_DIAMETER = 4.7

    BORE_HALF_ANGLE_DEGREES = 0.71

    TENON_TAPER = 0.2
    TENON_CHAMFER = 0.5
    TENON_RECESS_DEPTH = 0.3
    TENON_RECESS_TIP_MARGIN = 1.5
    TENON_RECESS_SHOULDER_MARGIN = 1.5

    TONE_HOLE_MARGIN = 5
    TONE_HOLE_BORE_RATIO = 0.55
    TONE_HOLE_POSITIONS = (108, 147, 191, 240, 265, 321)

    def __init__(self, tenon=Tenon.FLAT):
        self.tenon = tenon

        self.length = self.BODY_LENGTH + self.REED_SOCKET_LENGTH

        self.bore_taper = 2 * math.tan(math.radians(self.BORE_HALF_ANGLE_DEGREES))

        self.bead_reach = self.BEAD_GAP + 2 * self.BEAD_RISE + self.BEAD_WIDTH

        self.finial_bottom = self.BODY_LENGTH - self.FINIAL_RISE

        split = self.BODY_SPLIT_AFTER_HOLE

        last = len(self.TONE_HOLE_POSITIONS) - 1

        above = self.z(self.TONE_HOLE_POSITIONS[split - 1]) - self.hole_diameter(split - 1)/2
        below = self.z(self.TONE_HOLE_POSITIONS[split]) + self.hole_diameter(split)/2

        bulb = self.JOINT_DEPTH + self.BULB_LIP + self.BULB_RISE

        self.body_joint_z = (above + below)/2 + (bulb - self.bead_reach)/2
        self.bell_joint_z = self.z(self.TONE_HOLE_POSITIONS[last]) - self.hole_diameter(last)/2 - self.TONE_HOLE_MARGIN - self.bead_reach

        self.joints = (self.bell_joint_z, self.body_joint_z)

    def z(self, position_from_reed_socket):
        return self.BODY_LENGTH - position_from_reed_socket

    def bore_radius(self, z):
        return (self.STAPLE_BORE_DIAMETER + (self.BODY_LENGTH - z) * self.bore_taper) / 2

    def tube_radius(self, z):
        return self.bore_radius(min(z, self.BODY_LENGTH)) + self.WALL_THICKNESS

    def hole_diameter(self, index):
        return 2 * self.bore_radius(self.z(self.TONE_HOLE_POSITIONS[index])) * self.TONE_HOLE_BORE_RATIO

    def ease(self, t):
        t = min(max(t, 0), 1)

        return (1 - math.cos(math.pi * t)) / 2

    def bead(self, z, bottom):
        start = bottom + self.BEAD_RISE
        end = start + self.BEAD_WIDTH

        if z < start:
            return self.BEAD_HEIGHT * self.ease((z - bottom) / self.BEAD_RISE)

        if z <= end:
            return self.BEAD_HEIGHT

        return self.BEAD_HEIGHT * (1 - self.ease((z - end) / self.BEAD_RISE))

    def onion(self, z, bottom, top, height, sweep, power):
        if not bottom < z <= top:
            return 0

        return height * math.sin(math.pi * sweep * (z - bottom) / (top - bottom)) ** power

    def bulb_bottom(self, joint):
        return joint - self.JOINT_DEPTH - self.BULB_LIP - self.BULB_RISE

    def bell_swell(self, z):
        if z >= self.BELL_LENGTH:
            return 0

        if z >= self.BELL_BELLY:
            return self.BELL_HEIGHT * self.ease((self.BELL_LENGTH - z) / (self.BELL_LENGTH - self.BELL_BELLY))

        return self.BELL_HEIGHT - self.BELL_LIP * self.ease((self.BELL_BELLY - z) / self.BELL_BELLY)

    def outer_radius(self, z, above_joint=False):
        radius = self.tube_radius(z)

        for joint in self.joints:
            if z < joint or (z == joint and not above_joint):
                radius += self.onion(z, self.bulb_bottom(joint), joint, self.BULB_HEIGHT, self.BULB_SWEEP, self.BULB_POWER)

            radius += self.bead(z, joint + self.BEAD_GAP)

        radius += self.bead(z, self.finial_bottom - self.bead_reach)

        radius += self.onion(z, self.finial_bottom, self.length, self.FINIAL_HEIGHT, self.FINIAL_SWEEP, self.FINIAL_POWER)

        radius += self.bead(z, self.length - self.bead_reach + self.BEAD_GAP)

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
        radius = self.tube_radius(0) + self.BELL_HEIGHT + 10

        return cq.Workplane('XY').circle(radius).extrude(z_to - z_from).translate((0, 0, z_from))

    def hole(self, diameter, z):
        return cq.Workplane('YZ').circle(diameter/2).extrude(self.outer_radius(z) + 1).translate((0, 0, z))

    @cached_property
    def outside(self):
        bounds = [0, *self.joints, self.length]

        outline = cq.Workplane('XZ').moveTo(0, 0)

        for start, end in zip(bounds, bounds[1:]):
            count = max(2, math.ceil((end - start) / self.PROFILE_STEP))

            heights = [start + (end - start) * i / count for i in range(count + 1)]

            points = [(self.outer_radius(z, above_joint=index == 0), z) for index, z in enumerate(heights)]

            outline = outline.lineTo(*points[0]).spline(points[1:], includeCurrent=True)

        return outline.lineTo(0, self.length).close().revolve(360, (0, 0, 0), (0, 1, 0))

    @cached_property
    def tube(self):
        overshoot = 1

        bore = self.revolve([
            (0, -overshoot),
            (self.bore_radius(-overshoot), -overshoot),
            (self.bore_radius(self.BODY_LENGTH), self.BODY_LENGTH),
            (self.REED_SOCKET_DIAMETER/2, self.BODY_LENGTH),
            (self.REED_SOCKET_DIAMETER/2, self.length + overshoot),
            (0, self.length + overshoot)
        ])

        tube = self.outside.cut(bore)

        for index, position in enumerate(self.TONE_HOLE_POSITIONS):
            tube = tube.cut(self.hole(self.hole_diameter(index), self.z(position)))

        return tube

    def piece(self, bottom, top):
        return self.tube.intersect(self.slab(bottom, top))

    def tenon_tube(self, joint):
        tip = joint - self.JOINT_DEPTH

        tenon = self.ring(self.bore_radius, self.tube_radius, tip, joint)

        chamfer = self.ring(
            lambda z: self.tube_radius(tip) - self.TENON_CHAMFER + (z - tip),
            lambda z: self.tube_radius(tip) + 1,
            tip,
            tip + self.TENON_CHAMFER
        )

        tenon = tenon.cut(chamfer)

        if self.tenon is Tenon.RECESSED:
            recess = self.ring(
                lambda z: self.tube_radius(z) - self.TENON_RECESS_DEPTH,
                lambda z: self.tube_radius(z) + 1,
                tip + self.TENON_RECESS_TIP_MARGIN,
                joint - self.TENON_RECESS_SHOULDER_MARGIN
            )

            tenon = tenon.cut(recess)
        elif self.tenon is Tenon.TAPERED:
            taper = self.ring(
                lambda z: self.tube_radius(z) - self.TENON_TAPER * (joint - z) / self.JOINT_DEPTH,
                lambda z: self.tube_radius(z) + 1,
                tip,
                joint
            )

            tenon = tenon.cut(taper)

        return tenon

    def socket(self, joint):
        bottom = joint - self.JOINT_DEPTH

        return self.revolve([
            (0, bottom),
            (self.tube_radius(bottom) + self.JOINT_CLEARANCE - self.SOCKET_TAPER, bottom),
            (self.tube_radius(joint) + self.JOINT_CLEARANCE, joint),
            (0, joint)
        ])

    def dots(self, count, z, above_joint=False):
        radius = self.outer_radius(z, above_joint)

        dots = None

        for index in range(count):
            angle = math.degrees((index - (count - 1)/2) * self.MARK_SPACING / radius)

            dot = (
                cq.Workplane('YZ')
                .circle(self.MARK_DIAMETER/2)
                .extrude(self.MARK_DEPTH + 1)
                .translate((radius - self.MARK_DEPTH, 0, z))
                .rotate((0, 0, 0), (0, 0, 1), 180 + angle)
            )

            dots = dot if dots is None else dots.union(dot)

        return dots

    def joint_marks(self, count, joint):
        female = self.dots(count, joint - self.JOINT_DEPTH/2)

        male = self.dots(count, joint + self.bead_reach + self.MARK_TIP_DISTANCE, above_joint=True)

        return female, male

    def upper_body(self):
        upper_body = self.piece(self.body_joint_z, self.length).union(self.tenon_tube(self.body_joint_z))

        _, male = self.joint_marks(1, self.body_joint_z)

        return upper_body.cut(male)

    def lower_body(self):
        lower_body = (
            self.piece(self.bell_joint_z, self.body_joint_z)
            .cut(self.socket(self.body_joint_z))
            .union(self.tenon_tube(self.bell_joint_z))
        )

        body_female, _ = self.joint_marks(1, self.body_joint_z)

        _, bell_male = self.joint_marks(2, self.bell_joint_z)

        return lower_body.cut(body_female).cut(bell_male)

    def bell(self):
        bell = self.piece(0, self.bell_joint_z).cut(self.socket(self.bell_joint_z))

        female, _ = self.joint_marks(2, self.bell_joint_z)

        return bell.cut(female)

if __name__ == '__main__':
    BLUE = 'hsl(208, 80%, 44%)'

    OPACITY = 1

    oboe = Oboe()

    show_object(oboe.upper_body(), BLUE, OPACITY)
    show_object(oboe.lower_body(), BLUE, OPACITY)
    show_object(oboe.bell(), BLUE, OPACITY)
