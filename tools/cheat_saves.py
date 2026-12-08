#!/usr/bin/env python3
"""Writes port/source/cheatsaves.c, the Cheats tab's story points, from the playtest chain's saves.

  tools/cheat_saves.py [<dir with c01.sav .. c10.sav>]

The saves are the ones tests/playtest/run_chain.sh writes into the virtual SD's pt/ folder (default:
.lr3ds/savechain/Azahar/sdmc/3ds/sh23ds/pt, the SD of `SLOT=chain`). A save is the port's own state
(main.c SaveFile: flags, item counts, program state, the room and James' place), nothing from the
game's files, so the table can be committed. Each is kept as its non-zero bytes (offset, value),
which is all a save of the chain has: a few hundred bytes of flags and counts.

Run the chain again and this script when the save layout or the chain's scripts change.
"""
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEFAULT = os.path.join(ROOT, '.lr3ds', 'savechain', 'Azahar', 'sdmc', '3ds', 'sh23ds', 'pt')
OUT = os.path.join(ROOT, 'port', 'source', 'cheatsaves.c')

# (save, the menu's name for it, what the top screen says) in story order: each is where the chain's
# chapter script that loads it starts (tests/playtest/scripts/c*.pt)
POINTS = [
    ('c01', 'Forest Path', 'After the prologue, on the path down to the town.'),
    ('c02', 'Wood Side Gate', 'The town east done, at the apartments\' gate.'),
    ('c03a', 'Wood Side Apartments', 'Before the fire escape to Blue Creek.'),
    ('c04', 'Town West', 'After the stairwell, on the streets west of the apartments.'),
    ('c05', 'Brookhaven Hospital', 'At the hospital\'s front door.'),
    ('c06', 'Otherworld Hospital', 'After the roof, as the hospital changes.'),
    ('c07', 'Town Again', 'Out of the hospital, back on the streets.'),
    ('c08', 'Toluca Lake', 'After the labyrinth, rowing to the hotel.'),
    ('c09v', 'Lakeview Hotel', 'Inside the hotel, before the videotape.'),
    ('c09', 'After the Videotape', 'Room 312 seen, before the hotel changes.'),
    ('c10', 'The Last Door', 'The otherworld hotel, at the ending\'s door.'),
]


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    pairs, points = [], []
    size = None
    for name, label, what in POINTS:
        b = open(os.path.join(src, name + '.sav'), 'rb').read()
        magic, version = struct.unpack_from('<4sI', b, 0)
        if magic != b'SH3S' or version != 7:
            raise SystemExit('%s.sav: not a version 7 save' % name)
        size = size or len(b)
        if len(b) != size:
            raise SystemExit('%s.sav: %d bytes, the others %d' % (name, len(b), size))
        first = len(pairs)
        pairs += [(i, v) for i, v in enumerate(b) if v]
        points.append((label, what, first, len(pairs) - first))
    with open(OUT, 'w') as f:
        f.write('// Written by tools/cheat_saves.py from the playtest chain\'s saves: do not edit.\n')
        f.write('// The Cheats tab\'s story points (cheatsaves.h): each a version 7 save (main.c SaveFile) as its\n')
        f.write('// non-zero bytes. The port\'s own state, nothing from the game\'s files.\n')
        f.write('#include "cheatsaves.h"\n\n')
        f.write('const unsigned cheat_save_size = %d;\n\n' % size)
        f.write('static const CheatSaveByte BYTES[%d] = {\n' % len(pairs))
        for i in range(0, len(pairs), 8):
            f.write('\t' + ' '.join('{ %d, %d },' % p for p in pairs[i:i + 8]) + '\n')
        f.write('};\n\n')
        f.write('const CheatSave cheat_saves[%d] = {\n' % len(points))
        for label, what, first, n in points:
            f.write('\t{ "%s", "%s", BYTES + %d, %d },\n' % (label, what.replace('"', '\\"'), first, n))
        f.write('};\n')
        f.write('const int cheat_save_count = %d;\n' % len(points))
    print('%s: %d points, %d bytes set' % (OUT, len(points), len(pairs)))


main()
