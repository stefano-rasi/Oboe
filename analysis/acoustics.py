import math
import sys

from pathlib import Path

import numpy as np

OBOE_PATH = Path(__file__).resolve().parent.parent / 'oboe.py'

TEMPERATURE = 25
REFERENCE_PITCH = 440

SLICE_LENGTH = 5

APEX_MIN_RADIUS = 0.5

HOLE_RADIATION_FACTOR = 0.7

SEARCH_STEP_CENTS = 2
SEARCH_SEMITONES = 3

QUICK_STEP_CENTS = 5
QUICK_RANGE_CENTS = 200
QUICK_REFINE_CENTS = 1

CLOSED, OPEN, HALF = 0, 1, 2

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

SCALE = [
    ('xxx xxx xo', 'D4'),
    ('xxx xxx xx', 'C4'),
    ('xxx xxx oo', 'D#4'),
    ('xxx xxo xo', 'E4'),
    ('xxx xhx xo', 'F4'),
    ('xxx xoo xo', 'F#4'),
    ('xxx ooo xo', 'G4'),
    ('xxh xxx xo', 'G#4'),
    ('xxo ooo xo', 'A4'),
    ('xoo ooo xo', 'B4'),
    ('ooo ooo xo', 'C#5'),
]

CHROMATIC = [
    ('A#4', ['xox xxx xo', 'xox xxo xo', 'xox xoo xo', 'xox oxx xo']),
    ('C5', ['oxx xxx xo', 'oxx xxo xo', 'oxx ooo xo', 'oxo xxx xo']),
]

SPEED_OF_SOUND = 331.45 * math.sqrt(1 + TEMPERATURE / 273.15)
AIR_DENSITY = 1.2929 * 273.15 / (273.15 + TEMPERATURE)


def load_oboe(path=OBOE_PATH, source=None):
    source = source if source is not None else Path(path).read_text(encoding='utf-8')
    namespace = {'__file__': str(path), '__name__': 'oboe'}
    exec(compile(source, str(path), 'exec'), namespace)

    return namespace['Oboe']()


def wavenumber(frequency, radius):
    root = np.sqrt(frequency)

    return 2 * np.pi * frequency / SPEED_OF_SOUND * (1 + 1.65e-3 / (radius * root)) - 2.95e-5j * root / radius


def impedance(radius):
    return AIR_DENSITY * SPEED_OF_SOUND / (math.pi * radius**2)


def cylinder(load, frequency, radius, length):
    k = wavenumber(frequency, radius)
    zc = impedance(radius)

    cos, sin = np.cos(k * length), np.sin(k * length)

    return zc * (load * cos + 1j * zc * sin) / (zc * cos + 1j * load * sin)


def open_end(frequency, radius):
    k = 2 * np.pi * frequency / SPEED_OF_SOUND

    return impedance(radius) * (0.25 * (k * radius)**2 + 1j * 0.6133 * k * radius)


def inner_correction(hole_radius, bore_radius):
    d = hole_radius / bore_radius

    return hole_radius * (0.822 - 0.095*d - 1.566*d**2 + 2.138*d**3 - 1.640*d**4 + 0.502*d**5)


def shunt(frequency, bore_radius, hole_radius, outer_radius, chimney, collar, is_open, top_radius=None):
    k = wavenumber(frequency, hole_radius)
    zh = impedance(hole_radius)

    inner = inner_correction(hole_radius, bore_radius)

    ratio = hole_radius / outer_radius

    if is_open:
        top = outer_radius if top_radius is None else top_radius

        top_ratio = hole_radius / top

        length = (chimney - collar) * ratio + collar * top_ratio**2 + inner + HOLE_RADIATION_FACTOR * top * top_ratio**2

        return 1j * zh * np.tan(k * length) + zh * (k.real * top)**2 / 4 * top_ratio**2

    length = (chimney - collar) * (1 + 1/ratio + 1/ratio**2) / 3 + collar / ratio**2

    return -1j * zh / np.tan(k * length) + 1j * zh * k * inner


def segment_area(radius, distance):
    return radius**2 * math.acos(distance / radius) - distance * math.sqrt(radius**2 - distance**2)


def note_frequency(name):
    note, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + NOTE_NAMES.index(note)

    return REFERENCE_PITCH * 2 ** ((midi - 69) / 12)


def note(frequency):
    midi = 69 + 12 * math.log2(frequency / REFERENCE_PITCH)
    nearest = round(midi)

    return f'{NOTE_NAMES[nearest % 12]}{nearest // 12 - 1}', round((midi - nearest) * 100)


def states(fingering):
    return [{'x': CLOSED, 'o': OPEN, 'h': HALF}[c] for c in fingering.replace(' ', '')]


class Model:
    def __init__(self, oboe):
        self.oboe = oboe

        self.positions = list(oboe.TONE_HOLE_POSITIONS)

        cone = getattr(oboe, 'cone_radius', oboe.bore_radius)

        if hasattr(oboe, 'TONE_HOLE_INNER_DIAMETERS'):
            self.diameters = list(oboe.TONE_HOLE_INNER_DIAMETERS)
        elif hasattr(oboe, 'TONE_HOLE_DIAMETERS'):
            self.diameters = list(oboe.TONE_HOLE_DIAMETERS)
        else:
            self.diameters = [2 * cone(oboe.z(position)) * oboe.TONE_HOLE_BORE_RATIO for position in self.positions]

        self.outer_ratio = getattr(oboe, 'TONE_HOLE_OUTER_RATIO', None)

        self.vent_position = getattr(oboe, 'VENT_HOLE_POSITION', None)

        self.split_holes = getattr(oboe, 'SPLIT_HOLES', ())

        self.key_positions = list(getattr(oboe, 'KEY_HOLE_POSITIONS', ()))

        self.key_diameters = list(getattr(oboe, 'KEY_HOLE_DIAMETERS', ()))

        self.top_radius = oboe.bore_radius(oboe.BODY_LENGTH)

        self.apex_length = self.top_radius / (oboe.bore_taper / 2)

    def outer_diameter(self, z, diameter):
        if self.outer_ratio is None:
            return diameter

        return self.outer_ratio * 2 * self.oboe.cone_radius(z)

    def hole(self, z, diameter):
        oboe = self.oboe

        outer = self.outer_diameter(z, diameter)

        chimney = getattr(oboe, 'tube_radius', oboe.outer_radius)(z) - oboe.bore_radius(z)

        collar = oboe.hole_collar(z, outer) if hasattr(oboe, 'hole_collar') else 0

        return diameter / 2, outer / 2, chimney, collar

    def split_tops(self, outer_radius, collar):
        half = segment_area(outer_radius, self.oboe.SPLIT_BRIDGE_WIDTH / 2)

        full = 2 * half

        return max(collar, self.oboe.SPLIT_BRIDGE_DEPTH), math.sqrt(full / math.pi), math.sqrt(half / math.pi)

    def holes(self):
        oboe = self.oboe

        holes = []

        for index, (position, diameter) in enumerate(zip(self.positions, self.diameters)):
            z = oboe.z(position)

            holes.append((z, index, *self.hole(z, diameter), 0))

        for index, (position, diameter) in enumerate(zip(self.key_positions, self.key_diameters), len(self.positions)):
            z = oboe.z(position)

            chimney = oboe.outer_radius(z) - oboe.bore_radius(z) + oboe.PAD_SEAT_HEIGHT

            holes.append((z, index, diameter / 2, diameter / 2, chimney, 0, oboe.PAD_PLUG_LENGTH))

        if self.vent_position is not None:
            z = oboe.z(self.vent_position)

            radius = oboe.VENT_HOLE_DIAMETER / 2 * math.sqrt(2)

            chimney = oboe.outer_radius(z) - oboe.bore_radius(z)

            holes.append((z, None, radius, radius, chimney, 0, 0))

        return sorted(holes, key=lambda hole: hole[0])

    def input_impedance(self, frequencies, fingerings):
        oboe = self.oboe

        frequencies = np.asarray(frequencies, dtype=float)

        fingering_states = np.array([states(fingering) for fingering in fingerings])

        load = open_end(frequencies, oboe.bore_radius(0) / 1000)

        bottom = 0

        for z, index, radius, outer, chimney, collar, plug in self.holes() + [(oboe.BODY_LENGTH, None, None, None, None, None, None)]:
            count = max(1, math.ceil((z - bottom) / SLICE_LENGTH))
            step = (z - bottom) / count

            for i in range(count):
                load = cylinder(load, frequencies, oboe.bore_radius(bottom + (i + 0.5) * step) / 1000, step / 1000)

            if radius is not None:
                bore = oboe.bore_radius(z) / 1000

                args = (frequencies, bore, radius / 1000, outer / 1000, chimney / 1000, collar / 1000)

                if index is None:
                    hole = shunt(*args, True)
                else:
                    closed = shunt(frequencies, bore, radius / 1000, outer / 1000, (chimney - plug) / 1000, collar / 1000, False)

                    if index + 1 in self.split_holes:
                        collar_top, full, half = self.split_tops(outer, collar)

                        split = (frequencies, bore, radius / 1000, outer / 1000, chimney / 1000, collar_top / 1000)

                        options = [closed, shunt(*split, True, full / 1000), shunt(*split, True, half / 1000)]
                    else:
                        options = [closed, shunt(*args, True), closed]

                    hole = np.choose(fingering_states[:, index][:, None], options)

                k = wavenumber(frequencies, radius / 1000)

                series = -0.28 * radius / 1000 * (radius / oboe.bore_radius(z))**2

                load = 1j * impedance(radius / 1000) * k * series + hole * load / (hole + load)

            bottom = z

        if hasattr(oboe, 'MOUTHPIECE_VOLUME'):
            chamber = oboe.MOUTHPIECE_CHAMBER_LENGTH

            return cylinder(load, frequencies, math.sqrt(oboe.MOUTHPIECE_VOLUME / chamber / math.pi) / 1000, chamber / 1000)

        count = math.ceil(self.apex_length / SLICE_LENGTH)
        step = self.apex_length / count

        for i in range(count):
            radius = max(self.top_radius * (1 - (i + 0.5) / count), APEX_MIN_RADIUS)

            load = cylinder(load, frequencies, radius / 1000, step / 1000)

        return load

    def log_magnitudes(self, frequencies, fingerings):
        return np.log(np.abs(self.input_impedance(frequencies, fingerings)))

    def peaks(self, grids, magnitudes, step_cents):
        found = []

        for frequencies, row in zip(grids, magnitudes):
            best = int(np.argmax(row[1:-1])) + 1

            a, b, c = row[best - 1:best + 2]

            found.append(frequencies[best] * 2 ** (0.5 * (a - c) / (a - 2*b + c) * step_cents / 1200))

        return found

    def resonances_near(self, requests):
        steps = SEARCH_SEMITONES * 100 // SEARCH_STEP_CENTS

        grids = np.array([target * 2 ** (np.arange(-steps, steps + 1) * SEARCH_STEP_CENTS / 1200) for _, target in requests])

        return self.peaks(grids, self.log_magnitudes(grids, [fingering for fingering, _ in requests]), SEARCH_STEP_CENTS)

    def quick_cents(self, requests):
        steps = QUICK_RANGE_CENTS // QUICK_STEP_CENTS

        fingerings = [fingering for fingering, _ in requests]

        grids = np.array([target * 2 ** (np.arange(-steps, steps + 1) * QUICK_STEP_CENTS / 1200) for _, target in requests])

        rough = self.peaks(grids, self.log_magnitudes(grids, fingerings), QUICK_STEP_CENTS)

        fine = np.array([frequency * 2 ** (np.array([-1, 0, 1]) * QUICK_REFINE_CENTS / 1200) for frequency in rough])

        found = self.peaks(fine, self.log_magnitudes(fine, fingerings), QUICK_REFINE_CENTS)

        return [1200 * math.log2(frequency / target) for frequency, (_, target) in zip(found, requests)]

    def resonances(self, fingering, low=200, high=2500, count=3):
        frequencies = np.arange(low, high, 1.0)

        magnitudes = self.log_magnitudes(frequencies[None, :], [fingering])[0]

        found = []

        for i in range(1, len(frequencies) - 1):
            a, b, c = magnitudes[i - 1:i + 2]

            if b > a and b > c:
                found.append(frequencies[i] + 0.5 * (a - c) / (a - 2*b + c))

                if len(found) == count:
                    break

        return found


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else OBOE_PATH

    model = Model(load_oboe(path))

    print(f'Reference A4 = {REFERENCE_PITCH} Hz, {TEMPERATURE} C')
    print()
    print(f'{"Fingering":<12}{"1st":>12}{"2nd":>12}{"3rd":>12}{"Octave":>10}')

    for fingering, _ in SCALE:
        found = model.resonances(fingering)

        columns = ''.join(f'{"%s %+d" % note(frequency):>12}' for frequency in found)

        octave = f'{1200 * math.log2(found[1] / found[0]) - 1200:+.0f}' if len(found) > 1 else ''

        print(f'{fingering:<12}{columns}{octave:>10}')


if __name__ == '__main__':
    main()
