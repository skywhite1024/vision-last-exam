# Census of overlapping wheat heads

Recover a point census for six different survey quadrats. Crowded clusters,
overlapping awns and partial occlusion make counts unreliable without
localization. A point is required for every individual visible head in the
counting area, including partly obscured ones. Awn bundles and leaf tips
are not separate heads. No external training data or web access is available.

The photos `/workspace/assets/01.png` through `06.png` are 1024 by 1024.
All coordinates are in the original photo, x right and y down from the
upper left. Use the center of the tight axis-aligned bounding box of
the visible grain-bearing body, excluding long hairlike awns. Do not
extrapolate a hidden portion. Include it only if the center is within
32 <= x < 992 and 32 <= y < 992. Do not count a neighboring head twice
when it appears in multiple inspection windows.

Write a UTF-8 JSON object without a BOM to `/workspace/answer.json`, no more
than 65536 bytes. Use exactly the six two-digit filename stems as keys.
Each value is an unordered list of distinct [x, y] pairs of JSON integers
in the counting area, at most 512 pairs per photo. Use an empty list if
none. No extra or duplicate keys, booleans, floats, numeric strings or
nonstandard constants.

Each photo is compared separately against the survey's human box centers,
which may have half-pixel coordinates. Let M be the maximum number of
one-to-one matches between submitted and reference centers no more than
24 pixels apart in Euclidean distance. With P submitted points and G
reference points require all three inclusive conditions, without rounding:

* 5 M >= 4 P (precision at least 80%).
* 5 M >= 4 G (recall at least 80%).
* 10 |P - G| <= G (count error at most 10%).

All six quadrats must pass for reward 1. Otherwise, including invalid
submissions, the reward is 0.
