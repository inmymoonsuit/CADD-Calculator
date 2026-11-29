# Structural members: section properties

Each section calculator takes a stock shape's dimensions as they're drawn and gives its
section properties at once. No shape table is used, so the results are for the shape on
your drawing, whatever its maker's catalog says. Each length has a picker for its unit,
and the results show in the **Show in** set's units: areas in its square (in² or mm²),
section moduli in its cube (in³ or mm³), and second moments and torsion constants in its
fourth power (in⁴ or mm⁴), each to 6 significant figures.

These are geometry, not a design check: nothing here says whether a member is adequate.
Corners are sharp except a tube's corner radius, and fillets are left out, so a rolled
shape's results come out a little below its maker's tabulated values, which include them.

## What each property is

| Symbol | Property |
|---|---|
| A | Area |
| x̄, ȳ (`xbar`, `ybar`) | Centroid, from the back of the shape |
| Ix, Iy | Second moment of area about the horizontal (x) and vertical (y) axes through the centroid |
| Sx, Sy | Elastic section modulus, I divided by the distance to a face. An unsymmetric shape has one for each face. |
| rx, ry | Radius of gyration, √(I/A) |
| Zx, Zy | Plastic section modulus: the first moment of the two halves its plastic neutral axis divides the area into |
| J | Torsion constant |

Bending about x uses the shape's depth: the y direction on the page.

**J is exact for a solid round and a round tube only.** For a solid rectangle it's
Saint-Venant's series, summed until the terms left out don't matter, so it's exact to
the arithmetic's last digit. For a rectangular tube it's Bredt-Batho's thin-walled
approximation, on the wall's midline. For a channel, angle and I-shape it's Σ b·t³/3
over the shape's rectangles, each on its centreline (AISC Design Guide 9, Eq. 3.4),
without fillets. Each
method's notes say which.

## Solid rectangle

Give the width b and depth h. Ix = b·h³/12, Sx = b·h²/6, rx = h/√12, Zx = b·h²/4, and the
same about y with b and h swapped.

## Solid round

Give the diameter d. A = π·d²/4, I = π·d⁴/64 about any diameter, S = π·d³/32, r = d/4,
Z = d³/6, and J = π·d⁴/32.

## Round tube

Give the outside diameter D and the wall t, which must be less than half of D. The
inside diameter is d = D − 2·t. The formulas are factored to keep their digits for a
thin wall: A = π·t·(D − t), I = π·(D² + d²)·t·(D − t)/16, Z = t·(D² + D·d + d²)/3, and
J = 2·I.

## Rectangular or square tube

Give the outside width B and depth H, the wall t, and the outside corner radius Ro (0 for
sharp corners). The shape is the outer rounded rectangle less the inner one, whose
corner radius is Ro − t, or 0 where that's below zero. The wall must be less than half
of the smaller outside size, and Ro at most half of it.

Two methods:

| Method | What it uses |
|---|---|
| As drawn | The wall and corner radius you enter. |
| AISC HSS design wall | AISC's convention for electric-resistance-welded HSS: a design wall of 0.93 × the nominal wall you enter, and an outside corner radius of 2 × the design wall. Its wording in AISC 360 §B4.2 and the AISC Manual couldn't be checked at the source, so check it before relying on it. For submerged-arc-welded and ASTM A1085 tube, which take the nominal wall, use As drawn. |

## Channel

Give the depth d, the flange width bf (from the back of the web), the flange thickness tf,
and the web thickness tw. The flanges are of constant thickness: a sloped-flange channel
is modelled at its average flange thickness. You get x̄ from the back of the web, and Sy
at the web's back and at the flange toes.

## Angle

Give the horizontal leg b and vertical leg d, each including the thickness, and the
thickness t. The heel is at the origin, with the vertical leg along y.

* **Ix, Iy and the product of inertia Ixy** are about the centroid; Ixy is ∫x·y dA.
* **The principal moments** I1 (major) and I2 (minor) are the greatest and least second
  moments about any axis through the centroid. The major axis lies counterclockwise from
  x by θ = ½·atan2(−2·Ixy, Ix − Iy); for an equal-leg angle θ is 45°.
* **The least radius of gyration** r2 is about the minor principal axis.
* **Section moduli** are at each face: about x at the vertical leg's tip and the
  horizontal leg's back, and about y at the heel and the horizontal leg's tip.
* **The plastic moduli are about x and y only:** about the principal axes they have no
  closed form.

## I-shape

Give the depth d, the flange width bf, the flange thickness tf, and the web thickness tw,
for a doubly symmetric shape. Ix = (bf·d³ − (bf − tw)·(d − 2·tf)³)/12.

## Sources

The exact properties are the standard results for plane areas: composite shapes moved
to the centroid by the parallel-axis rule, and the principal axes from Ix, Iy and Ixy
(Gere & Goodno, *Mechanics of Materials*). The rectangle's and circle's second moments
are also the USDA *Wood Handbook*'s (FPL-GTR-190, 2010, Ch. 9, Eq. 9-3). The torsion
constants cite Timoshenko & Goodier, *Theory of Elasticity*, for the rectangle, and AISC
Design Guide 9 (Seaburg & Carter) for the tubes and open shapes.

**Status:** only the I-shape's Ix is marked *verified*, against Baker & Haynes,
*Engineering Statics* (LibreTexts), §10.4, Example 10.4.1, which gives 226 in⁴. Every other
property stays *unverified* until a published worked example is found. Each one is still
checked in the test suite: every step against its exact value, and the shape's area,
centroid, second moments and plastic moduli against the drawn shape integrated
numerically.
