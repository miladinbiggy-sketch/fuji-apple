"""Procedural blade, vascular relief, bark color and grain textures."""

import numpy as np, cv2

cv2.setNumThreads(4)
np.random.seed(718)
W, H = 2048, 1024


def n(x, y):
    return cv2.resize(
        np.random.randn(y, x).astype("f"), (W, H), interpolation=cv2.INTER_CUBIC
    )


def save(name, im):
    cv2.imwrite(name + ".png", np.clip(im, 0, 255).astype("uint8"))


x = np.arange(W, dtype="f")[None, :] / W
y = 1 - 2 * np.arange(H, dtype="f")[:, None] / H
c = n(13, 6)
m = n(61, 29)
fine = n(367, 181)
grain = n(W, H)
warp = 0.003 * n(29, 13) + 0.0008 * n(143, 66)
a = np.abs(y)
veins = 0
shade = 0
fan = 0
for i in range(10):
    root = 0.025 + i * 0.093 + 0.034 * (y < 0) + np.random.uniform(-0.016, 0.016)
    dist = (
        x
        - root
        - (0.125 + 0.027 * np.sin(i * 0.9)) * a**1.65 * (1 - 0.45 * root)
        - 0.067 * a
        + warp
    )
    width = 0.0015 + 0.0022 * (1 - a)
    veins += np.exp(-((dist / width) ** 2)) * (1 - 0.67 * a)
    shade += np.sin(64 * dist) * np.exp(-((dist / 0.044) ** 2))
    for side in [1, -1]:
        da = dist * side
        fan += (
            np.exp(
                -(
                    (np.sin(19 * (a - 2.9 * da + warp + 0.013 * m + 0.013 * i)) / 0.165)
                    ** 2
                )
            )
            * np.exp(-((da / 0.051) ** 2))
            * (da > 0)
        )
net = 0
for i in [-1, 1]:
    net += (
        np.maximum(0, np.sin(293 * (x + warp * 2.6 + i * 0.173 * a + 0.013 * c))) ** 8
    )
rib = np.exp(-(((y + 0.003 * m) / (0.032 * (1 - x) + 0.007)) ** 2))
edge = np.maximum(0, 1 - ((1 - a) * 42))
yellow = np.clip((x - 0.75 + 0.042 * c + 0.015 * m) * 4, 0, 1) ** 2 + np.clip(
    (0.12 * np.sin(21 * x) + a - 0.997) * 4, 0, 1
)
value = (
    8 * c
    + 6 * m
    + 5 * fine
    + grain * 4
    + 5 * net
    + np.minimum(1, veins) * 59
    + rib * 89
    + edge * 28
    + 7 * shade
    + 17 * fan
)
save(
    "Blade",
    cv2.merge(
        [
            21 + value * 0.27,
            79 + value * 0.83 + 13 * np.sin(4 * x) + 17 * yellow,
            44 + value * 0.95 + 13 * np.sin(5 * x) + 61 * yellow,
        ]
    ),
)
save(
    "Ribs",
    94
    + 22 * shade
    + 9 * fine
    + 6 * grain
    + 7 * net
    + 68 * veins
    + 105 * rib
    + 5 * m
    + 22 * fan,
)
W, H = 512, 1536
u = np.arange(W, dtype="f")[None, :] / W
v = np.arange(H, dtype="f")[:, None] / H
p = u + 0.012 * n(8, 6) + 0.003 * n(24, 31)


def fib(w, h):
    return cv2.remap(
        np.random.randn(h, w).astype("f"),
        w * p,
        np.broadcast_to(h * v, p.shape),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_WRAP,
    )


A = fib(52, 20)
B = fib(126, 70)
C = fib(210, 280)
D = n(450, 1420)
lign = (
    14 * fib(12, 6)
    + 12 * A
    + 10 * B
    + 9 * C
    + 6 * D
    + np.clip(fib(73, 80) - 1.33, 0, 2) * 43
)
save(
    "Bark", cv2.merge([29 + lign * 0.56, 54 + lign * 0.85 + 19 * v, 92 + lign + 15 * v])
)
save("Grain", 128 + 23 * A + 12 * B + 16 * C + 11 * D)
