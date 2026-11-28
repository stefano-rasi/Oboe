from functools import cached_property

import cadquery as cq

class Shawm:
    BODY_LENGTH = 340

    WALL_THICKNESS = 1.5

    JOINT_LENGTH = 15
    JOINT_THICKNESS = 1.5

    JOINT_CLEARANCE = 0.05

    REED_SOCKET_LENGTH = 20
    REED_SOCKET_DIAMETER = 7.2

    BORE_TOP_DIAMETER = 3
    BORE_BOTTOM_DIAMETER = 6

    TONE_HOLE_DIAMETER = 3
    TONE_HOLE_POSITIONS = (100, 140, 180, 220, 260, 300)

    BODY_SPLIT_AFTER_HOLE = 3

    def __init__(self):
        self.length = self.BODY_LENGTH + self.REED_SOCKET_LENGTH

        self.outer_radius = self.REED_SOCKET_DIAMETER/2 + self.WALL_THICKNESS

        self.socket_radius = self.outer_radius + self.JOINT_CLEARANCE
        self.socket_outer_radius = self.outer_radius + self.JOINT_THICKNESS

        split = self.BODY_SPLIT_AFTER_HOLE

        self.body_joint_z = self.z((self.TONE_HOLE_POSITIONS[split - 1] + self.TONE_HOLE_POSITIONS[split]) / 2)

    def z(self, position_from_reed_socket):
        return self.BODY_LENGTH - position_from_reed_socket

    def pipe(self, outer_radius, inner_radius, height):
        return cq.Workplane('XY').circle(outer_radius).circle(inner_radius).extrude(height)

    def cone(self, bottom_diameter, top_diameter, height):
        return (
            cq.Workplane('XY')
            .circle(bottom_diameter/2)
            .workplane(offset=height)
            .circle(top_diameter/2)
            .loft(combine=True)
        )

    def hole(self, diameter, z):
        return cq.Workplane('YZ').circle(diameter/2).extrude(self.outer_radius).translate((0, 0, z))

    @cached_property
    def tube(self):
        tube = (
            cq.Workplane('XY')
            .circle(self.outer_radius)
            .extrude(self.length)
            .cut(self.cone(self.BORE_BOTTOM_DIAMETER, self.BORE_TOP_DIAMETER, self.length))
            .cut(
                cq.Workplane('XY')
                .circle(self.REED_SOCKET_DIAMETER/2)
                .extrude(self.REED_SOCKET_LENGTH)
                .translate((0, 0, self.BODY_LENGTH))
            )
        )

        for position in self.TONE_HOLE_POSITIONS:
            tube = tube.cut(self.hole(self.TONE_HOLE_DIAMETER, self.z(position)))

        return tube

    def segment(self, start, end=None):
        piece = self.tube

        if start > 0:
            piece = piece.faces('<Z').workplane(-start).split(keepBottom=True)

        if end is not None:
            piece = piece.faces('<Z').workplane(-(end - start)).split(keepTop=True)

        return piece

    def socket(self, z, bonded_below):
        sleeve = self.pipe(self.socket_outer_radius, self.socket_radius, self.JOINT_LENGTH)

        bond = self.pipe(self.socket_radius, self.outer_radius, self.JOINT_LENGTH/2).translate((0, 0, 0 if bonded_below else self.JOINT_LENGTH/2))

        return sleeve.union(bond).translate((0, 0, z - self.JOINT_LENGTH/2))

    def upper_body(self):
        return self.segment(self.body_joint_z).union(self.socket(self.body_joint_z, bonded_below=False))

    def lower_body(self):
        return self.segment(0, self.body_joint_z)

shawm = Shawm()

show_object(shawm.upper_body())
show_object(shawm.lower_body())
