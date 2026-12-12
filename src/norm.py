"""Convert height fields to tangent normals and build the two glTF texture sets."""

import cv2 as cv
import numpy as np


def write(path, pixels, width, quality):
    height = round(pixels.shape[0] * width / pixels.shape[1])
    resized = cv.resize(pixels, (width, height), interpolation=cv.INTER_AREA)
    assert cv.imwrite(path, resized, [cv.IMWRITE_JPEG_QUALITY, quality]), path


for base, relief, gain, full, lite in [
    ("Orchard", "Pores", 1.36, 4096, 2048),
    ("Blade", "Ribs", 2.1, 2048, 1024),
    ("Bark", "Grain", 1.57, 512, 256),
]:
    height = cv.imread(relief + ".png", 0).astype("f") / 255
    dx = -cv.Sobel(height, -1, 1, 0) * gain / 8
    dy = cv.Sobel(height, -1, 0, 1) * gain / 8
    normals = cv.merge([np.ones_like(dx), dy, dx])
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    normals = np.clip((normals + 1) * 127.5, 0, 255).astype("uint8")
    color = cv.imread(base + ".png")
    for suffix, size, quality in [("", full, 94), ("-lite", lite, 89)]:
        write(base + suffix + ".jpg", color, size, quality)
        write(base + "N" + suffix + ".jpg", normals, min(size, 2560), quality)
        if base == "Orchard":
            # glTF expects roughness in green and metalness in blue (BGR here).
            rough = cv.imread("Bloom.png", 0)
            orm = cv.merge([np.zeros_like(rough), rough, np.full_like(rough, 255)])
            write("ORM" + suffix + ".jpg", orm, size // 2, 92)
