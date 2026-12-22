import cadquery as cq

from oboe import Oboe

class ReedTest(Oboe):
    REED_SOCKET_LENGTH = 30

    TEST_BELOW = 6
    TEST_STEPS = 60
    TEST_SPACING = 5
    TEST_DIAMETERS = (6.6, 6.8, 7.0, 7.2)

    MARK_WIDTH = 1
    MARK_DEPTH = 0.6
    MARK_HEIGHT = 5
    MARK_ANGLE_DEGREES = 30

    def test_piece(self, diameter, marks):
        bottom = self.BODY_LENGTH - self.TEST_BELOW

        heights = [bottom + (self.length - bottom) * i / self.TEST_STEPS for i in range(self.TEST_STEPS + 1)]

        outside = (
            cq.Workplane('XZ')
            .moveTo(0, bottom)
            .lineTo(self.outer_radius(bottom), bottom)
            .spline([(self.outer_radius(z), z) for z in heights[1:]], includeCurrent=True)
            .lineTo(0, self.length)
            .close()
            .revolve(360, (0, 0, 0), (0, 1, 0))
        )

        bore = (
            cq.Workplane('XZ')
            .polyline([
                (0, bottom - 1),
                (self.cone_radius(bottom - 1), bottom - 1),
                (self.cone_radius(self.BODY_LENGTH), self.BODY_LENGTH),
                (diameter/2, self.BODY_LENGTH),
                (diameter/2, self.length + 1),
                (0, self.length + 1)
            ])
            .close()
            .revolve(360, (0, 0, 0), (0, 1, 0))
        )

        piece = outside.cut(bore)

        radius = self.outer_radius(bottom)

        for mark in range(marks):
            notch = (
                cq.Workplane('XY')
                .box(2 * self.MARK_DEPTH, self.MARK_WIDTH, self.MARK_HEIGHT)
                .translate((radius, 0, bottom + self.MARK_HEIGHT/2))
                .rotate((0, 0, 0), (0, 0, 1), mark * self.MARK_ANGLE_DEGREES)
            )

            piece = piece.cut(notch)

        return piece.translate((0, 0, -bottom))

if __name__ == '__main__':
    BLUE = 'hsl(240, 100%, 60%)'

    OPACITY = 1

    test = ReedTest()

    width = 2 * test.outer_radius(test.length) + test.TEST_SPACING

    for index, diameter in enumerate(test.TEST_DIAMETERS):
        show_object(test.test_piece(diameter, index + 1).translate((index * width, 0, 0)), BLUE, OPACITY)
