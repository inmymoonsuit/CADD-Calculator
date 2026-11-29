# ADR-0026: Structural members and loads: section properties, beam checks and ASCE 7 wind

* **Status:** **Accepted; section properties and beam checks built** (maintainer, 2026-11-29; the pilot
  as built is in the amendments). The maintainer approved starting the structural
  calculators, ADR first, answered Q1 to Q4, and accepted it the same day (relayed by
  PM). Its amendments to ADR-0014, ADR-0019 and
  ADR-0024 took effect on acceptance.
* **Date:** 2026-11-29
* **Deciders:** the maintainer (Q1–Q4); PM's working answers, recorded below as S1–S5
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
  ASCE 7-22 prints both forms of Eq. 26.10-1, and Eq. 29.3-1 gives F in both; Simiu
  quotes 7-10's SI form (p. 49).
* **Worked examples:** LibreTexts (Baker & Haynes, §10.4) and NASA TM X-73305 for
  sections; SkyCiv for a uniform-load deflection; Caltrans *Temporary Structures Manual*
  App. A Ex. 1 for 7-16 qz and F; for 7-10, the AWC paper by Line and Coulbourne (qz)
  and Simiu, *Design of Buildings for Wind*, 2nd ed. (Wiley, 2011): Numerical Example
  7.1.1, a solid freestanding wall (pp. 82–83; V 170 mph, Exposure C, Kh 0.85, Kzt 1.0,
  Kd 0.85, G 0.85, Cf 1.21, As 45 × 15 ft: qh 53.5 psf, F 37.0 kips) and 7.1.2, a solid
  sign (pp. 84–85; V 150 mph, Exposure B, Kh 0.62, Kd 0.85, G 0.85, Cf 1.7, As 10 × 50
  ft: qh 30.4 psf, F 21.9 kips). ASCE 7-22 itself gives no numeric example. None is
  citable and free for 7-22, a round tube's J, a channel's centroid, an angle's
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
* **"AISC HSS design wall" is built in the first build, as its own method** beside
  geometry as drawn (Q2, the maintainer's choice): the rectangular and square tube
  computed at AISC's design wall, 0.93 × the nominal wall for ERW tube, with an outside
  corner radius of 2 × the wall, citing AISC 360 §B4.2 and the Manual. The exact wording
  of each convention is confirmed at source when the method is written. AISC's
  conventions are never hidden factors: the as-drawn method uses the wall and radius
  entered.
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
  the units the edition prints it in (V in mph, qz in psf), with the printed constant,
  then converts the result to base units. The inputs and outputs are still in whatever
  units the fields' pickers show. This is a narrow exception to working in base units
  (AGENTS rule 3), allowed only for a source equation whose constant carries units, and
  the step shows the equation as printed. Without it the US worked examples would miss
  in the fourth digit.
* **One form per edition: the US form,** 0.00256 with V in mph and qz in psf, named in
  the method. 7-22 prints an SI form too (0.613, N/m² from m/s), and Simiu quotes
  7-10's; it was considered and not taken, since the request's jurisdictions are all in
  the US and every worked example is in US units. **The picker never chooses the
  constant:** a V entered in m/s is converted to mph exactly, so switching V's unit
  never changes the result.
* **The conversions are steps.** V into mph, and the result from psf into base units,
  are formula steps shown in the work, so the exact-reference test (ADR-0004,
  amendments) re-evaluates them like any other step; none is hidden in code. How a step
  states its expression's units is settled in the wind slice, with
  `Step.expression_unit` (ADR-0014, amendments) as the precedent.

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
| Volume (L³) | mm³ | mm³, cm³, in³ | `Derivation(LENGTH, 3)`, as area is | sections (S, Z, Q) |
| Length to the fourth power (L⁴) | mm⁴ | mm⁴, cm⁴, in⁴ | `Derivation(LENGTH, 4)` | sections (I, J) |
| Force | N | N, kN, lbf, kip | declared; lbf exact from the pound and standard gravity | beams |
| Moment | N·mm | N·mm, N·m, kN·m, lbf·in, lbf·ft, kip·in, kip·ft | declared: a derivation is a power of one dimension | beams |
| Force per length | N/mm | N/m, kN/m, lbf/in, lbf/ft, kip/ft | declared | beams |
| Velocity | m/s | m/s, km/h, ft/s, mph (exactly 0.44704 m/s) | declared | wind |

* **Pressure is stress:** the stress dimension gains psf and Pa; kPa and psi exist. A
  wind field's picker offers psf, Pa and kPa, a stress field ksi and MPa (ADR-0024 D2).
  The dimension's name in messages becomes "a stress or pressure" (ADR-0020).
* **Dimensions are named by their quantity,** not by one use of it: a section modulus
  is a volume, offered in mm³, cm³ and in³ by its field's picker.
* **Coefficients are ratios;** heights, spans and deflections are lengths; E is a
  stress. None needs a new dimension.

### 7. Verification and editions (ADR-0004, ADR-0010)

* **Every method starts `unverified`,** and becomes `verified` only against a cited,
  published worked example, as ADR-0004 defines it. An exact formula with none stays
  `unverified`, its independent checks recorded in its notes (Q1). Candidates found:
  the LibreTexts and NASA section examples, SkyCiv's uniform-load deflection, Caltrans'
  7-16 qz and F, AWC's 7-10 qz, and Simiu's 7-10 wall and sign (qz and F).
* **7-22 ships `unverified`** until a published example is found; no guide is bought
  for one (Q3).
* **A rounded step in an example is followed as published.** Caltrans multiplies with
  qz rounded to 13.9 psf, giving 11,910 lb; unrounded it's 11,920 lb. The golden test
  states which it reproduces.
* **A tolerance, where an example's own arithmetic can't be met, is stated with its
  reason.** Simiu's wall gives F as 37.0 kips, but both 37.14, from the printed inputs,
  and 37.1, from the rounded qh, miss it: its golden test takes about 0.3%, and says
  why.
* **Every formula step is also checked against its exact value** by the existing
  exact-reference test (ADR-0004, amendment of 2026-11-21), which covers new
  calculators with no change.
* **No default edition (Q4).** A wind calculator has no default method: the user
  picks the edition every time, and every result names its edition and clause. It's
  the first calculator to have none (today a run with no method takes the first): in
  the GUI the result waits for the pick, and the CLI asks for `--method`. How the spec
  declares it is settled in the wind slice.

### 8. What's out of scope

Embedment depth (IBC), tolerance stack-ups, thermal expansion, galvanic compatibility,
and calculation sheets: the request's items 4 to 7, each a later decision. Also: linked
calculators, biaxial bending, shear deformation, fillets, and any steel or aluminum
shape table.

## The maintainer's answers (2026-11-29, relayed by PM)

Q1 to Q3 were put to the maintainer with S&R's options, and Q4 beside them, which was
Engine's. All four are decided:

| # | Question | Decided | Options not taken |
|---|---|---|---|
| Q1 | An exact formula with no published worked example (a round tube's J, a channel's centroid, an angle's principal axes, a cantilever's deflection): can its method be `verified` without one? | **No: it stays `unverified`,** with its independent checks recorded (§7). | `verified` on its cited formula plus an independent check |
| Q2 | Offer "AISC HSS design wall" (0.93 t, Ro = 2 t, citing AISC 360 §B4.2)? | **Yes, in the first build, as its own cited method beside geometry as drawn (§2).** The maintainer's choice: the recommendation had been geometry only in the pilot. | Geometry as drawn only |
| Q3 | A 7-22 worked example: none is citable and free. | **Ship 7-22 `unverified`** until one is found (§7). | Buy the ASCE Press guide to 7-22 for its Ch. 5 example |
| Q4 | Which edition comes first in a wind calculator, and so is its default? | **None: the user picks the edition every time,** and every result names it (§7). | The newest, 7-22; the newest verified one |

## The build order

*Amended 2026-11-29 by the maintainer's M1 decision:* an input-source slice (KI-035) comes
between steps 4 and 5, before wind.

1. **This ADR,** reviewed by S&R and accepted by the maintainer.
2. **Units for sections:** L³ and L⁴, with their pickers and output sets (ADR-0024).
3. **The section calculators** (the pilot), one shape at a time, rectangle and round
   first; the rectangular and square tube with both its methods, as drawn and AISC's
   design wall.
4. **Force, moment and force per length,** then the four beam calculators.
5. **Velocity, psf and Pa,** then wind: 7-16 and 7-10, each verifiable for qz and F
   (Caltrans; AWC and Simiu), then 7-22, `unverified`.
6. **E in the materials library,** by its own ADR-0014 checklist, when a review asks.

## Consequences

* A reviewer gets section properties of any stock shape from its drawing, with no shape
  table, and wind and beam work they can show an engineer.
* Six new dimensions to keep, with their pickers, output sets, translations and tests.
* A narrow exception to base-unit formulas, for printed dimensional constants, that
  reviews must keep narrow.
* Three wind methods to maintain, and one more with each ASCE edition.
* Several methods stay `unverified` for want of a free published example (Q1, Q3).
* The first calculator with no default method, which the spec, the GUI and the CLI
  must allow (Q4).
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
* **The SI form beside the US form, as a second method per edition** (7-22 prints it):
  the request's jurisdictions are all in the US, every worked example is in US units,
  and a method chosen by the unit picked would make a result depend on its field's
  unit.
* **Pressure as its own dimension:** the same quantity as stress; per-field pickers
  already let each field offer its own units.
* **A structural materials table of its own:** two tables would drift.

## Revisit when

* A review needs a load or check beyond these: embedment, biaxial bending, fillets.
* ASCE publishes a new edition, or a user outside the US needs the SI form.
* A free worked example appears for an `unverified` method.

## Amendments

### 2026-11-29: the section properties pilot, as built (build order steps 2 and 3)

* **Units:** `Dimension.VOLUME` and `Dimension.LENGTH4` (its id "length to the fourth
  power", so its message name ends with it), each a `Derivation` of the length. Every
  length unit gets its cube and fourth power (mm, cm, m, in, ft), not only §6's mm, cm
  and in, so a set whose length is m or ft shows its own (ADR-0024's amendment: they
  follow the set's length as area does). The squares, cubes and fourth powers share one
  generator, `builtin._power`; the squares are unchanged.
* **Calculators:** the seven shapes of §2 in `calculators/structural/`, one method each,
  plus the rectangular tube's "AISC HSS design wall" (Q2). The rectangle's J sums
  Saint-Venant's series in code to n = 20,001 and records it as a step with its series
  in the note, since a series can't be one formula; every other value is a formula step,
  which the exact-reference test re-evaluates.
* **AISC's design wall wasn't confirmed at the source:** every AISC page refused the
  fetch (HTTP 403). The method's notes say so and tell the user to check AISC 360 §B4.2
  and the Manual; the method stays `unverified`.
* **Verification (Q1):** only the I-shape is `verified`, for Ix, against LibreTexts
  §10.4, Example 10.4.1 (226 in⁴). The others are `unverified`. Each is checked against
  the drawn shape integrated numerically in thin strips (area, centroid, second moments,
  plastic moduli, the angle's Ixy), and the angle's principal moments against a sweep of
  axes.
* **Five long pages, approved by the maintainer (2026-11-29).** The rectangle, the
  rectangular tube, the channel, the angle and the I-shape give ten to nineteen
  properties and are taller than the launch height, so they scroll as a whole, as the
  right triangle does (ADR-0023, C2; ADR-0021, rule C). Asked whether to approve the five
  as declared long pages, the maintainer answered "Approve them". The round and round
  tube fit.

### 2026-11-29: the channel's J on its centrelines (S&R's review of ce79f47)

* **The channel's J was (2·bf·tf³ + (d − tf)·tw³)/3,** which counts the web's overlap
  with each flange twice: Σ b·t³/3 takes each element's centreline length, and a
  channel's flange runs bf − tw/2 from the web's centreline. It's now (2·(bf − tw/2)·tf³ +
  (d − tf)·tw³)/3, as the angle's legs already were, (b − t/2) + (d − t/2). The I-shape's
  stays: its flanges are bf on their centreline, with the web in the middle.
* **The citation stays AISC Design Guide 9, Eq. 3.4, for Σ b·t³/3 only.** S&R recalled
  that the guide defines b′ = bf − tw/2 for a channel, but it couldn't be confirmed at
  the source, so the centreline length isn't attributed to it.
* **The optional check of LibreTexts' Example 10.4.1** (whether it prints each board's
  own centroidal I, which could verify the rectangle) wasn't done: its pages couldn't be
  read (HTTP 404). The rectangle stays `unverified`.

### 2026-11-29: the beam checks, as built (build order step 4)

* **Units:** `Dimension.FORCE` (N; N, kN, lbf, kip), `MOMENT` (N·mm; N·mm, N·m, kN·m,
  lbf·in, lbf·ft, kip·in, kip·ft) and `FORCE_PER_LENGTH` (N/mm; N/mm, N/m, kN/m, lbf/in,
  lbf/ft, kip/ft), declared, each factor exact from the pound-force (the avoirdupois pound
  under standard gravity, SP 811 Appendix B.8, footnote 23). A set's system picks the shown
  unit, as for stress: lbf, lbf·in and lbf/in beside inches or feet, the base units beside
  metric lengths. Aliases carry no hyphen ("pound force"), since a hyphen in a unit's text
  would join it to a number's minus sign; the names keep theirs.
* **Calculators:** the four of §3, one method each, `elastic`. The simple span's point load
  is anywhere between the supports, with both reactions and the deflection's place.
* **One S per run:** §3 has S entered "top and bottom where they differ"; each calculator
  takes one S, the face whose stress is wanted, and its help and the user guide say to run
  an unsymmetric section once per face. A second S would double the inputs for a case the
  user can run twice.
* **Sources:** E and the allowable are entered values; the app records them as entered,
  and the method's notes and the field's help say to take each from a cited source. No
  record of the source itself was added: a departure from §3 (KI-035), resolved on
  2026-11-29 by the input-source slice, before wind: each takes a source note (ADR-0013,
  amendments).
* **Verification (Q1):** only the simple span under a uniform load is `verified`, for δ,
  against SkyCiv's worked example (10 m, 10 kN/m, 200 GPa, 0.0015 m⁴: 4.34 mm). The Wood
  Handbook and NASA's manual give the formulas and coefficients, not worked examples, so
  the others stay `unverified`. Each is checked against statics (the reactions balance the
  load and its moment; the moment diagram's peak) and against its elastic curve, M/(E·I)
  integrated twice with its supports' conditions; the point load's mirror across midspan,
  and two symmetric loads superposed, are checked too.
* **Four long pages, approved by the maintainer (2026-11-29).** Each beam takes eight inputs
  and gives five to eight results, so all four are taller than the launch height and scroll
  as a whole, as the section pages do (ADR-0023, C2). Asked whether to approve them as long
  pages, the maintainer answered "Approve them". They're declared in the layout test's list
  beside the sections.
* **Not built here:** step 5, velocity and wind.

### 2026-11-29: E and the allowable have no default (S&R's review of d66eac7)

* **No default for E or the allowable.** The first build shipped 29000 ksi and 24 ksi. A
  shipped allowable is a code-dependent value reaching users by another route, which
  ADR-0014's amendment keeps out of the materials library, and the stress ratio would
  compare against a value nobody gave. Neither has a default now: the run refuses with
  the precedence rule's "Missing input" until the user enters both (ADR-0013 §4). Their
  pickers start in ksi. The span, load and section keep illustrative defaults.
* **The tests that run every calculator** take a made-up value for each input with no
  default, from one table (`tests/helpers.py`, `EXAMPLE_INPUTS`), which refuses a new one
  it doesn't cover. The beams' 200 neutrality entries are recaptured; no other changed.
* **The section modulus's help** says the smaller S gives the greatest stress, so the user
  knows which face governs.
* **No source for E or the allowable** was KI-035, resolved on 2026-11-29 by the
  input-source slice, before wind. The maintainer decided that day: merge the beams with
  the KI entry, then build one source note for any typed input, with a GUI field and a CLI
  option, shown in the work and the JSON (ADR-0013, amendments).

### 2026-11-29: the beams read E from the library (ADR-0027)

With ADR-0027 accepted, §5's "E (and G) join it later" is planned:

* **Structural members gains a material choice,** as Sheet Metal has, from the shared
  library, and E becomes its shared setting, derived from the material and its conditions
  (ADR-0027 §5; ADR-0013 §4's derived slot). Each beam's elastic method declares
  `reads=(materials.E,)`.
* **E stays enterable,** and keeps no default: with no material chosen, or one with no E,
  the run waits for the user's own value, with `no_applicable_value` where a chosen
  material has none.
* **The allowable stays an input** with its source note (KI-035's slice): 5J's strengths are
  a material's, not a code's allowable stress, and never fill it.
* G joins when a calculator reads it, such as a torsion check.
