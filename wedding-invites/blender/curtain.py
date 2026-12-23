"""Two silk drapes that gather to the sides: frames 0..N-1, transparent"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
N = 22; frames = [int(x) for x in os.environ.get('FR', ','.join(map(str, range(N)))).split(',')]
def scene():
    reset(720, 1560, 28, True); ortho(10.8); world('#FFF6EA', .55); light('SUN', (-6, 5, 8), 3.0, col='#FFF6EC', angle=.25); light('SUN', (8, 1, 5), .7, col='#FFD9C4', angle=.5)
    return mat('silk', '#EFE3DC', .36, sheen=.5, coat=.12, bump=.05, bscale=30), mat('trim', '#D8A45C', .28, 1.)
def drape(sd, t, silk, trim):
    e = t * t * (3 - 2 * t); folds = 5.6
    def f(u, w):  # u down, w across from the centre edge outwards
        y = 12.2 - u * 24.6; tie = math.exp(-((u - .62) / .30) ** 2) * e; lag = max(0, min(1, (t * 1.35 - (1 - abs(u - .55)) * .35))); ee = lag * lag * (3 - 2 * lag)
        wd = 6.1 * (1 - ee * (.52 + .24 * tie)); x = 6.0 - (1 - w) * wd
        ph = w * folds * 6.283 + math.sin(u * 2.4 + w * 5) * 1.1 + e * math.sin(u * 5) * .5; amp = (.34 + .30 * ee) * (.55 + .45 * math.sin(w * 7 + 1) ** 2) * (.5 + .5 * min(1, u * 3))
        z = amp * (math.sin(ph) + .22 * math.sin(ph * 2.13 + u * 3) + .10 * math.sin(ph * 3.7 + u * 6)) + ee * .5 * w; x += .13 * math.cos(ph) * (1 + ee)
        return (x * sd, y, z)
    o = obj(grid(150, 260, f, silk, 'drape')); tube([Vector(f(i / 80, .004)) + Vector((0, 0, .03)) for i in range(81)], .05, trim)
for k in frames:
    silk, trim = scene(); t = k / (N - 1)
    for sd in (-1, 1): drape(sd, t, silk, trim)
    render(f'curtain_{k:02d}')
