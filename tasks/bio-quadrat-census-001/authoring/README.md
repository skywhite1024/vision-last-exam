# Field census: reviewer evidence and limits

**Unresolved:** the reference is an externally published human box inventory.
It is not a sensor measurement, an independently surveyed count or a guarantee
of one objectively visible body per label. Please assess §3.1 before promotion.
No human blind solve, independent consensus or human time bound is claimed.

## What is being tested

Six real, unseeded quadrats from six domains require detecting and separating
grain-bearing bodies before localization. There is no list of centers, count
per scene, class palette, reference plate or grid revealing occupancy.
The intended bottleneck is maintaining an exhaustive inventory despite
occlusion (D03, II), not measuring a supplied object's extent. Compare the
seeded extents in #286, sampled leaf grouping in #302, indexed cross-slice
profiles in #288 and lesion staging in #361. This is still static detection:
failure of a few controls does not rule out effective specialized detectors
or a trained observer with sufficient time.

An image-only strategy is to scan overlapping tiles, follow spikelets along
each grain body, map the visible bounds back to the full image, reconcile
duplicate tile observations, then check border inclusion. In 01, a dense
cluster can hide a second body; in 02, leaves intersect flowering heads and
parts of the frame are already black. For clearly separable bodies the visible
axis-aligned extent fixes a center and rounding to an in-range integer costs
at most 0.71 px. This bound concerns coordinate quantization, **not** the
uncertainty in separating or identifying bodies. No independent evidence yet
shows that the 24 px, 80% and 10% gates absorb that uncertainty.

## Source reconciliation

- [Zenodo 5092309](https://doi.org/10.5281/zenodo.5092309), Etienne David,
  Global Wheat Head Dataset 2021, CC BY 4.0. See ../NOTICE. The release
  credits Human in the Loop for additional labels. That is upstream dataset
  production, not a claim about authorship of this task.
- [Pinned publisher export](https://huggingface.co/datasets/Etienne-David/GlobalWheatHeadDataset2021/tree/d223a227ee21fca3dbab9605d3fbcdcc2e33abc5):
  use data/test-00000-of-00001.parquet. source.json gives indices, domain,
  JPEG name and SHA-256. build.py checks the file digest and shuffles the
  fixed six rows with seed 77316. These are selected difficult examples,
  not a random sample of GWHD or an estimate of dataset-wide performance.
- The original competition_test.csv stores **xyxy** integer corners.
  Its SHA-256 is 8c801e485a34ccf2b9ae2e05bc3bcb2e2043a4df572921d4bf35e1de2b273baa.
  It has 1,382 rows and 1,381 distinct filenames. The repeated filename is
  not selected. Each selected stem occurs exactly once. All **611** raw
  boxes agree in order with the Parquet **xywh** values after subtraction
  (no +1). No exact duplicate boxes among them. Filtering doubled centers
  (xmin+xmax, ymin+ymax) on [64,1984) in both axes retains 559 rows and
  reproduces tests/gt.json byte for byte. The two exports are **not**
  independent annotations. The 32 px inset and all grading gates are task
  choices, not GWHD rules or the original competition metric.
- The selected Zenodo .png members actually contain JPEG streams. They
  differ from the corresponding HF JPEGs (same dimensions, RGB mean
  absolute differences 2.80-4.15 levels, PSNR 33.48-35.25 dB). The task
  images are lossless PNG encodings of the decoded HF pixels, not the
  Zenodo pixels. No resampling was performed by the task builder.
- [2020 §2.4](https://doi.org/10.34133/2020/3521852) discusses at least
  one visible spikelet for partial occlusion, more than 30% of the basal
  part visible at image edges and conditional exclusion of awns.
  [The 2021 paper](https://doi.org/10.34133/2021/9846158) describes
  relabeling, additions and uncertainty in crowded or overlapping cases.
  Neither the 2021 record nor the paper verifies an exact visible-only,
  always-awn-free rectangle policy for each selected instance. The old
  rules cannot certify the new labels.

## Five historical trials

Independent ephemeral Codex CLI sessions, GPT-6.3 Astra xhigh, 3,600 s
budget each. The controller contacted the model. The exam container had
read-only assets, no network, no GPU and no grader feedback; web_search=0.
Only the instruction and six PNGs were supplied. Separate post-exit grading.
Six earlier interrupted attempts without submissions (three budget pauses,
three transport interruptions) are excluded. All five completed answers
are included, including those passing more images. Replays are not trials.
See blind/ for answer files, grader outputs and sanitized receipts.

| Run | Points | Matched | Misses | Extras | Passed images | Reward |
|---|---:|---:|---:|---:|---|---:|
| 1 | 459 | 449 | 110 | 10 | 03, 06 | 0 |
| 2 | 475 | 458 | 101 | 17 | 03, 05, 06 | 0 |
| 3 | 469 | 454 | 105 | 15 | 03, 06 | 0 |
| 4 | 450 | 444 | 115 | 6 | 03, 06 | 0 |
| 5 | 480 | 463 | 96 | 17 | 03, 05, 06 | 0 |

Precision succeeds on all 30 image attempts. Even with perfect placement,
the largest submitted counts for 01, 02 and 04 are 109, 60 and 70, below
the required minima of 128, 74 and 75. Widening the diagnostic radius
from 24 to 32 px adds just 2, 6, 5, 0 and 2 matches. This is under-reporting
relative to the reference, not proof that every unmatched label is real.

## Ten additional blind trials

The second batch used the same task, model, access restrictions and time
limit, with a fresh session and exam container each time. All ten completed
answers passed only 03 and 06 (2/6 each). The count gate failed on 01, 02,
04 and 05 every time. Recall failed on 01, 02 and 04 every time and on 05
in seven runs. Precision passed in all 60 image attempts. Without the count
gate, 23/60 image attempts and 0/10 whole submissions would pass. This is
a diagnostic, not a change to the scoring rule.

The ten original answer files and their scores are in [retest/](retest/).
The regression suite below verifies their hashes and regrades them, along
with the five earlier answers. Five further attempts without an answer
(three host memory stops, one host disk stop and one unavailable model)
were excluded. None is counted as a visual failure.

## Ambiguity audit of the first five trials

audit.py maximizes cardinality, then minimizes squared distance for
attribution. The grader uses cardinality only. Each column below counts
references, except the last two columns which count pairs. "No edge" means
no submitted point in any trial within the indicated radius.

| Frame | Raw | Scored | Unmatched in all five | No edge 24 | No edge 32 | Pairs <=24 px | IoU >0.5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 01 | 144 | 142 | 25 | 11 | 7 | 9 | 0 |
| 02 | 85 | 82 | 21 | 16 | 13 | 8 | 3 |
| 03 | 109 | 87 | 1 | 1 | 0 | 0 | 0 |
| 04 | 90 | 83 | 10 | 10 | 7 | 0 | 0 |
| 05 | 103 | 96 | 12 | 5 | 4 | 4 | 0 |
| 06 | 80 | 69 | 0 | 0 | 0 | 1 | 0 |

Of 69 jointly unmatched references, 26 had a nearby proposal in at least
one trial and can be sensitive to assignment. Of the other 43, 23 are
outside every screening flag: box area <500, outer 48 px, touching a frame
edge, near an internal masked side, or either side of an IoU >0.5 pair.
Flags are not labels of correctness. There are 83 flagged references in all.
An independent 0.5 px perturbation per axis can already change membership
in 04 (82-83) and 05 (95-97); this is a bound, not a changed score.

Inspect 02 in audit.py's zero-based filtered order. Pairs 7/8, 47/48 and
66/67 have IoUs 0.551, 0.651 and 0.668. The latter two have centers just
11 and 11.8 px apart. At 37/38, a masked edge and crossing leaves complicate
fragment identity. Twelve boxes in 02 approach a masked side within 4 px;
the nominal inset does not remove that risk. Contrast 01 index 112, where
an elongated green body is visible beneath brighter structures. Neither
a near pair nor a common omission proves a duplicate. One-to-one point
matching prevents literal reuse but distinct nearby clicks can match
different boxes on the same visual cluster. No sample, label or threshold
has been changed. Independent re-marking and arbitration are outstanding.

## Controls (not additional frontier runs)

- Fixed 10 by 10 lattice on every image, without reading images or labels:
  91/600 matches, 0/6 passes. For uniform distinct integer guesses on 01,
  at most 142*49^2/960^2 < 0.371 of sites are even inside a target's
  bounding square. Passing needs at least 128 guesses and 80% coverage of
  those guesses. Hoeffding's sampling-without-replacement bound gives
  <3e-21 for that frame alone using the unrounded fraction. This does not
  bound informed strategies.
- visual.py uses no GT or counts. It sweeps brightness, multidirectional
  texture, combined saliency and a per-image random forest trained from
  saliency peaks (seed 1228). All 21 settings passed 0/6 images, highest
  pooled F1 0.4151. On six disjoint validation records selected by filename
  hash, all passed 0/6, highest F1 0.2952. That is a cross-domain sanity
  check, not a second task. The camera and encoding distributions differ.
- Giving that forest the first blind submission as pseudo-seeds improves
  best F1 to 0.8724; at most 2/6 images pass. This is model-assisted, not
  a pixel-only detector. pool.py fuses three or five submissions in order
  at five association radii and three vote thresholds. None of the 30
  settings passes all images (best 4/6). These are post hoc diagnostics;
  no claim of an optimal detector or trained-human ceiling is made.

## Reproduction

From the task directory, use Python 3, Pillow, NumPy, SciPy and PyArrow.
For visual controls use the Dockerfile versions (OpenCV 4.12.0.88, NumPy
2.2.6). ZENODO points to the extracted gwhd_2021 directory and PARQUET to
the pinned test file. OUT is a separate empty directory. The oracle reads
publisher boxes and is only a packaging check.

```sh
python authoring/build.py "$PARQUET" "$OUT/rebuilt"
python authoring/verify_record.py "$ZENODO" "$PARQUET"
python -m unittest discover -s authoring
python authoring/audit.py > "$OUT/audit.json"
python authoring/controls.py
python authoring/visual.py environment/assets > "$OUT/cv.json"
python authoring/visual.py environment/assets authoring/blind/answer-1.json > "$OUT/seeded.json"
python authoring/pool.py > "$OUT/pool.json"
python authoring/compare.py "$OUT/cv.json"
python authoring/compare.py "$OUT/seeded.json"
python authoring/compare.py "$OUT/pool.json"
python authoring/compare.py prepare "$ZENODO" "$OUT/val"
python authoring/visual.py "$OUT/val" > "$OUT/val.json"
python authoring/compare.py "$OUT/val.json" "$ZENODO"
```

controls.py also runs legacy count-informed probes; those are not the
blind baselines. compare.py columns are method, passed frames, matches,
submitted, reference, and micro F1.
