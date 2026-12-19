import math
import subprocess
import sys

import numpy as np

from scipy.optimize import least_squares

import acoustics

REFERENCE_COMMIT = '4fc71bd'

KEY_MARGIN = 3
RING_MARGIN = 1.5
VENT_MARGIN = 3
FINGER_SPACING = (22, 40)
LAST_HOLE_DROP = 20
HAND_SPACING_MAX = 65
RIGHT_HAND_FREEDOM = 3

MIN_HOLE_DIAMETER = 2.5
MAX_HOLE_DIAMETER = 8
MIN_KEY_HOLE_DIAMETERS = (4.5, 6)
MAX_KEY_HOLE_DIAMETERS = (7, 8)

TAPER_WEIGHT = 3
LAYOUT_WEIGHT = 20
CHROMATIC_WEIGHT = 0.3


def reference_offset():
    source = subprocess.run(['git', 'show', f'{REFERENCE_COMMIT}:oboe.py'], capture_output=True, text=True, check=True, cwd=acoustics.OBOE_PATH.parent).stdout

    model = acoustics.Model(acoustics.load_oboe(source=source))

    fingering, name = acoustics.SCALE[0]

    target = acoustics.note_frequency(name)

    return 1200 * math.log2(model.resonances_near([(fingering, target)])[0] / target)


def requests(offset):
    return [(fingering, acoustics.note_frequency(name) * 2 ** (offset / 1200)) for fingering, name in acoustics.SCALE]


def chromatic_requests(offset):
    return [(fingering, acoustics.note_frequency(name) * 2 ** (offset / 1200)) for name, fingerings in acoustics.CHROMATIC for fingering in fingerings]


def best_chromatic(cents):
    best = []

    start = 0

    for name, fingerings in acoustics.CHROMATIC:
        options = list(zip(fingerings, cents[start:start + len(fingerings)]))

        best.append((name, *min(options, key=lambda option: abs(option[1]))))

        start += len(fingerings)

    return best


def outer_diameters(model):
    return [model.outer_diameter(model.oboe.z(position), diameter) for position, diameter in zip(model.positions, model.diameters)]


def hand_gap_minimum(oboe, outers):
    split = oboe.BODY_SPLIT_AFTER_HOLE

    bulb = oboe.bulb_length

    return bulb + (outers[split - 1] + outers[split]) / 2 + 2 * oboe.TONE_HOLE_MARGIN


def vent_minimum(oboe, keys, diameters):
    return keys[-1] + oboe.pad_radius(diameters[-1]) + oboe.bulb_length + 2 * VENT_MARGIN + oboe.VENT_HOLE_DIAMETER / 2


def key_errors(oboe, positions, outers, keys, diameters):
    upper, lower = [oboe.pad_radius(diameter) for diameter in diameters]

    first, second = [(position - oboe.RING_LENGTH / 2, position + oboe.RING_LENGTH / 2) for position in oboe.RING_POSITIONS]

    return [
        min(keys[0] - positions[-1] - outers[-1] / 2 - upper - KEY_MARGIN, 0),
        min(keys[0] - upper - first[1] - RING_MARGIN, 0),
        min(second[0] - keys[0] - upper - RING_MARGIN, 0),
        min(keys[1] - lower - second[1] - RING_MARGIN, 0),
    ]


def layout(x, split, count):
    first, finger, hand, gap, vent, shift, drop = x[:7]

    keys = list(x[7 + count:9 + count])

    key_diameters = list(x[9 + count:])

    x = x[:7 + count]

    upper = [first + finger * index for index in range(split)]

    lower = [upper[-1] + gap + hand * index for index in range(count - split)]

    lower[1:-1] = [position + shift for position in lower[1:-1]]

    lower[-1] += drop

    return vent, upper + lower, list(x[7:]), keys, key_diameters


def equalize(model, offset):
    oboe = model.oboe

    count = len(model.positions)

    split = oboe.BODY_SPLIT_AFTER_HOLE

    targets = requests(offset)

    chromatic = chromatic_requests(offset)

    def apply(x):
        model.vent_position, model.positions, model.diameters, model.key_positions, model.key_diameters = layout(x, split, count)

        for number in model.split_holes:
            model.diameters[number - 1] = model.outer_diameter(oboe.z(model.positions[number - 1]), 0)

    def residuals(x):
        apply(x)

        outers = outer_diameters(model)

        positions = model.positions

        gap = positions[split] - positions[split - 1]

        layout_errors = [
            min(gap - hand_gap_minimum(oboe, outers), 0),
            min(model.vent_position - vent_minimum(oboe, model.key_positions, model.key_diameters), 0),
            *key_errors(oboe, positions, outers, model.key_positions, model.key_diameters),
        ]

        for a, b in zip(positions[split:], positions[split + 1:]):
            layout_errors += [min(b - a - FINGER_SPACING[0], 0), min(FINGER_SPACING[1] - (b - a), 0)]

        tapers = [inner - outer for inner, outer in zip(model.diameters, outers)]

        cents = model.quick_cents(targets + chromatic)

        scale = cents[:len(targets)]

        crosses = [CHROMATIC_WEIGHT * error for _, _, error in best_chromatic(cents[len(targets):])]

        return scale + crosses + [TAPER_WEIGHT * taper for taper in tapers] + [LAYOUT_WEIGHT * error for error in layout_errors]

    positions = model.positions

    x0 = [
        positions[0],
        (positions[split - 1] - positions[0]) / (split - 1),
        (positions[-1] - positions[split]) / (count - split - 1),
        positions[split] - positions[split - 1],
        model.vent_position,
        positions[split + 1] - (positions[split] + positions[-1]) / 2,
        0,
        *model.diameters,
        *model.key_positions,
        *model.key_diameters,
    ]

    lower = [0, FINGER_SPACING[0], FINGER_SPACING[0], 0, 0, -RIGHT_HAND_FREEDOM, 0] + [MIN_HOLE_DIAMETER] * count + [0, 0] + list(MIN_KEY_HOLE_DIAMETERS)
    upper = [np.inf, FINGER_SPACING[1], FINGER_SPACING[1], HAND_SPACING_MAX, np.inf, RIGHT_HAND_FREEDOM, LAST_HOLE_DROP] + [MAX_HOLE_DIAMETER] * count + [np.inf, np.inf] + list(MAX_KEY_HOLE_DIAMETERS)

    x0 = np.clip(x0, lower, upper)

    result = least_squares(residuals, x0, bounds=(lower, upper), diff_step=1e-3)

    apply(result.x)

    return result, targets, chromatic


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else acoustics.OBOE_PATH

    offset = reference_offset()

    model = acoustics.Model(acoustics.load_oboe(path))

    result, targets, chromatic = equalize(model, offset)

    print(f'Reference {REFERENCE_COMMIT}: D4 at {offset:+.1f} cents, taken as D4')
    print(result.message)
    print()
    print(f'VENT_HOLE_POSITION = {model.vent_position:.1f}')
    print(f'TONE_HOLE_POSITIONS = ({", ".join(f"{p:.1f}" for p in model.positions)})')
    print(f'TONE_HOLE_INNER_DIAMETERS = ({", ".join(f"{d:.1f}" for d in model.diameters)})')
    print(f'KEY_HOLE_POSITIONS = ({", ".join(f"{p:.1f}" for p in model.key_positions)})')
    print(f'KEY_HOLE_DIAMETERS = ({", ".join(f"{d:.1f}" for d in model.key_diameters)})')
    print(f'Outer diameters: {", ".join(f"{d:.1f}" for d in outer_diameters(model))}')
    print(f'Spacings: {", ".join(f"{b - a:.1f}" for a, b in zip(model.positions, model.positions[1:]))}')
    print()

    for (fingering, name), cents in zip(acoustics.SCALE, model.quick_cents(targets)):
        found = model.resonances(fingering)

        octave = f'{1200 * math.log2(found[1] / found[0]) - 1200:+.0f}' if len(found) > 1 else ''

        print(f'{fingering:<12}{name:<5}{cents:+6.1f} cents   octave {octave}')

    print()

    for name, fingering, cents in best_chromatic(model.quick_cents(chromatic)):
        print(f'{fingering:<12}{name:<5}{cents:+6.1f} cents')


if __name__ == '__main__':
    main()
