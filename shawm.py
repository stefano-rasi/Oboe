import cadquery as cq

LENGTH = 340

TOP_DIAMETER = 3
BOTTOM_DIAMETER = 6

MOUTHPIECE_LENGTH = 20
MOUTHPIECE_DIAMETER = 7.2

TONE_HOLES = [
    [ 100, 1.5 ],
    [ 140, 1.5 ],
    [ 180, 1.5 ],
    [ 220, 1.5 ],
    [ 260, 1.5 ],
    [ 300, 1.5 ]
]

JOINT_LENGTH = 15
JOINT_THICKNESS = 1.5

JOINT_TOLERANCE = 0.05

TOP_WALL_DIAMETER = MOUTHPIECE_DIAMETER + 2 * 1.5
BOTTOM_WALL_DIAMETER = TOP_WALL_DIAMETER

oboe = (
    cq.Workplane('XY')
    .circle(BOTTOM_WALL_DIAMETER/2)
    .workplane(offset=(LENGTH + MOUTHPIECE_LENGTH))
    .circle(TOP_WALL_DIAMETER/2)
    .loft(combine=True)
    .cut(
        cq.Workplane("XY")
        .circle(BOTTOM_DIAMETER/2)
        .workplane(offset=(LENGTH + MOUTHPIECE_LENGTH))
        .circle(TOP_DIAMETER/2)
        .loft(combine=True)
    )
    .cut(
        cq.Workplane("XY")
        .circle(MOUTHPIECE_DIAMETER/2)
        .workplane(offset=(MOUTHPIECE_LENGTH))
        .circle(MOUTHPIECE_DIAMETER/2)
        .loft(combine=True)
        .translate((0, 0, LENGTH))
    )
)

for tone_hole in TONE_HOLES:
    oboe = oboe.cut(
        cq.Workplane('YZ')
        .circle(tone_hole[1])
        .extrude(BOTTOM_WALL_DIAMETER)
        .translate((0, 0, LENGTH - tone_hole[0]))
    )

joints = (
    cq.Workplane('XY')
    .circle(BOTTOM_WALL_DIAMETER/2 + JOINT_THICKNESS)
    .workplane(offset=(LENGTH + MOUTHPIECE_LENGTH))
    .circle(TOP_WALL_DIAMETER/2 + JOINT_THICKNESS)
    .loft(combine=True)
    .cut(
        cq.Workplane("XY")
        .circle(BOTTOM_WALL_DIAMETER/2 + JOINT_TOLERANCE)
        .workplane(offset=(LENGTH + MOUTHPIECE_LENGTH))
        .circle(TOP_WALL_DIAMETER/2 + JOINT_TOLERANCE)
        .loft(combine=True)
    )
)

joint_position = LENGTH - TONE_HOLES[2][0] - ((TONE_HOLES[3][0] - TONE_HOLES[2][0]) / 2)

joint = joints.intersect(
    cq.Workplane('XY')
    .circle(BOTTOM_WALL_DIAMETER)
    .extrude(JOINT_LENGTH)
    .translate((0, 0, joint_position - JOINT_LENGTH/2))
)

first_piece = (
    oboe.faces('<Z')
    .workplane(-joint_position)
    .split(False, True)
)

second_piece = (
    oboe.faces('<Z')
    .workplane(-joint_position)
    .split(True, False)
)

first_piece = first_piece.union(joint)

show_object(first_piece, 'hsl(60, 100%, 50%)', 0.5)
show_object(second_piece, 'hsl(120, 100%, 50%)', 0.5)