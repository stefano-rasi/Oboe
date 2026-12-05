from math import radians, tan
from functools import cached_property

import cadquery as cq

class Oboe:
    BODY_LENGTH = 395

    WALL_THICKNESS = 1.5

    JOINT_LENGTH = 15
    JOINT_THICKNESS = 1.5
    JOINT_CLEARANCE = 0.05

    TONE_HOLE_BORE_RATIO = 0.55
    TONE_HOLE_POSITIONS = (108, 147, 191, 240, 265, 321)

    REED_SOCKET_LENGTH = 20
    REED_SOCKET_DIAMETER = 7.2

    STAPLE_BORE_DIAMETER = 4.7

    BODY_SPLIT_AFTER_HOLE = 3

    BORE_HALF_ANGLE_DEGREES = 0.71

    def __init__(self):
        self.length = self.BODY_LENGTH + self.REED_SOCKET_LENGTH

        self.bore_taper = 2 * tan(radians(self.BORE_HALF_ANGLE_DEGREES))

        self.reed_socket_outer_radius = self.REED_SOCKET_DIAMETER/2 + self.WALL_THICKNESS

        split = self.BODY_SPLIT_AFTER_HOLE

        self.body_joint_z = self.z((self.TONE_HOLE_POSITIONS[split - 1] + self.TONE_HOLE_POSITIONS[split]) / 2)

    def z(self, position_from_reed_socket):
        return self.BODY_LENGTH - position_from_reed_socket

    def bore_radius(self, z):
        return (self.STAPLE_BORE_DIAMETER + (self.BODY_LENGTH - z) * self.bore_taper) / 2

    def outer_radius(self, z):
        return self.bore_radius(z) + self.WALL_THICKNESS

    def revolve(self, points):
        return cq.Workplane('XZ').polyline(points).close().revolve(360, (0, 0, 0), (0, 1, 0))

    def ring(self, inner_radius, outer_radius, z_from, z_to):
        return self.revolve([
            (inner_radius(z_from), z_from),
            (outer_radius(z_from), z_from),
            (outer_radius(z_to), z_to),
            (inner_radius(z_to), z_to)
        ])

    def hole(self, diameter, z):
        return cq.Workplane('YZ').circle(diameter/2).extrude(self.outer_radius(0)).translate((0, 0, z))

    @cached_property
    def tube(self):
        overshoot = 1

        collar_z = self.BODY_LENGTH - (self.reed_socket_outer_radius - self.outer_radius(self.BODY_LENGTH))

        outside = self.revolve([
            (0, 0),
            (self.outer_radius(0), 0),
            (self.outer_radius(collar_z), collar_z),
            (self.reed_socket_outer_radius, self.BODY_LENGTH),
            (self.reed_socket_outer_radius, self.length),
            (0, self.length)
        ])

        bore = self.revolve([
            (0, -overshoot),
            (self.bore_radius(-overshoot), -overshoot),
            (self.bore_radius(self.BODY_LENGTH), self.BODY_LENGTH),
            (self.REED_SOCKET_DIAMETER/2, self.BODY_LENGTH),
            (self.REED_SOCKET_DIAMETER/2, self.length + overshoot),
            (0, self.length + overshoot)
        ])

        tube = outside.cut(bore)

        for position in self.TONE_HOLE_POSITIONS:
            z = self.z(position)

            tube = tube.cut(self.hole(2 * self.bore_radius(z) * self.TONE_HOLE_BORE_RATIO, z))

        return tube

    def segment(self, start, end=None):
        piece = self.tube

        if start > 0:
            piece = piece.faces('<Z').workplane(-start).split(keepBottom=True)

        if end is not None:
            piece = piece.faces('<Z').workplane(-(end - start)).split(keepTop=True)

        return piece

    def socket(self, z, bonded_below):
        sleeve = self.ring(
            lambda z: self.outer_radius(z) + self.JOINT_CLEARANCE,
            lambda z: self.outer_radius(z) + self.JOINT_THICKNESS,
            z - self.JOINT_LENGTH/2,
            z + self.JOINT_LENGTH/2
        )

        bond = self.ring(
            lambda z: self.outer_radius(z) - self.WALL_THICKNESS/2,
            lambda z: self.outer_radius(z) + self.JOINT_CLEARANCE,
            z - self.JOINT_LENGTH/2 if bonded_below else z,
            z if bonded_below else z + self.JOINT_LENGTH/2
        )

        return sleeve.union(bond)

    def upper_body(self):
        return self.segment(self.body_joint_z).union(self.socket(self.body_joint_z, bonded_below=False))

    def lower_body(self):
        return self.segment(0, self.body_joint_z)

BLUE = 'hsl(208, 80%, 44%)'

oboe = Oboe()

show_object(oboe.upper_body(), BLUE)
show_object(oboe.lower_body(), BLUE)
