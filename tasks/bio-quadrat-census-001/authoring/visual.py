"""Frozen image-only controls. No annotation, filename or count features."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np


def blur(a, sigma):
    return cv.GaussianBlur(a, (0,0), sigma)


def z(a):
    return (a-a.mean())/(a.std()+1e-6)


def features(image):
    lab = cv.cvtColor(image, cv.COLOR_BGR2Lab).astype(np.float32)
    gray = lab[:,:,0]
    x,y = cv.Sobel(gray,-1,1,0), cv.Sobel(gray,-1,0,1)
    mag = np.hypot(x,y) + 1
    # Separate multi-directional grain texture from parallel leaf edges.
    c, s = (x*x-y*y)/mag, 2*x*y/mag
    feature = []
    for scale in (4,10,21,34):
        strength = blur(mag,scale)
        isotropic = strength - np.hypot(blur(c,scale), blur(s,scale))
        avg = blur(gray,scale)
        detail = np.sqrt(np.maximum(0,blur(gray**2,scale)-avg**2))
        feature.extend([avg,blur(lab[:,:,1],scale),blur(lab[:,:,2],scale),
                        strength,isotropic,detail,blur(abs(gray-blur(gray,2)),scale)])
    return np.stack(feature,axis=-1)


def peaks(score, cutoff, radius):
    image = score[32:992,32:992].copy()
    pts = []
    for _ in range(512):
        _,value,_,(x,y) = cv.minMaxLoc(image)
        if value < cutoff:
            break
        pts.append([x+32,y+32])
        cv.circle(image,(x,y),radius,-1e8,-1)
    return pts


def train(f, seeds):
    # Learn a heat map on a coarse grid, then predict on the interleaved dense grid.
    mask = np.ones(f.shape[:2],np.uint8)
    for x,y in seeds:
        mask[y,x]=0
    d = cv.distanceTransform(mask,cv.DIST_L2,5)[::6,::6]
    y = np.exp(-d**2/(2*11**2)).astype(np.float32)
    X = np.ascontiguousarray(f[::6,::6].reshape(-1,f.shape[-1]))
    forest = cv.ml.RTrees_create()
    forest.setMaxDepth(11)
    forest.setMinSampleCount(8)
    forest.setTermCriteria((cv.TERM_CRITERIA_MAX_ITER,48,0))
    cv.setRNGSeed(1228)
    forest.train(X,cv.ml.ROW_SAMPLE,y.reshape(-1))
    dense = np.ascontiguousarray(f[::3,::3].reshape(-1,f.shape[-1]))
    heat = forest.predict(dense)[1].reshape(f[::3,::3].shape[:2])
    return blur(cv.resize(heat,(1024,1024)),5)


def predict(img, seeds=None):
    f = features(img)
    dog = z(f[:,:,0]-f[:,:,21])
    texture = z(f[:,:,11]-0.6*f[:,:,25])
    combined = z(0.7*dog+texture+0.4*z(f[:,:,9]-f[:,:,23])+0.5*z(f[:,:,13]))
    results = {}
    for method, score in [("bright",dog),("texture",texture),("combined",combined)]:
        for cutoff in (1.25,1.75,2.25):
            results[f"{method}-{cutoff}"] = peaks(score,cutoff,32)
    if seeds is None:
        seeds = results["combined-1.75"]
    learned = train(f,seeds)
    for cutoff in (0.08,0.16,0.24,0.32):
        for radius in (24,32,40):
            results[f"forest-{cutoff}-{radius}"] = peaks(learned,cutoff,radius)
    return results


if __name__ == "__main__":
    cv.setNumThreads(1)
    inputs = Path(sys.argv[1])
    seeds = json.loads(Path(sys.argv[2]).read_bytes()) if len(sys.argv)>2 else {}
    guesses = {}
    for path in sorted(inputs.glob("*.png")):
        for name, points in predict(cv.imread(str(path)),seeds.get(path.stem)).items():
            guesses.setdefault(name,{})[path.stem]=points
    print(json.dumps(guesses,separators=(",",":")))
