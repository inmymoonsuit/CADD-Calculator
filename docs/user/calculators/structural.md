# Structural members: section properties and beam checks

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

## Beam checks

Four calculators check a prismatic beam bent about a principal axis of its section: a
cantilever with a load at its free end, a cantilever with a uniform load (the usual first
model of a post under wind), a simple span with a point load anywhere along it, and a
simple span with a uniform load. Each gives:

| Symbol | Result |
|---|---|
| M | The greatest bending moment, and where it acts |
| V | The greatest shear |
| σ (`sigma`) | The bending stress, M/S, at the face whose S you gave |
| ratio | The stress ratio, σ over the allowable stress you gave |
| δ (`delta`) | The greatest deflection, and where it is |

The simple span with a point load also gives both reactions and the deflection's place,
measured from the left support. Its load position must be between the supports.

**You enter the section and the material:** the span, the load, E, I, S, and the
allowable stress, each from a source you cite, such as a section calculator above for I
and S, and your code or a materials reference for E and the allowable. **E and the
allowable have no default:** the result waits until you enter both, so the ratio never
compares against a value nobody gave. The span, load and section start with illustrative
values only. The smaller S gives the greatest stress; for an unsymmetric section, run it
once with each face's S. Give each its source note, so the result says where it came
from: `--source "E=…"` on the command line today, and a field in the desktop app to come
(KI-035). **The stress ratio is a number,
never a verdict:** it compares σ with the allowable you gave, and says nothing about
whether the member is adequate. That's a licensed engineer's call.

**What the formulas assume:** small deflection of a straight, prismatic beam
(Euler-Bernoulli), with shear deformation left out, which matters for a short, deep beam
and for wood, and bending about a principal axis only. An angle bent about another axis
bends both ways at once, which these don't model.

| Calculator | M, where | V | δ, where |
|---|---|---|---|
| Cantilever, end load P | P·L, at the fixed end | P | P·L³/(3·E·I), at the free end |
| Cantilever, uniform load w | w·L²/2, at the fixed end | w·L | w·L⁴/(8·E·I), at the free end |
| Simple span, P at a (b = L − a) | P·a·b/L, under the load | the larger reaction | P·b·(L² − b²)^(3/2)/(9·√3·E·I·L), b the shorter part, √((L² − b²)/3) from the far support |
| Simple span, uniform load w | w·L²/8, at midspan | w·L/2 | 5·w·L⁴/(384·E·I), at midspan |

Loads are in force units (lbf, kip, N, kN), uniform loads in force per length (lbf/in,
lbf/ft, kip/ft, N/m, kN/m), and moments in force times length (lbf·in, lbf·ft, kip·in,
kip·ft, N·m, kN·m), each with its picker.

## Sources

The exact properties are the standard results for plane areas: composite shapes moved
to the centroid by the parallel-axis rule, and the principal axes from Ix, Iy and Ixy
(Gere & Goodno, *Mechanics of Materials*). The rectangle's and circle's second moments
are also the USDA *Wood Handbook*'s (FPL-GTR-190, 2010, Ch. 9, Eq. 9-3). The torsion
constants cite Timoshenko & Goodier, *Theory of Elasticity*, for the rectangle, and AISC
Design Guide 9 (Seaburg & Carter) for the tubes and open shapes.

The beams' deflections cite the USDA *Wood Handbook* (FPL-GTR-190, 2010, Ch. 9, Eq. 9-2
and Table 9-1, whose coefficients are 1/3, 1/8, 1/48 and 5/384) and NASA TM X-73305, the
*Astronautic Structures Manual* (§B4.1.1); the point load at any position cites the AISC
*Steel Construction Manual*'s Table 3-23 and *Roark's Formulas*; and σ = M/S is the
flexure formula (Gere & Goodno).

**Status:** the simple span under a uniform load is *verified* for its deflection, against
SkyCiv's worked example (10 m under 10 kN/m, E 200 GPa, I 0.0015 m⁴: 4.34 mm). The other
beams stay *unverified*; each is checked in the test suite against statics and against
its elastic curve integrated numerically from its moment diagram. Of the sections, only the I-shape's Ix is marked *verified*, against Baker & Haynes,
*Engineering Statics* (LibreTexts), §10.4, Example 10.4.1, which gives 226 in⁴. Every other
property stays *unverified* until a published worked example is found. Each one is still
checked in the test suite: every step against its exact value, and the shape's area,
centroid, second moments and plastic moduli against the drawn shape integrated
numerically.
