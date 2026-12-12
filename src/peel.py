"""Paint the apple in cylindrical UV space. No photographic textures required."""

import numpy as np, cv2
from scipy.interpolate import CubicSpline

cv2.setNumThreads(5)
P = np.array(
    [
        [0, 0.144],
        [0.085, 0.098],
        [0.21, 0.035],
        [0.34, 0.016],
        [0.532, 0.058],
        [0.686, 0.166],
        [0.817, 0.345],
        [0.944, 0.607],
        [0.994, 0.866],
        [0.986, 1.12],
        [0.90, 1.358],
        [0.744, 1.551],
        [0.54, 1.668],
        [0.405, 1.685],
        [0.27, 1.644],
        [0.16, 1.558],
        [0.093, 1.46],
        [0.045, 1.417],
        [0, 1.415],
    ]
)
d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
d /= d[-1]
curve = CubicSpline(d, P, bc_type=((1, [3.2, 0]), (1, [-3.2, 0])))
np.savetxt("profile", curve(np.linspace(0, 1, 193)))
np.random.seed(32)
W, H = 5120, 2880
u = (np.arange(W, dtype="f") + 0.5)[None, :] / W
v = (np.arange(H, dtype="f") + 0.5)[:, None] / H
r, z = curve(v[:, 0]).astype("f").T
r = r[:, None]
z = z[:, None]


def noise(X, Y=None, x=None, y=None):
    Y = Y or round(X * 0.56)
    p = np.random.randn(Y, X).astype("f")
    if x is None:
        x = np.broadcast_to(u, (H, W))
    return cv2.remap(
        p,
        x * X,
        np.broadcast_to((v if y is None else y) * Y, (H, W)),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_WRAP,
    )


def sat(x):
    return np.clip(x, 0, 1)


def save(name, a):
    cv2.imwrite(
        name + ".png",
        np.clip(a, 0, 255).astype("uint8"),
        [cv2.IMWRITE_PNG_COMPRESSION, 2],
    )


def gauss(x):
    return np.exp(-x * x)


def smooth(x):
    x = sat(x)
    return x * x * (3 - 2 * x)


a = (u - 0.5) * 6.2831853
N = noise(23, 12)
M = noise(127)
fleck = noise(452)
micro = noise(2160)
warp = (
    u
    + 0.0033 * noise(8, 4)
    + 0.0013 * noise(19, 12)
    + 0.00051 * noise(65, 35)
    + 0.00017 * noise(157, 99)
)
blotch = noise(7, 5, warp)
thin = (
    0.41 * noise(163, 11, warp)
    + 0.25 * noise(380, 22, warp)
    + 0.22 * noise(638, 39, warp)
    + 0.14 * noise(1072, 76, warp)
)
stripe = 0.51 * noise(64, 6, warp) + thin
spot = 0.88 * gauss((a + 1.05) / 0.53) * gauss((v - 0.48) / 0.265) + 0.55 * gauss(
    (a - 2.2) / 0.58
) * gauss((v - 0.53) / 0.19)
# Broken streaks of pigment over a mottled ground
cloud = noise(39, 20) + 0.51 * noise(88, 46) + 0.38 * noise(217, 114)
coverage = (
    0.595
    + 0.085 * np.cos(a - 0.48)
    + 0.081 * blotch
    + 0.059 * N
    + 0.046 * M
    + 0.038 * fleck
    + 0.036 * micro
    + 0.173 * stripe
    - 0.225 * spot
    + 0.038 * cloud
)
coverage -= 1.16 * gauss(r / (0.383 + 0.022 * N + 0.018 * blotch + 0.037 * stripe))
deep = smooth((coverage - 0.42) * 1.47)
base = smooth((coverage + 0.123) * 1.63)
grain = 4.8 * fleck + 3.5 * M + 3.3 * micro + 2 * N + noise(W) * 3.4
red = (
    210
    - 37 * base
    - 51 * deep
    + 6 * cloud
    + grain
    + 3.7 * blotch
    + 6.6 * thin
    - 22 * gauss(r / 0.30)
)
green = 169 - 136 * base - 14 * deep + 3.1 * cloud + grain * 0.77 + 6 * stripe
blue = 64 - 34 * base - 14 * deep + 2.3 * cloud + grain * 0.52 + 3 * blotch
rus = smooth(
    (
        0.232
        - r
        + 0.033 * N
        + 0.022 * M
        + 0.035 * fleck
        + 0.024 * micro
        + 0.022 * noise(49, 4, warp)
        + 0.042 * stripe
    )
    * 27
)
for im, col in zip([red, green, blue], [142, 86, 39]):
    im += (col + grain * 2.45 - im) * rus
del warp, coverage, base, spot, thin
speck = np.zeros((H, W), "f")
pit = speck.copy()
mark = speck.copy()
for i in range(11300):
    y = np.random.randint(H)
    x = np.random.randint(W)
    if np.random.rand() > r[y, 0] * (0.78 + 0.23 * N[y, x] + 0.14 * cloud[y, x]):
        continue
    size = min(7.8, np.random.lognormal(0.54, 0.60))
    val = np.random.uniform(0.22, 0.94)
    c = (x, y)
    rx = round(size / max(r[y, 0], 0.22))
    ry = round(size * np.random.uniform(0.67, 1.49))
    cv2.ellipse(speck, c, (rx, ry), np.random.rand() * 50 - 25, 0, 360, val, -1)
    if np.random.rand() < 0.61:
        cv2.circle(pit, c, max(0, round(size * 0.37)), np.random.uniform(0.3, 1), -1)
for cx, cy, rad in [
    (0.598, 0.475, 1.1),
    (0.358, 0.372, 1.55),
    (0.718, 0.623, 1.25),
    (0.437, 0.752, 0.8),
    (0.142, 0.422, 1.65),
    (0.942, 0.613, 1.3),
]:
    ang = np.random.uniform(-2, 2)
    for i in range(65):
        t = np.random.randn() * 10 * rad
        x = int(cx * W + np.cos(ang) * t + np.random.randn() * 3.5 * rad)
        y = int(
            cy * H + np.sin(ang) * t + 0.011 * t * t + np.random.randn() * 2.3 * rad
        )
        cv2.circle(
            mark, (x, y), np.random.randint(1, 5), np.random.uniform(0.37, 0.98), -1
        )


def blur(a, k):
    return cv2.GaussianBlur(a, (0, 0), k)


mark = blur(mark, 0.76)
pit = blur(pit, 0.72)
speck = blur(speck, 1.22)
halo = blur(speck, 3.5)
pits = blur(speck, 1.9)
for im, col, scar, dark in zip(
    [red, green, blue], [225, 174, 99], [132, 75, 29], [91, 50, 24]
):
    im += (col + grain * 1.4 - im) * sat(speck * 0.88 + halo * 0.68)
    im += (dark + grain - im) * pit * 0.81
    im += (scar + grain * 2 - im) * mark
# Warmer patches and denser russeting around the stem.
patina = smooth(0.37 * cloud + 0.18 * N + 0.15 * fleck + 0.24 * micro - 0.62)
for im, target in zip((red, green, blue), (132, 74, 32)):
    im += (target - im) * patina * 0.47
save("Orchard", cv2.merge([blue, green, red]))
save(
    "Pores",
    129
    + fleck * 7
    + M * 8
    + micro * 8
    + N * 8
    + noise(1080) * 11
    + noise(W) * 6
    - 83 * pits
    - 63 * pit
    - 24 * halo
    + rus * grain * 2
    + mark * 42
    - 89 * blur(mark, 6),
)
save(
    "Bloom",
    76
    + N * 6
    + patina * 34
    + cloud * 4
    + fleck * 3
    + M * 4
    + micro * 3
    + blotch * 5
    + rus * 51
    + 29 * speck
    + 34 * mark
    + 3 * deep,
)
