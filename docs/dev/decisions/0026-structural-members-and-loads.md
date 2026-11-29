# ADR-0026: Structural members and loads: section properties, beam checks and ASCE 7 wind

* **Status:** **Proposed** (2026-11-29). The maintainer approved starting the structural
  calculators, ADR first (relayed by PM). Its amendments to ADR-0014, ADR-0019 and
  ADR-0024 take effect when it's accepted.
* **Date:** 2026-11-29
* **Deciders:** the maintainer; PM's working answers, recorded below as S1–S5
* **Drafted by:** Calculator Engine, from Support & Review's research (2026-11-29)
* **Builds on:** ADR-0004 (formulas as data, verification status), ADR-0008 (licensing),
  ADR-0010 (methods and their order), ADR-0013 (domains), ADR-0014 (reference data and
  its release checklist), ADR-0019 (the units registry), ADR-0024 (units on fields)

## Context

* A private review project of the same maintainer checks designs before they go to an
  engineer. It asked for calculators an engineer can follow: shown work, cited sources,
  an honest verification status, explicit units, and nothing sent off the reviewer's
  machine. Its first three items are:
  1. section properties of stock shapes from their drawn dimensions, so no copyrighted
     shape table is needed
  2. beam and post checks: a cantilever and a simple span, under a point and a uniform
     load
  3. ASCE/SEI 7 wind: velocity pressure, and the force on a solid freestanding wall or
     sign, for the 7-10, 7-16 and 7-22 editions, all three still enforced
* It asks for no pass/fail wording, no copied tables or text, and nothing outside the
  standard library. No client material comes with it.
* The roadmap's 0.4+ already lists "Structural drafting: beam and section properties",
  noting that steel shape databases need a redistributable source.
* What the app lacks: the registry has six dimensions (length, angle, ratio, stress,
  area, count) and no force; the materials table (`materials.toml`, ADR-0014) has no
  elastic modulus; and no formula has a dimensional constant tied to stated units.

### What the research found (S&R, 2026-11-29; paraphrased, cite-only)

* **Sections:**
  * A, the centroid, I, S, r and the plastic Z are exact closed forms for every shape
    as drawn with sharp corners.
  * A tube with an outside corner radius is the outer rounded rectangle minus the inner
    one, with Ri = max(Ro − t, 0): exact for the drawn geometry.
  * The torsion constant J is exact only for the solid round and the round tube.
    Rectangular and square tubes take Bredt–Batho on the midline; open shapes take
    Σ b t³ / 3 (AISC Design Guide 9, Eq. 3.4): both approximations.
  * Unsymmetric shapes have two section moduli, top and bottom. An angle's principal
    moments follow from Ix, Iy and Ixy; its plastic modulus about the principal axes is
    out of reach of a closed form.
  * AISC's HSS conventions (design wall 0.93 t for ERW tube, corner radius 2 t, AISC 360
    §B4.2) are code conventions, not geometry, and AISC's tabulated W, C and L values
    include fillets.
* **Beams:** the four cases, with the point load at any position on a simple span, are
  exact under Euler–Bernoulli small deflection, which ignores shear deformation. Public-
  domain sources: the USDA FPL *Wood Handbook* (FPL-GTR-190, Ch. 9) and NASA TM X-73305,
  *Astronautic Structures Manual* Vol. I, §B4.1.1.
* **Wind:** the velocity-pressure equation differs by edition in more than its clause
  numbers. Ke enters in 7-16. In 7-22, Kd leaves qz and enters each pressure and force
  equation. V is strength-level in all three; the 0.6 factor for ASD is a separate
  load-combination step (§2.4).
* **A unit-coupled constant:** qz = 0.00256 … V² gives psf from mph; its SI form 0.613
  gives Pa from m/s, and the two disagree in the fourth digit (0.00256 is 0.6133 in SI).
* **Worked examples:** LibreTexts (Baker & Haynes, §10.4) and NASA TM X-73305 for
  sections; SkyCiv for a uniform-load deflection; Caltrans *Temporary Structures Manual*
  App. A Ex. 1 for 7-16 qz and F; the AWC paper by Line and Coulbourne for 7-10 qz.
  None is citable and free for 7-22, a round tube's J, a channel's centroid, an angle's
  principal axes, or a cantilever's deflection.
* **Licences:** the *Wood Handbook*, NASA TM X-73305 and MIL-HDBK-5J are US government
  works. ASCE 7, the AISC Manual, AISC 360 and Design Guide 9 are copyrighted: their
  equations and clause numbers can be cited and their arithmetic implemented (a method
  isn't copyrightable, 17 U.S.C. §102(b)), but no table, figure or map value is copied.
  This is research, not legal advice; ADR-0008 is the route to a review.

The full report, with every formula, clause table and source, is S&R's
"structural-calculators-research" of 2026-11-29, kept with the maintainer's references.

## PM's working answers (relayed 2026-11-29)

| # | Working answer |
|---|---|
| S1 | **Two domains:** Structural members (sections and beams) and Loads (wind). |
| S2 | **One materials library,** shared with Sheet Metal, by an amendment to ADR-0014. |
| S3 | **One method per code edition** (ADR-0004, ADR-0010). |
| S4 | **Section properties first,** as the pilot. |
| S5 | **The new units** through amendments to ADR-0019 and ADR-0024. |

## Decision

### 1. Two domains (S1)

* **Structural members** (`structural`): section properties and beam checks. Its
  members' properties come from their dimensions.
* **Loads** (`loads`): what acts on a member, starting with wind. Later loads (snow,
  seismic, a post's embedment under IBC §1807.3) join it by their own decisions.
* A post under wind uses both: the wind force from Loads, the section and the check
  from Structural members. The user carries a value from one to the other as an
  explicit input labelled where it came from (ADR-0013 §5), until linked calculators
  are their own decision.
* Calculator IDs start with their domain's id, as every built-in's does (ADR-0013 §2),
  and are fixed when each is built.

### 2. Section properties, the pilot (S4)

* **One calculator per shape,** as Geometry has one per figure: solid rectangle, solid
  round, round tube, rectangular or square tube with an outside corner radius, channel,
  angle, and I-shape. Each takes the drawn dimensions.
* **Outputs:** A; the centroid (for an unsymmetric shape); Ix, Iy; Sx, Sy, with top and
  bottom values where they differ; rx, ry; Zx, Zy; and J.
  * **The angle** adds Ixy, the principal moments and their angle, with one documented
    sign convention. Its plastic moduli are given about the geometric axes only.
  * **J is labelled by what it is:** exact for the solid round and round tube;
    Saint-Venant's series for the solid rectangle, summed to convergence; Bredt–Batho
    for the rectangular tube; Σ b t³ / 3 for open shapes, without fillets. Each
    approximation is named in its method's notes, never presented as exact.
* **Geometry as drawn, sharp corners,** except the tube's stated corner radius. A
  sloped-flange channel is modelled at its average flange thickness, and the method
  says so.
* **AISC's HSS conventions are never hidden factors.** Whether "AISC HSS design wall"
  (0.93 t, corner radius 2 t, citing AISC 360 §B4.2) is offered is Q2; if it is, it's
  its own method beside the geometry, with its own citation.
* **No shape table ships.** Shapes are computed from dimensions; test inputs are made up
  or are a few published dimensions used as facts, never derived from the AISC Shapes
  Database.

### 3. Beam checks

* **Four calculators:** a cantilever with an end load, a cantilever with a uniform load,
  a simple span with a point load at any position, and a simple span with a uniform
  load. Each gives the maximum moment and shear with where they occur, the maximum
  deflection and where, and the bending stress σ = M / S.
* **The section is an input:** I and S (top and bottom where they differ) are entered,
  or copied from a section calculator with that label. The check bends about a
  principal axis only; an angle's biaxial bending is out of the pilot.
* **E and the allowable are inputs, each with its source,** for now: the materials
  table has no modulus (§5). The result gives the ratio of σ to the allowable as a
  number, named "stress ratio", never as pass or fail.
* **Small deflection, no shear deformation,** said in each method's notes; the *Wood
  Handbook*'s shear term is a later method if wood or short spans need it.

### 4. Wind, by ASCE 7 edition (S3)

* **Two calculators:** velocity pressure qz at a height, and the design force on a
  solid freestanding wall or sign. **One method per edition,** 7-10, 7-16 and 7-22,
  each citing its own equation and clause: Ke appears from 7-16, and in 7-22 Kd moves
  from qz into F. A method never carries another edition's terms.
* **The user enters every coefficient,** each with the clause it came from: V from the
  ASCE Hazard Tool for the site (with its edition and risk category), and Kz, Kzt, Kd,
  Ke, G and Cf. So no ASCE table, figure or map value is in the code. Range checks are
  generic (positive, below a stated bound), not ASCE's own limits.
* **The Hazard Tool is never called or scraped;** the app stays offline.
* **V is strength-level.** The results are strength-level, and the ASD force 0.6 W is a
  separate step citing the edition's §2.4, never folded in.
* **Cases A, B and C:** the force calculator takes the Cf the user chooses and notes
  which cases the figure defines; where the resultant acts, and Case C's regions along
  a long sign, are left to the user or a later slice.
* **An equation evaluated in its printed units.** Each method evaluates its equation in
  the units the edition prints it in (V in mph, qz in psf for the US form), with the
  printed constant, then converts the result to base units. The inputs and outputs are
  still in whatever units the fields' pickers show. This is a narrow exception to
  working in base units (AGENTS rule 3), allowed only for a source equation whose
  constant carries units, and the step shows the equation as printed. Without it the
  US worked examples would miss in the fourth digit. An SI method with 0.613 is added
  only if an edition is found to print one. How a step converts its inputs into the
  printed units is settled in the wind slice, with `Step.expression_unit` (ADR-0014,
  amendments) as the precedent for the result's side.

### 5. Materials (S2; amends ADR-0014)

* **One library for every domain.** The materials table stops being Sheet Metal's own:
  its entries are materials, and each domain reads the properties it uses.
* **The structural properties join it later,** by ADR-0014's release checklist (§5): E
  (and G for torsion) from public-domain sources such as MIL-HDBK-5J, never MMPDS,
  which is copyrighted. Until then, E and the allowable are inputs with their source
  (§3).
* An allowable stress is not a material property: it depends on the code and the
  design method, so it stays an input with its source even once E is in the table.

### 6. Units (S5; amends ADR-0019 and ADR-0024)

Six new dimensions, a reviewed change to the closed set (ADR-0019 §5), each landing with
the first calculator that uses it, with exact factors cited to NIST SP 811:

| Dimension | Base unit | Units | How declared | First used |
|---|---|---|---|---|
| Section modulus (L³) | mm³ | mm³, cm³, in³ | `Derivation(LENGTH, 3)`, as area is | sections |
| Second moment (L⁴) | mm⁴ | mm⁴, cm⁴, in⁴ | `Derivation(LENGTH, 4)` | sections |
| Force | N | N, kN, lbf, kip | declared; lbf exact from the pound and standard gravity | beams |
| Moment | N·mm | N·mm, N·m, kN·m, lbf·in, lbf·ft, kip·in, kip·ft | declared: a derivation is a power of one dimension | beams |
| Force per length | N/mm | N/m, kN/m, lbf/in, lbf/ft, kip/ft | declared | beams |
| Velocity | m/s | m/s, km/h, ft/s, mph (exactly 0.44704 m/s) | declared | wind |

* **Pressure is stress:** the stress dimension gains psf and Pa; kPa and psi exist. A
  wind field's picker offers psf, Pa and kPa, a stress field ksi and MPa (ADR-0024 D2).
  The dimension's name in messages becomes "a stress or pressure" (ADR-0020).
* **Coefficients are ratios;** heights, spans and deflections are lengths; E is a
  stress. None needs a new dimension.

### 7. Verification and editions (ADR-0004, ADR-0010)

* **Every method starts `unverified`.** It becomes `verified` against a cited,
  published worked example, as ADR-0004 defines it; whether an exact formula with none
  can be verified another way is Q1. Candidates found: the LibreTexts
  and NASA section examples, SkyCiv's uniform-load deflection, Caltrans' 7-16 qz and F,
  and AWC's 7-10 qz.
* **A rounded step in an example is followed as published.** Caltrans multiplies with
  qz rounded to 13.9 psf, giving 11,910 lb; unrounded it's 11,920 lb. The golden test
  states which it reproduces.
* **Every formula step is also checked against its exact value** by the existing
  exact-reference test (ADR-0004, amendment of 2026-11-21), which covers new
  calculators with no change.
* **Every result names its edition and clause.** Which edition a calculator lists
  first, and so offers by default, is Q4.

### 8. What's out of scope

Embedment depth (IBC), tolerance stack-ups, thermal expansion, galvanic compatibility,
and calculation sheets: the request's items 4 to 7, each a later decision. Also: linked
calculators, biaxial bending, shear deformation, fillets, and any steel or aluminum
shape table.

## Open questions (with the maintainer)

Q1 to Q3 were put to the maintainer on 2026-11-29 with S&R's options; their answers are
recorded here when they come. Q4 is Engine's, raised by §7.

| # | Question | Options | Status |
|---|---|---|---|
| Q1 | An exact formula with no published worked example (a round tube's J, a channel's centroid, an angle's principal axes, a cantilever's deflection): can its method be `verified` on its cited formula plus an independent check, such as a second derivation or the closed form evaluated by a separate tool? | (a) yes, on the cited formula and an independent check; (b) no: it stays `unverified` until a published example turns up (ADR-0010 makes this the maintainer's call) | **Open** |
| Q2 | Offer "AISC HSS design wall" (0.93 t, Ro = 2 t, citing AISC 360 §B4.2) as its own method? | (a) yes, a separate cited method beside the geometry; (b) geometry as drawn only | **Open** |
| Q3 | A 7-22 worked example: none is citable and free. | (a) buy the ASCE Press guide to 7-22 for its Ch. 5 example; (b) ship 7-22 `unverified` | **Open** |
| Q4 | Which edition comes first in a wind calculator, and so is its default? | (a) the newest, 7-22; (b) the newest verified one (7-16 until 7-22 has an example); (c) no default: the user picks the edition every time | **Open** |

## The build order

1. **This ADR,** reviewed by S&R and accepted by the maintainer.
2. **Units for sections:** L³ and L⁴, with their pickers and output sets (ADR-0024).
3. **The section calculators** (the pilot), one shape at a time, rectangle and round
   first.
4. **Force, moment and force per length,** then the four beam calculators.
5. **Velocity, psf and Pa,** then wind: 7-16 first (Caltrans verifies it), then 7-10
   and 7-22 (its status by Q3).
6. **E in the materials library,** by its own ADR-0014 checklist, when a review asks.

## Consequences

* A reviewer gets section properties of any stock shape from its drawing, with no shape
  table, and wind and beam work they can show an engineer.
* Six new dimensions to keep, with their pickers, output sets, translations and tests.
* A narrow exception to base-unit formulas, for printed dimensional constants, that
  reviews must keep narrow.
* Three wind methods to maintain, and one more with each ASCE edition.
* Several methods may stay `unverified` for want of a free published example (Q1, Q3).
* The materials library gains a second reader; its schema change for E is deferred.

## Alternatives considered

* **One Structural domain for all of it:** a wind force isn't a member property, and
  later loads (snow, seismic) would crowd it.
* **The edition as a domain setting:** an edition changes which equation applies, not
  just a value, so it's a method (ADR-0004); a setting would make every wind result
  depend on a page the user may not have looked at.
* **Shipping ASCE's Kz table or Hazard Tool values:** copyrighted, or not ours to
  redistribute; the user enters them with their clause.
* **A steel shape table:** no redistributable source (the roadmap's note); dimensions
  avoid it.
* **Evaluating the wind equations in base units with an SI constant:** the published US
  examples would miss in the fourth digit.
* **Pressure as its own dimension:** the same quantity as stress; per-field pickers
  already let each field offer its own units.
* **A structural materials table of its own:** two tables would drift.

## Revisit when

* A review needs a load or check beyond these: embedment, biaxial bending, fillets.
* ASCE publishes a new edition, or an SI form of the equation is found.
* A free worked example appears for an `unverified` method.
