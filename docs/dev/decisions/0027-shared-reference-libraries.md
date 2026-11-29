# ADR-0027: Shared reference libraries, in their own layer

* **Status:** **Accepted; not yet built** (maintainer, 2026-11-29). Its amendments to
  ADR-0003, ADR-0006, ADR-0013, ADR-0014 and ADR-0026 took effect on acceptance.
* **Date:** 2026-11-29
* **Deciders:** the maintainer (the request, Q1 to Q4, the data scope and acceptance,
  relayed by PM)
* **Drafted by:** Calculator Engine, from Support & Review's research (2026-11-29)
* **Builds on:** ADR-0003 (layers), ADR-0006 (entry points), ADR-0013 (domains, the
  precedence rule), ADR-0014 (reference data, its release checklist), ADR-0019 (the units
  registry), ADR-0026 (structural members)

## Context

* **The request (maintainer, 2026-11-29, relayed by PM):** a shared materials library,
  built "with particular care given to architectural boundaries, so libraries (maybe even
  others apart from materials) can live in a module that makes sense, and can potentially
  grow or become extensible."
* **What exists:**
  * `core.refdata` is the generic machinery: tables, publications, sources, bands,
    basis and trust, and the release checklist's checks (ADR-0014 §1, §5).
  * The only tables are Sheet Metal's, `materials.toml` and `gauges.toml`, read by
    `sheet_metal/materials.py` and `gauges.py` and listed in
    `calculators.REFERENCE_TABLES`.
  * A table's quantities are free strings its domain module declares (`f_tu`,
    `min_radius`). Nothing gives a quantity a dimension, which conditions it takes, or
    which bases it may have.
  * ADR-0014's amendment of 2026-11-29 made the materials table the app's, with
    Structural members as its second reader, and left where it lives to "the slice that
    first adds a structural property". ADR-0026 §5 has E joining it later.
* **The data (S&R; public domain, 17 U.S.C. §105):**
  * MIL-HDBK-5J (2003, Distribution A): 6061's sheet and plate tables, §3.6.2, and
    5052's, §3.5.1. Strengths by temper, form, grain direction (L, LT) and thickness
    band, at A-, B- or S-basis; E, Ec, G, μ and density. 5052 is S-basis throughout.
    6061-O has no allowables, and its physical constants aren't tabulated either. α is
    a curve only, with no printed number.
  * FAA AC 43.13-1B, Table 4-6: minimum bend radii for 5052-O, -H32, -H34 and 6061-O,
    -T4, -T6, as multiples of t by thickness, many as ranges (½–1½t).
  * TO 1-1A-9's "typical" strengths have an ambiguous basis label.

### What the prior art agrees on (S&R; paraphrased)

NIST MatML, FreeCAD's material models and cards, KiCad's libraries, pint, the
`chemicals` package and IEC 61360 converge on five points:
1. **Typed definitions, apart from values.** Each property is defined once (id,
   dimension, value type), and its values point to it. Conditions are typed and defined
   once too, and basis sits on the value.
2. **A namespace per provider,** and no silent shadowing of a built-in.
3. **Many sources per property, chosen explicitly:** latest-loaded-wins never decides.
4. **Pinning:** a result records which library version and value it used.
5. **Catalogs differ from property sets.** A gauge or a thread is a lookup by
   designation; a material is a property set keyed by conditions. They share one
   infrastructure as separate kinds.

Sources: [MatML (NISTIR 6939)](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir6939.pdf),
[FreeCAD Materials](https://github.com/FreeCAD/FreeCAD/tree/main/src/Mod/Material/Resources),
[KiCad Eeschema](https://docs.kicad.org/9.0/en/eeschema/eeschema.html),
[KiCad add-ons](https://dev-docs.kicad.org/en/addons/),
[pint](https://pint.readthedocs.io/en/stable/advanced/defining.html),
[chemicals](https://chemicals.readthedocs.io/), [tzdata](https://tzdata.python.org/);
[MIL-HDBK-5J](https://everyspec.com/MIL-HDBK/MIL-HDBK-0001-0099/MIL_HDBK_5J_139/). The full
report, with every table and page, is S&R's "shared-libraries-research" of 2026-11-29.

## The maintainer's decisions (2026-11-29, relayed by PM)

| # | Decided |
|---|---|
| Q1 | **MIL-HDBK-5J's A-, B- and S-basis values only.** TO 1-1A-9's "typical" strengths don't ship: their basis label is ambiguous. |
| Q2 | **No α** until a tabulated public-domain value exists; 5J gives only curves. Users type α with its source. |
| Q3 | **The gauge tables move into the libraries now,** with the materials: one rule for all reference data. |
| Q4 | **Importable by CouplerCADD** (2026-11-29). The calculator may become the engineering-knowledge backbone of CouplerCADD's FEA work, so the libraries, the section properties and the units are a stable, documented Python interface another program can import, without the GUI (§7). |
| Scope | **6061:** T4/T451 and T6/T62/T651, sheet and plate, L and LT, by thickness band; O with bend radii only, since 5J gives it no allowables. **5052:** O, H32 and H34. **E, Ec, G, μ and density** from 5J; **bend radii** from AC 43.13-1B Table 4-6. |

## Decision

### 1. A `caddcalc.libraries` layer, between the calculators and core

```
caddcalc.cli ──▶ caddcalc.gui ──▶ caddcalc.preferences ──▶ caddcalc.calculators ──▶ caddcalc.libraries ──▶ caddcalc.core
```

* **It holds reference content and its definitions, and nothing else:** no calculator,
  no domain, no formula of a calculator's. Calculators and plugins read it; it reads only
  `core`.
* **Its contracts,** in import-linter as the other layers' are:
  * its place in the layer order
  * never importing `calculators` (which the layer order already forbids)
  * Qt-free, in the no-Qt contract
  * standard library only, as `core` and `calculators` are (guidelines §1.2)
* **Why a layer of its own:** reference data serves more than one family and isn't a
  calculator, so it doesn't belong inside `calculators`. It churns as data does, so it
  doesn't belong in `core`, which is the mechanism (ADR-0003). A plugin's data pack
  registers against `libraries` without importing any calculator.

### 2. The mechanism stays in `core.refdata`, and gains typed definitions

* **`PropertyDef`:** a property's key, dimension, the bases it may have, the condition
  keys it takes, and whether it's banded and in which dimension (a thickness band is a
  length). E is a stress taking material and temper; F_ty also takes form, direction and
  thickness.
* **`ConditionDef`:** a condition's key, and either its closed set of values (direction:
  L, LT; form: sheet, plate) or the dimension of its bands (thickness).
* **Table kinds:**
  * a *property set*: values keyed by an item (a material) and its conditions, looked
    up "the values of P for M under C"
  * a *catalog*: entries keyed by a designation within a series, looked up by
    designation ("16 ga, Manufacturers' Standard"; later "1/4-20 UNC")

  Each kind declares its key and its lookup rule, on the one loader, citation model and
  release checklist they share.
* **The loader checks every value** against its definition: the property is defined, its
  unit measures the property's dimension, its conditions are the property's, and its
  basis is one the property allows. A value that fails is a `SpecError` when the table is
  loaded, never at a calculation.
* **`Basis` gains `B_BASIS` and `S_BASIS`,** MIL-HDBK-5J's own terms; S-basis is close to a
  specification minimum but is named as 5J names it.
* **Ranges of value** (AC 43.13-1B's ½–1½t) keep ADR-0014's existing radius form; a general
  range value isn't added until a property needs one beyond it.

### 3. The libraries hold the content (Q3)

* **`libraries.materials`:** the property definitions (F_TU, F_TY, E, EC, G, MU, DENSITY,
  MIN_RADIUS, K_START) and condition definitions (material, temper, form, direction,
  thickness), the shipped `materials.toml`, its loader, and its queries.
* **`libraries.gauges`:** a catalog, with `gauges.toml` and its loader, moved now (Q3).
* **Later, each a catalog by its own decision:** threads, fasteners.
* **`REFERENCE_TABLES` moves to `libraries`,** so the tests, the build's checklist
  (ADR-0009) and the smoke report find every table in one place.
* **What stays with Sheet Metal:** its domain, its choices, its result checks, and its
  wording of facts and notes. They read the libraries; they no longer hold the tables.
* **Built-in ids keep their keys** (`al:6061`, `cs:a1008`): the `al:` family prefix is
  part of the key, and built-ins have no namespace prefix (§6).

### 4. A method declares what it reads

* **`Method(reads=(materials.E,))`** names the library properties a method takes, by
  their definitions. A beam's elastic method reads E; a minimum-radius check reads
  MIN_RADIUS.
* **Registration refuses a read of a property no library defines,** naming it, as an
  unknown domain is refused (ADR-0013 decision G).
* **The material picker filters by them, on whether a material has the property at all:**
  a calculator's page offers the materials that have a value, under any condition, for
  every property its selected method reads; a family's settings page offers those that
  serve at least one of the family's methods, by the same rule. Conditions don't filter
  the list, so an option never appears and disappears as a temper or thickness changes.
  A current choice is kept when conditions change; a condition with no value gives the
  `no_applicable_value` note, as a missing property does (§5).
* **Sources that disagree** keep ADR-0014's rule M4: every value is shown with its source,
  and a check uses the conservative one. Which bases a read accepts is the read's to say;
  latest-loaded-wins never decides.

### 5. A library value takes the "derived" precedence slot (amends ADR-0013 §4)

* **A value from a library enters at ADR-0013 §4's derived slot,** through the family's
  choice that selects it (a material and its conditions), as a gauge's thickness does
  (ADR-0014). Its `InputSource` is `DERIVED`, with the table, its version and the value's
  source in `reference`, so every result cites the library and its version: the pinning
  the prior art recommends.
* **The field stays enterable:** an explicit value still wins, by the precedence rule.
* **A material with no value for a property a method reads,** or none under the conditions
  chosen, gives the existing `no_applicable_value` note (ADR-0013 §6), and the field takes
  an entered value.
* **Which value fills a derived field:** the built-in source's. A plugin's value for the
  same property of the same item (§6) is offered as a separate source the user can select
  in the choice, and is never substituted silently; nothing depends on the order plugins
  load in. A test installs a plugin value and pins both: the built-in fills the field, and
  the plugin's fills it only when selected. M4's rule, every value shown and the
  conservative one used, stays for checks, where "conservative" is defined; a derived
  field such as E has no conservative side.

### 6. Plugins add libraries, never shadow a built-in (amends ADR-0006)

* **An entry-point group, `caddcalc.libraries`,** names a plugin's table specs and its
  property and condition definitions. Libraries are registered before domains and
  calculators, so registration can check every read.
* **A plugin's ids carry its namespace,** `<name>/<key>` (`acme/al:7075`), and so do its
  property definitions (`acme/HARDNESS`).
  * `<name>` is the plugin's entry-point name, normalised as a distribution name is
    (lowercase, runs of `-`, `_` and `.` as one `-`).
  * Two plugins claiming the same namespace are both refused, naming both.
  * A built-in key may never contain `/`, which the loader checks, so no built-in id can
    look like a plugin's.
* **It may add items, and its own sourced values for an existing item** (a plugin's value
  of a built-in material's property, beside the built-in's, under its own source), which
  §5 offers as a separate source, never in the built-in's place.
* **It may never redefine a built-in id, value or definition:** a collision is refused
  loudly, naming both, as a unit symbol's is (ADR-0019 §5).
* **A plugin's citations are its own claims,** shown as given; ADR-0014 §5's checklist gates
  only what this project ships.

### 7. Rules kept

* **One library for every domain** (ADR-0014's amendment of 2026-11-29).
* **An allowable stress never joins.** 5J's A-, B- and S-basis values are material
  strengths with their basis, labelled as such, never a code's allowable stress; a beam's
  allowable stays the user's input with its source (ADR-0026 §3, §5).
* **E and G only from public-domain sources:** MIL-HDBK-5J, never MMPDS (Battelle,
  copyrighted).
* **Every value cited,** with its basis and trust, through ADR-0014 §5's checklist.
* **An interface another program can import (Q4).** `caddcalc.libraries`, the section
  properties and the units registry are public surface (guidelines §1.6), importable by
  another Python program, such as CouplerCADD's analysis code, with no Qt and no GUI.
  Each value they return keeps its unit, basis and citation, so a caller can show where a
  number came from. Changing them follows the public-surface rules; a test imports them
  as an outside caller would. Heavy numerical solving stays the caller's
  ([the Coalton note](../research/coalton-engine.md), 2026-11-29).

### 8. The data shipped (the maintainer's scope)

* **6061:** T4 and T451, T6, T62 and T651; sheet (0.010–0.249 in) and plate (0.250 in and
  over, by 5J's bands); F_tu and F_ty at L and LT, at the bases 5J gives (A and B, and S
  for the thick plate bands); E, Ec, G, μ and density. **6061-O** carries bend radii only:
  5J gives it no allowables and no physical constants.
* **5052:** O, H32 and H34; F_tu and F_ty at S-basis, L and LT where printed; E, Ec, G, μ
  and density.
* **Bend radii** for all six tempers from AC 43.13-1B Table 4-6, as ADR-0014 reads them.
* **Not shipped:** α (Q2), TO 1-1A-9's typical strengths (Q1), and anything from MMPDS,
  *Aluminum Standards and Data*, the *Aluminum Design Manual*, ASM or MatWeb.

### 9. The build order

1. **This ADR,** reviewed by S&R and accepted by the maintainer.
2. **The mechanism:** `PropertyDef`, `ConditionDef`, the two table kinds and the new bases
   in `core.refdata`, with the loader's checks. No data changes.
3. **The layer:** `caddcalc.libraries` with its contracts; `materials` and `gauges` and
   `REFERENCE_TABLES` moved there outright (pre-alpha: no shims), behaviour-neutral, the
   existing tables read through the new definitions.
4. **Reads:** `Method.reads`, its registration check, and the pickers' filter.
5. **The data:** the 6061 and 5052 values of §8, each through ADR-0014 §5's checklist.
6. **Structural members reads E** (ADR-0026's amendment): its material choice, E as its
   derived setting, `no_applicable_value` where a material has none.
7. **Plugins:** the `caddcalc.libraries` group, namespacing and collision checks.

## Consequences

* Reference data has one home any family can read, with typed definitions that catch a
  wrong unit or condition when a table loads.
* One more layer and its contracts to keep, holding two libraries at first.
* Sheet Metal's modules shrink to its domain and wording; its tables and readers move.
* A beam's E can come from the library, cited with its version, and still be typed.
* A plugin can add materials or catalogs without touching the project's data or code.
* The materials table's schema grows: conditions for direction and form, and two bases.
* The libraries, sections and units become a contract with outside callers, CouplerCADD
  first, so they change only by the public-surface rules.

## Alternatives considered

* **`caddcalc.calculators.libraries`, a subpackage with an independence contract:** no new
  layer, but data isn't a calculator, a plugin data pack would import the calculators
  package to register, and the boundary would be a convention inside a layer.
* **Materials in `core` (`core.materials`):** no new package, but core would hold churning
  data and stop being the mechanism (ADR-0003).
* **One table kind for property sets and catalogs:** forcing a gauge into a property set,
  or a material into a catalog, loses one of their lookups.
* **Latest-loaded wins, for a property with several sources:** silent, and order-dependent;
  every source is kept, the built-in's fills a derived field, and a check takes the
  conservative one (M4).
* **The picker filtered by the conditions chosen:** options would appear and disappear as
  a temper or thickness changed; it filters on whether a material has the property at all.
* **TO 1-1A-9's typical strengths beside 5J's:** declined (Q1).
* **α read from 5J's curves with a reading tolerance:** declined (Q2).
* **Gauges moved when a second family reads them:** declined (Q3); one rule for all
  reference data.
* **Renaming the built-in ids into a namespace:** unneeded, since only plugins carry one,
  and the `al:` prefix is already part of a built-in key.

## Revisit when

* A tabulated public-domain α is found (Q2), or a second basis for a property is wanted.
* A property needs a value form beyond bands and ADR-0014's radius ranges, such as a
  curve against temperature.
* Threads or fasteners are asked for, as catalogs.
* Saved sessions arrive, and a saved result must pin its library version (ADR-0013 §7).
