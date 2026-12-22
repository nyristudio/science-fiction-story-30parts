"""Linear EXR -> film-graded 8-bit image. Halation/bloom in linear light, AgX tone curve, warm print grade."""
import numpy as np, cv2, os, sys
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import OpenEXR
AGX_IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]])
AGX_OUT = np.linalg.inv(AGX_IN)
def load(p):
    f = OpenEXR.File(p); c = f.channels()
    if 'RGB' in c: a = c['RGB'].pixels
    elif 'RGBA' in c: a = c['RGBA'].pixels[..., :3]
    else: a = np.stack([c[k].pixels for k in ('R', 'G', 'B')], -1)
    return np.nan_to_num(np.asarray(a, np.float32), nan=0., posinf=60., neginf=0.)
def agx_curve(x):
    x2 = x * x; x4 = x2 * x2
    return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
def grade(a, exposure=0., bloom=.10, halation=.05, contrast=1.10, sat=1.12, lift=(0, 0, 0), gain=(1, 1, 1), thresh=.9, pivot=.40, high=None):
    a = np.maximum(a, 0) * (2. ** exposure); h, w = a.shape[:2]; s = max(h, w) / 1280.
    hi = np.minimum(np.maximum(a - thresh, 0), 14.); glow = np.zeros_like(a)
    for sig, wt in ((5, .42), (16, .30), (48, .18), (120, .10)): 
        k = max(1, int(sig * s / 4)); sm = cv2.resize(hi, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA) if k > 1 else hi
        g = cv2.GaussianBlur(sm, (0, 0), sig * s / k); glow += wt * (cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) if k > 1 else g)
    red = cv2.GaussianBlur(hi.max(-1), (0, 0), 9 * s)[..., None] * np.array([1., .32, .08], np.float32)
    a = a + bloom * np.maximum(glow, 0) + halation * red
    a = a @ AGX_IN.T.astype(np.float32); a = np.log2(np.maximum(a, 1e-10)); a = np.clip((a + 12.47393) / (4.026069 + 12.47393), 0, 1); a = agx_curve(a)
    a = np.clip(a, 0, 1); l = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]; a = l + (a - l) * sat
    a = a @ AGX_OUT.T.astype(np.float32); a = np.clip(a, 0, 1)
    d = a - pivot; d = d * contrast if high is None else np.where(d < 0, d * contrast, d * (contrast + (high - contrast) * np.clip(d / (.55 * (1 - pivot)), 0, 1) ** .7))  # highlights roll off like a print
    a = np.clip(d + pivot + np.array(lift, np.float32) * (1 - a), 0, 1) * np.array(gain, np.float32)
    return np.clip(a, 0, 1)
def to8(a, dither=True):
    if dither: a = a + (np.random.default_rng(0).random(a.shape, np.float32) - .5) / 255.
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
def save(a, path, q=82): 
    b = to8(a)[..., ::-1]; cv2.imwrite(path, b, [cv2.IMWRITE_WEBP_QUALITY, q] if path.endswith('webp') else [cv2.IMWRITE_JPEG_QUALITY, 92] if path.endswith('jpg') else [])
if __name__ == '__main__':
    for p in sys.argv[1:]: save(grade(load(p)), p.replace('.exr', '.png'))
