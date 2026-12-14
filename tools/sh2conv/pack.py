#!/usr/bin/env python3
"""Builds the sh23ds SD card pack from your own Silent Hill 2 PC Director's Cut install.

  pack.py <Silent Hill 2 folder> [output dir, default ./pack] [--strip-extras]

This is the packer's step list. tools/make_pack.sh and the Docker image run it with the computer's
Python; the browser packer (site/packer/) runs the same file in Pyodide, one step at a time through
Packer, so both build the same pack. Each converter runs in this process, as `python3 <script>`
would run it (runpy).

Environment, as for make_pack.sh: FRESH=1 starts over instead of resuming at the step that stopped
(each finished step leaves a stamp in <out>/.steps until the end), HALF_MOVIES=1 adds the half-size
movies for the Old 3DS profile, and SH2EE / SH2EE_SKIP / SH2EE_DIR choose the Enhanced Edition files
(ee.py, EE_PACKS.md). --strip-extras (the Docker image) removes the inspection files that the 3DS
doesn't read: the png folders and the .json files, about 0.6 GB.
"""
import os
import runpy
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# seconds each step took in the browser engine (fast textures, one core): the browser packer's weights
STEP_SECONDS = {'rooms': 860, 'collision': 2, 'james': 3, 'characters': 36, 'events': 2, 'lighting': 1, 'fog': 1,
                'ui': 1, 'pics': 13, 'maps': 6, 'music': 60, 'movies': 360, 'halfmovies': 150, 'sound': 13,
                'demos': 530, 'stagemodels': 77, 'shadows': 1}

CHARACTERS = [
    ('nse', 'nse.mdl', 'nse.anm'), ('xoo', 'xoo.mdl', 'xoo.anm'), ('tyu', 'tyu.mdl', 'tyu.anm'),
    ('red', 'red.mdl', 'red.anm'), ('mar', 'lll_mar.mdl', 'lll_mar.anm'), ('pap', 'pap.mdl', 'pap.anm'),
    ('oni', 'oni.mdl', 'oni.anm'), ('bos', 'bos.mdl', 'bos.anm'), ('arm', 'arm.mdl', 'arm.anm'),
    ('ike', 'ike.mdl', 'ike.anm'), ('edi', 'lll_edi.mdl', 'lll_edi.anm'),
    ('wp', 'wp_handgun.mdl'), ('wp', 'wp_shotgun.mdl'), ('wp', 'wp_riflgun.mdl'), ('wp', 'wp_pipe.mdl'),
    ('wp', 'wp_nata.mdl'), ('wp', 'wp_csaw.mdl'), ('wp', 'wp_sp.mdl'),
]
JAMES_ANIMS = ['jms_basic1.anm', 'jms_wpkaku.anm', 'jms_wpnone.anm', 'jms_wphand.anm', 'jms_wpshot.anm',
               'jms_wprifl.anm', 'jms_wppipe.anm', 'jms_wpnata.anm', 'jms_wpcsaw.anm', 'jms_wpsp.anm']


def is_extra(rel):
    """Files the 3DS doesn't read: the png folders and the .json files (kept for inspection)."""
    parts = rel.replace(os.sep, '/').split('/')
    return 'png' in parts[:-1] or rel.endswith('.json')


LIST = 'files.txt'
# pack.txt's format (Packer.finish): 2 is the first stamped pack (the item icons and menu models)
PACK_FORMAT = 2


def write_list(out):
    """files.txt: every file of the pack the 3DS reads, one per line. Written last, so a card with it
    had a finished pack copied (or partly copied) to it; when files are missing, sh23ds names them
    from this list (port/source/nodata.c). The browser packer writes the same (site/packer/writer.js)."""
    rels = []
    for dirpath, dirnames, filenames in os.walk(out):
        dirnames[:] = [d for d in dirnames if d != '.steps']
        for fn in filenames:
            rel = os.path.relpath(os.path.join(dirpath, fn), out).replace(os.sep, '/')
            if rel != LIST and not is_extra(rel):
                rels.append(rel)
    with open(os.path.join(out, LIST), 'w', newline='\n') as f:
        f.write('# sh23ds: every file of this pack. sh23ds names the ones an SD card is missing.\n')
        f.write(''.join(r + '\n' for r in sorted(rels)))
    return len(rels)


class Packer:
    def __init__(self, game, out, half=None):
        # absolute, so the links of the characters step point at the game from anywhere
        self.game = os.path.abspath(game)
        self.out = os.path.abspath(out)
        self.data = os.path.join(self.game, 'data')
        self.exe = os.path.join(self.game, 'sh2pc.exe')
        self.exe_found = False      # check() or begin() picked the Director's Cut exe to read
        self.half = os.environ.get('HALF_MOVIES', '0') == '1' if half is None else half

    # ------------------------------------------------------------------ helpers
    def runs(self, *calls, what=None):
        """Runs (weight, script, args...) calls in order; the weights split the step's progress bar,
        and what names the calls for its count ('models')."""
        import host
        for k, ((lo, hi), call) in enumerate(zip(host.parts([c[0] for c in calls]), calls)):
            if what:
                host.progress(lo, k, len(calls), what)
            with host.part(lo, hi):
                self.run(*call[1:])
        if what:
            host.progress(1.0, len(calls), len(calls), what)

    def run(self, script, *args):
        """Runs tools/sh2conv/<script> with these arguments, as its own command line would."""
        path = os.path.join(HERE, script)
        argv = sys.argv
        sys.argv = [path] + [str(a) for a in args]
        try:
            runpy.run_path(path, run_name='__main__')
        except SystemExit as e:
            if e.code not in (None, 0):
                raise RuntimeError('%s %s failed: %s' % (script, ' '.join(map(str, args)), e.code))
        finally:
            sys.argv = argv

    def problem(self):
        """Why this game folder can't be packed, as a message for the player, or None. Prints what it
        found (gameversion.py: which release the exe is, how the data folder compares with the
        Director's Cut's) and picks the exe to read, which can be a sh2pc.bak next to a replaced one."""
        import gameversion
        if not os.path.isfile(self.exe) or not os.path.isdir(self.data):
            return 'The game folder must hold sh2pc.exe and the data folder.'
        exe, notes, problem = gameversion.check(self.game)
        for n in notes:
            print(n, flush=True)
        if exe:
            self.exe, self.exe_found = exe, True
        return problem

    def check(self):
        """The game folder holds the Director's Cut exe and its data folder."""
        problem = self.problem()
        if problem:
            raise RuntimeError(problem)

    def begin(self, report=True):
        if not self.exe_found:
            # the browser's other workers don't run check(): they find the same exe here
            import gameversion
            self.exe = gameversion.check_exe(self.game)[0] or self.exe
            self.exe_found = True
        os.makedirs(self.out, exist_ok=True)
        if report:      # the browser's other workers leave the report to the first
            import ee
            ee.report(self.data)
        os.environ['SH2EE_LOG'] = os.path.join(self.out, 'ee_used.txt')

    def steps(self):
        """(id, title, function) in order."""
        s = [
            ('rooms', 'rooms (geometry, textures)', self.step_rooms),
            ('collision', 'collision', self.step_collision),
            ('james', 'James', self.step_james),
            ('characters', "enemies and weapons (Lying Figure, Mannequin, James' weapons and their moves)",
             self.step_characters),
            ('events', 'stage events and messages', self.step_events),
            ('lighting', 'room lighting and fog (DrawEnvData records in the exe)', self.step_lighting),
            ('fog', 'fog particle layer (.fcl areas, fog texture)', self.step_fog),
            ('ui', 'title art', self.step_ui),
            ('pics', 'stills for the stage programs (data/pic)', self.step_pics),
            ('maps', 'maps and memos', self.step_maps),
            ('music', 'music', self.step_music),
            ('movies', 'movies (MPEG-1 + MP2 for movie.c; needs ffmpeg)', self.step_movies),
        ]
        if self.half:
            s.append(('halfmovies', 'half-size movies for the Old 3DS (needs ffmpeg)', self.step_halfmovies))
        s += [
            ('sound', 'sound effects, footstep materials, per-stage BGM tables', self.step_sound),
            ('demos', 'cutscenes (scripts, motions, the characters they need, voices from voice.afs)',
             self.step_demos),
            ('stagemodels', 'stage-placed models (cars, furniture, props, puzzle objects)', self.step_stagemodels),
            ('shadows', 'character shadow models (.kg1 next to the S3C files) and per-area room indexes',
             self.step_shadows),
        ]
        return s

    def tasks(self):
        """The steps as tasks for the browser packer, which runs them in several workers at once.

        Each task is a dict: id, step (the step it belongs to, for the progress list), lane ('main':
        in one worker, in this order, since these steps read each other's files; 'any': any worker,
        as soon as one is free), weight (relative time, to pick the longest first and to fill the
        bars), ffmpeg (needs ffmpeg.wasm), after (tasks that must be done first, '*' as a suffix
        matches all with that prefix) and needs (pack files, as globs, that other workers made and
        this task reads: the browser copies them in first). Every worker that converted rooms also
        runs 'areaindex' at the end, over its own areas. The tasks write what the steps write."""
        t = []
        for sid in ('james', 'characters', 'events', 'fog', 'ui', 'pics', 'maps', 'music', 'sound', 'demos',
                    'stagemodels'):
            t.append({'id': sid, 'step': sid, 'lane': 'main', 'weight': STEP_SECONDS.get(sid, 5),
                      'ffmpeg': sid in ('ui', 'music', 'sound', 'demos')})
        t.append({'id': 'shadows', 'step': 'shadows', 'lane': 'main', 'weight': 1})
        for bg in ('bg', 'bg2'):
            for area in sorted(os.listdir(os.path.join(self.data, bg))):
                d = os.path.join(self.data, bg, area)
                if os.path.isdir(d):
                    maps = sum(f.lower().endswith('.map') for f in os.listdir(d))
                    t.append({'id': 'rooms:%s:%s' % (bg, area), 'step': 'rooms', 'lane': 'any', 'weight': 2 * maps + 1})
        movies = self.movie_scale()
        t.append({'id': 'movies', 'step': 'movies', 'lane': 'any', 'weight': STEP_SECONDS['movies'] * movies,
                  'ffmpeg': True})
        if self.half:
            t.append({'id': 'halfmovies', 'step': 'halfmovies', 'lane': 'any',
                      'weight': STEP_SECONDS['halfmovies'] * movies, 'ffmpeg': True})
        t.append({'id': 'lighting', 'step': 'lighting', 'lane': 'main', 'weight': 1, 'after': ['rooms:*'],
                  'needs': ['bg/*/rooms.txt']})
        return t

    def movie_scale(self):
        """How much longer than the originals the movies take to convert, by their sources' size: the
        Enhanced Edition's are 1920x1080 or 1920x1230 (EE_PACKS.md), several times the work, which the
        progress bar should know about rather than sit near the end for the last hour."""
        import ee
        src = os.path.join(self.data, 'movie')
        orig = used = 0
        for fn in os.listdir(src) if os.path.isdir(src) else ():
            if fn.lower().endswith('.bik'):
                p = os.path.join(src, fn)
                orig += os.path.getsize(p)
                used += os.path.getsize(ee.file(p, note=False))
        return max(1.0, used / orig) if orig else 1.0

    def run_task(self, tid):
        """Runs one task of tasks(), or 'areaindex'."""
        import host
        host.reset()
        if tid.startswith('rooms:'):
            _, bg, area = tid.split(':')
            # the rooms step for one area: geometry and textures, then collision
            self.runs((20, 'convert.py', self.data, self.out, '--areas', area, '--bg', bg),
                      (1, 'collision.py', self.data, self.out, '--areas', area, '--bg', bg))
        elif tid == 'areaindex':
            self.run('areaindex.py', self.out)
        elif tid == 'shadows':
            self.run('shadows.py', self.data, self.out)
        else:
            dict((i, fn) for i, _, fn in self.steps())[tid]()
        host.progress(1.0)

    def run_step(self, sid):
        """Runs one step by id (the browser packer goes step by step)."""
        import host
        for i, _, fn in self.steps():
            if i == sid:
                host.reset()
                fn()
                host.progress(1.0)
                return
        raise KeyError(sid)

    def finish(self):
        # pack.txt: the format of what the converters wrote, which sh23ds compares with the format it
        # reads (port/source/nodata.c, PACK_FORMAT_NEEDED) and asks for a new pack when it is older.
        # Raise PACK_FORMAT whenever a converter changes what the app needs.
        with open(os.path.join(self.out, 'pack.txt'), 'w') as f:
            f.write('format %d\n' % PACK_FORMAT)
        log = os.path.join(self.out, 'ee_used.txt')
        if os.path.exists(log) and os.path.getsize(log):
            lines = sorted(set(open(log).read().splitlines()))
            with open(log, 'w') as f:
                f.write('\n'.join(lines) + '\n')
            print('Enhanced Edition files used: %d (see %s)' % (len(lines), log))

    # ------------------------------------------------------------------ the steps
    def step_rooms(self):
        self.runs((16, 'convert.py', self.data, self.out),
                  (1, 'convert.py', self.data, self.out, '--bg', 'bg2'))

    def step_collision(self):
        self.runs((16, 'collision.py', self.data, self.out),
                  (1, 'collision.py', self.data, self.out, '--bg', 'bg2'))

    def step_james(self):
        self.run('chr.py', self.data, self.out, 'jms', 'hll_jms.mdl', 'jms_basic1.anm')
        # animation clips inside jms_basic1 (frame ranges, loop flag)
        with open(os.path.join(self.out, 'chr', 'jms', 'clips.txt'), 'w') as f:
            f.write('idle 0 50 1\nwalk 51 91 1\nrun 92 170 1\n')

    def step_characters(self):
        import host
        d, o = self.data, self.out
        with host.part(0.0, 0.88):
            self.characters_main(d, o)
        with host.part(0.88, 1.0):
            self.characters_maria(d, o)

    def characters_main(self, d, o):
        self.runs((3, 'chr.py', d, o, 'jms', 'hll_jms.mdl', *JAMES_ANIMS),
                  (1, 'chr.py', d, o, 'scu', 'scu.mdl', 'scu.anm'),
                  (1, 'chr.py', d, o, 'mkn', 'mkn.mdl', 'mkn.anm'),
                  (1, 'chr.py', d, o, 'wp', 'wp_kakuzai.mdl'),
                  *[(1, 'chr.py', d, o) + c for c in CHARACTERS],
                  # Mary's moths (camera-facing quads with the PC's wing-beat texture), creeper nests
                  (1, 'moths.py', d, o),
                  (1, 'chr.py', d, o, 'item', 'ty2.mdl'),
                  (1, 'chr.py', d, o, 'item', 'ty3.mdl'), what='models')

    def characters_maria(self, d, o):
        # Maria as the Born From a Wish player: her models live in data/chr2, which chr.py reads
        # through a folder of links laid out as chr/xmar
        x = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(x, 'chr', 'xmar'))
            for f in ('lxx_mar.mdl', 'xmar_wpnone.anm', 'xmar_wpcolt.anm', 'xmar_wpknif.anm'):
                os.symlink(os.path.join(d, 'chr2', 'mar', f), os.path.join(x, 'chr', 'xmar', f))
            for f in ('wp_colt.mdl', 'wp_chinanife.mdl'):
                os.symlink(os.path.join(d, 'chr2', 'wp', f), os.path.join(x, 'chr', 'xmar', f))
            self.run('chr.py', x, o, 'xmar', 'lxx_mar.mdl', 'xmar_wpnone.anm', 'xmar_wpcolt.anm', 'xmar_wpknif.anm')
            self.run('chr.py', x, o, 'xmar', 'wp_colt.mdl')
            self.run('chr.py', x, o, 'xmar', 'wp_chinanife.mdl')
        finally:
            shutil.rmtree(x, ignore_errors=True)

    def step_events(self):
        self.run('events.py', '--exe', self.exe, '--data', self.data, '--out', os.path.join(self.out, 'events'))
        self.run('events_pack.py', self.data, self.out)
        self.run('enemies_pack.py', self.out)
        self.run('stagewalls.py', '--exe', self.exe, '--out', os.path.join(self.out, 'events'))

    def step_lighting(self):
        self.run('lighting.py', '--exe', self.exe, '--pack', self.out)

    def step_fog(self):
        self.run('fog.py', self.data, self.out, self.exe)

    def step_ui(self):
        self.run('ui.py', '--exe', self.exe, self.data, self.out)

    def step_pics(self):
        self.run('pics.py', self.data, self.out, '--exe', self.exe)

    def step_maps(self):
        self.run('maps.py', self.data, self.out, '--exe', self.exe)

    def step_music(self):
        # the BGM (the Audio Enhancement Pack's when there) and its loudness for the port's levels;
        # voice/ is left out: the cutscene voices are taken from voice.afs by the demos step and the
        # effects in it by the sound step
        adx = os.path.join(self.out, 'sound', 'adx')
        self.runs((1, 'ee.py', 'copytree', self.data, 'sound/adx', adx, 'voice'),
                  (20, 'levels.py', adx, '--from', os.path.join(self.data, 'sound', 'adx'), '--skip', 'voice',
                   '*.adx', '*.aix'))

    def step_movies(self):
        self.runs((40, 'movies.py', '--data', self.data, '--out', self.out),
                  (1, 'levels.py', os.path.join(self.out, 'movie'), '--each', '--skip', 'half', '*.mpg'))

    def step_halfmovies(self):
        # a half-size set in movie/half/ (about 75 MB more) that the Old 3DS profile plays (port/OLD3DS.md)
        self.run('movies.py', '--data', self.data, '--out', self.out, '--half')

    def step_sound(self):
        self.run('sound.py', '--data', self.data, '--exe', self.exe, '--out', os.path.join(self.out, 'sound'))

    def step_demos(self):
        # then the motions the stage code sets by id outside any scene (Maria lying in the day room in S3)
        self.runs((20, 'demos.py', '--data', self.data, '--exe', self.exe, '--out', self.out),
                  (1, 'motion.py', '--data', self.data, '--exe', self.exe, '--out', self.out),
                  (1, 'levels.py', os.path.join(self.out, 'sound', 'voice'), '*.adx'))

    def step_stagemodels(self):
        self.run('stagemodels.py', '--data', self.data, '--exe', self.exe, '--out', self.out,
                 '--events', os.path.join(self.out, 'events', 'events.json'))

    def step_shadows(self):
        self.run('shadows.py', self.data, self.out)
        self.run('areaindex.py', self.out)


def trace(path, out):
    """SH2PACK_TRACE=<file>: logs every file of the pack each step opens (step, r or w, path), which
    shows what later steps read back (the browser packer keeps those in memory)."""
    out = os.path.abspath(out) + os.sep
    log = open(path, 'w', buffering=1)
    state = {'step': ''}

    def hook(event, args):
        if event == 'open' and isinstance(args[0], str):
            p = os.path.abspath(args[0])
            if p.startswith(out):
                mode = str(args[1] or '') if args[1] is not None else ('w' if args[2] & 3 else 'r')
                log.write('%s\t%s\t%s\n' % (state['step'], 'w' if set(mode) & set('wax+') else 'r', p[len(out):]))
        elif event in ('os.rename', 'os.replace') and isinstance(args[1], str):
            p = os.path.abspath(args[1])
            if p.startswith(out):
                log.write('%s\tw\t%s\n' % (state['step'], p[len(out):]))
    sys.addaudithook(hook)
    return state


def strip_extras(out):
    for dirpath, dirnames, filenames in os.walk(out, topdown=True):
        if 'png' in dirnames:
            shutil.rmtree(os.path.join(dirpath, 'png'))
            dirnames.remove('png')
        for fn in filenames:
            if fn.endswith('.json'):
                os.remove(os.path.join(dirpath, fn))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    game = args[0]
    out = args[1] if len(args) > 1 else os.path.join(HERE, '..', '..', 'pack')
    p = Packer(game, out)
    try:
        p.check()
    except RuntimeError as e:
        sys.exit(str(e))
    p.begin()
    # Each step leaves a stamp in <out>/.steps when it finishes, so running the same command again
    # after a failure picks up at the step that stopped. FRESH=1 starts over.
    stamps = os.path.join(out, '.steps')
    if os.environ.get('FRESH', '0') == '1':
        shutil.rmtree(stamps, ignore_errors=True)
    os.makedirs(stamps, exist_ok=True)
    traced = trace(os.environ['SH2PACK_TRACE'], out) if os.environ.get('SH2PACK_TRACE') else {}
    for sid, title, fn in p.steps():
        if os.path.exists(os.path.join(stamps, sid)):
            print('== %s (already done, skipped)' % title, flush=True)
            continue
        print('== %s' % title, flush=True)
        traced['step'] = sid
        t0 = time.time()
        fn()
        open(os.path.join(stamps, sid), 'w').close()
        print('   %.0f s' % (time.time() - t0), flush=True)
    shutil.rmtree(stamps, ignore_errors=True)
    p.finish()
    if '--strip-extras' in sys.argv:
        strip_extras(out)
    print('%s: %d files' % (LIST, write_list(out)))
    print('done: %s' % out)


if __name__ == '__main__':
    main()
