# ADR-0014: Materials and reference data for sheet metal (ADR-0013 phase 2)

* **Status:** **Accepted**; **phase 2a built** (gauge systems, 2026-10-17); **phase 2b
  built** (materials, 2026-10-17), its release sign-offs pending. The design as built is
  in the [Amendments](#amendments), which refine §1, §2, §3, and §5. The maintainer approved M1–M7 as
  recommended on 2026-10-17. This ADR supersedes parts of ADR-0013: decision A's "P
  derived from material" (M3), decision E for K and P (M2), and §11's phase-2 list (see
  Consequences).
* **Date:** 2026-10-17. Revised 2026-10-17 as built (structured result notes, and
  `Reference.scope` planned for phase 2); the decisions are unchanged.
* **Builds on:** ADR-0013 (domains and shared settings; §9 numeric intent, §11 phase 2,
  decisions A and E), ADR-0004 (provenance and verification), ADR-0005 (units, precision,
  and display rounding), ADR-0008 (licensing), ADR-0009 (packaging)
* **Research:** [materials-data-sources.md](../research/materials-data-sources.md) (Support &
  Review session, 2026-10-17), with full citations and its legal framing
* **Not legal advice.** The legal points below summarize research for planning. The
  project has no budget for a legal review, so the design stays inside what needs no
  legal judgment (§5, M7).

## Context

ADR-0013 reserved phase 2 for materials. A user picks a material and a gauge on the Sheet
Metal page, and the calculators use values that follow from that choice. Every shipped
value must carry a citation and a trust level (ADR-0004), and we may only ship what we
are allowed to redistribute (ADR-0008).

The research changed what phase 2 can promise.

1. **Gauge tables can be computed, not copied.**
   * The 1893 gauge statute (15 U.S.C. §206) is public domain. Its weights, divided by a
     steel density basis, give Manufacturers' Standard Gauge: 12 ga = 4.375 ÷ 41.82 =
     0.1046 in.
   * **The density basis is a choice, and we disclose it.** 41.82 lb/ft² per inch comes
     from MH29 (a cite-only fact); its AISI origin is unconfirmed. NBS Circular 391 uses
     40.80 instead. We use 41.82 because it reproduces MH29 Table 2. During research it
     also matched one vendor's galvanized 18 ga; that is reasoning only, and the vendor
     value never ships or appears in tests (§5.2). Each gauge system records its own
     basis and source.
   * NBS Circular 391 (public domain) adds the galvanized rule (+2.5 oz/ft²) and the AWG
     formula.
   * Spot checks match:
     * MH29 Table 2 at 12, 14, 16, 20, and 24 ga (Manufacturers' Standard), and at 16,
       20, and 22 ga (galvanized)
     * TO 1-1A-9 Table A-19 at a single value (20 ga). Its column is labelled "USSG
       (Revised)" but lists Manufacturers' Standard values, which is a naming trap.
2. **Commercial material data can't be redistributed.**
   * Every distributor, mill, CAD vendor (including bundled sample gauge tables), and job
     shop whose terms we could read restricts commercial reuse. Our Apache-2.0 license
     allows commercial use.
   * Several sites' terms couldn't be read. A few, such as Novelis, allow non-commercial
     reuse only, which doesn't fit Apache-2.0.
   * ASTM, the Aluminum Association, Machinery's Handbook, and The Fabricator are
     cite-only.
3. **US government handbooks are usable, but they describe aerospace bench practice.**
   * FAA AC 43.13-1B and FAA-H-8083-31B give minimum bend radius for aluminum.
   * USAF TO 1-1A-9 gives 2T for 1020/1025 steel, a conservative stand-in for mild
     cold-rolled steel, and values for 304.
   * MIL-HDBK-5J gives strengths, including A-basis (statistical) allowables. It was
     cancelled in 2003 and superseded by MMPDS, which is copyrighted and which we don't
     use.
   * Some disagree: 6061-T6 at 0.064 in is about 1–2T in AC 43.13 and about 2.5T in 31B.
     The 31B reading is pending a visual check of which column belongs to which alloy.
     Its chart also credits a Raytheon manual (a third-party origin), so warnings use
     AC 43.13.
4. **K-factor and the air-bend ratio P are not material properties.** They depend on the
   process (air bending, bottoming, coining), the tooling, the R/T ratio, the grain
   direction, and the material lot.
   * No source gives K per material. Sources we can cite imply starting values of about
     0.35 to 0.45: the FAA bend-allowance formula about 0.447, MH29 Eqs 32–34 about
     0.35–0.45, and EDD 0.4. The neutral axis approaches mid-thickness (K → 0.5) as R/T
     grows. Trade articles and a job-shop guide describe the same dependence on R/T and
     process (research §4; their figures aren't reproduced).
   * Published P varies widely between articles, even for the same aluminum alloy, and
     one fabricator's online calculator implies a ratio above all of them (research §5;
     figures not reproduced).
   * **Strength scaling doesn't predict P for aluminum.** A strength-scaling rule
     described in *The Fabricator* predicts a lower P for softer aluminum, but the same
     series publishes a higher figure for an annealed temper than for harder ones. For
     steels the result would also depend on whether a minimum or a typical strength is
     used. We saw the rule only in search summaries, and the publication's terms
     couldn't be read (§5.2).
5. **The legal position is an original compilation.**
   * **Copyright:** facts aren't copyrightable in the US (*Feist v. Rural*, 1991).
     Expert judgments, such as "recommended" radii or valuations, carry more risk
     (*CCC v. Maclean Hunter*, 2d Cir. 1994).
   * **Contract is the main practical barrier.** Website terms and standards licenses
     bind whatever copyright says (*ProCD v. Zeidenberg*, 7th Cir. 1996). That is why
     we don't take vendor values seen under their terms.
   * **EU database right:** it protects databases from qualifying (EU or EEA) makers. It
     bars extracting a substantial part, and also repeated, systematic extraction of
     insubstantial parts. The UK has an equivalent right.
   * **The safe approach:**
     * our own small selection and our own schema
     * public-domain or computed values
     * at most isolated cite-only facts
     * a citation on every value (attribution only; it grants no permission)
   * **Fair use is not our basis.**
     * Fair use (17 U.S.C. §107) is a US defense, weighed case by case. It is decided
       only if someone challenges a use, ultimately by a court, and even a winning
       defense costs money this project doesn't have.
     * It doesn't reliably override website terms; whether copyright law pre-empts such
       contracts is contested.
     * The EU has no general fair use. Its exceptions to the database right, such as
       illustration for teaching, are narrow and non-commercial.
     * Our educational purpose doesn't carry to downstream users, because Apache-2.0
       lets anyone reuse our files commercially, and fair use is judged per use.

     So we ship only what needs no defense (§5).
6. **A terminology trap.** In the FAA handbooks, "K" means the setback factor tan(θ/2),
   not the neutral-axis K-factor.

## Decision

### 1. A reference-data layer: built-in, versioned, cited

* **Format.** Reference data ships as TOML files inside the package, read with `tomllib`
  through `importlib.resources` (both standard library). Domain-specific tables live
  with their domain, e.g. `calculators/sheet_metal/data/gauges.toml` and
  `materials.toml`. Each file declares its sources once (title, edition, locator, URL,
  date accessed, license, and a third-party flag) and its values refer to them by id.
  The license field has no "vendor" value, so vendor data can't even be expressed.
* **Packaging.** A test loads every table through `importlib.resources`. Frozen builds
  (ADR-0009) must include the data files, so this goes on the packaging checklist, and
  the frozen build's smoke report counts the tables it loaded; a missing table would
  otherwise only show up in the shipped app.
* **Machinery in core.** Generic, standard-library code in `core` provides
  `ReferenceTable` (with a name and version) and `ReferenceValue`. A `ReferenceValue`
  holds:
  * a value in base units, plus the stated `TypedValue` (ADR-0013 §9) when the source
    states the value literally. A computed value such as 4.375 ÷ 41.82 has no typed
    text of its own, and inventing text from a float would break `TypedValue`'s
    self-consistency rule. A min/typical/max range is three such values.
  * a thickness band with inclusivity, following `Param`'s min/max pattern, looked up by
    band and **never interpolated across sources**. Band edges are in base units, and
    bands in one table don't overlap.
  * conditions: temper, finish, bend axis relative to the rolling direction, bend angle,
    process, and tooling
  * its basis: specification minimum, typical, A-basis, or rule of thumb
  * a `Reference` and the date accessed. `Reference` today has only a title, detail, and
    URL, so it gains optional structured fields: edition, locator (table, figure, or
    page), date accessed, and **scope**, the practice a source describes, e.g.
    "aerospace bench practice". Only the data-table validator requires them, and it
    requires a scope on any source a check uses; existing references and `to_dict` keep
    working. `describe_note` shows a reference's scope, so a note says how far its
    source applies.
  * its license: public domain, cite-only fact, or our own measurement
  * its trust level: verified derivation, handbook rule, specification guidance, or rule
    of thumb. This is a separate type from `Verification`, which rates *methods*
    (ADR-0004), and it gets a distinct name.
* **New dimension.** Strength needs a stress `Dimension` (ksi, MPa). Adding a dimension
  touches several unit tables, so a test checks that every dimension is covered by all
  of them.
* **Tests enforce what can be checked mechanically.**
  * Every source id resolves, and every source has a title, locator, access date, and
    known license; books also need an edition.
  * K and P are marked no higher than "rule of thumb".
  * Bands don't overlap.
  * §5.1's "not drawn substantially from one cite-only source" gets a mechanical stand-in:
    per table, at most N values whose only source is cite-only. The maintainer sets N
    when 2b's data is written; 2a's only cite-only value is the 41.82 basis.
  * Spot checks use isolated cited values as test data (§2).
  * What can't be automated stays on the human checklist: §5.2's terms, §5.3's embedded
    content beyond the third-party flag, and §5.6's re-checks. The fields make them
    reviewable.
* **Provenance.** A value that comes from a table reaches results as the **derived**
  source of ADR-0013, with `InputSource.reference` naming the table and its version, e.g.
  "12 ga, Manufacturers' Standard (nominal); Gauge systems, version 1". The per-entry
  citation (the statute and the MH29 basis) stays reachable through the table entry.
* **Derived values, added without breaking ADR-0013's surface.**
  * `DomainValues` carries one label for all its values, but derived values each need
    their own source. It gains a `derived` mapping (each value with its `InputSource`),
    empty by default; `values` keeps its one domain label.
  * Precedence is explicit, then domain values, then derived, then the default.
  * `DomainSettings` gains `set_choice()` and `clear_choice()`, and resolves choices
    through the domain's tables into `derived`.
  * `run()`'s signature doesn't change.
* **Structured result notes.** The GUI needs to style "no applicable value" apart from
  "radius too small", and tests need to assert which one appeared, so results carry
  structured notes. They landed in phase 1's close-out (ADR-0013 slice 7), before that
  surface was released:
  * `Result.notes` holds `Note`s (`core.notes`), each with a `NoteKind`, its text, its
    `references` (every source, when sources disagree, M4), and its `subjects`, the
    parameter or output keys it concerns.
  * The kinds are `warning` (something to check, such as a rule of thumb),
    `limit_exceeded` (past a limit a cited source states), `no_applicable_value` (no
    source covers the case), and `infeasible` (the inputs describe something that
    can't be made; the numbers are still shown).
  * A `limit_exceeded` note must cite at least one reference, so "limit" always means a
    cited limit. The minimum-radius checks below are the first to make them.
* **Formulas.** Gauge derivations (weight ÷ density basis, the coating rule, the AWG
  formula) run through `core.expr`, so they show their work and are tested like
  calculator steps (AGENTS rule 3).
* **No user files.** Under the session-only model there are no user or shop tables.
  Reading a shop table in, even read-only, would be a separate decision.

### 2. Phase 2a: gauge systems

* **Four named systems,** each stored as its *definition*, not a copied table:
  * Manufacturers' Standard (steel): the statute weights and the density basis
  * Galvanized: the statute weights plus the coating rule
  * US Standard 1893, labelled "as commonly used for stainless": the statute's
    approximate column. Vendor listings differ from this column at some gauges (14 ga,
    for example; vendor figures aren't reproduced), and A480 reportedly discourages gauge numbers (to be verified). Tables
    also round it differently: 12 ga is 4.375 ÷ 40 = 0.109375 in (7/64), which MH29
    Table 13 lists as 0.1093.
  * AWG: the formula
* **Every system records:**
  * its density basis or formula, with its source
  * its rounding and a "nominal" flag. The rounding is part of the system's published
    definition, not display rounding: Manufacturers' Standard 12 ga is
    4.375 ÷ 41.82 = 0.104615…, published as **0.1046 in**. The derived thickness is that
    nominal at the system's recorded precision, which is the standard's own stated
    value, so it can be held as exact text ("0.1046 in") in a `TypedValue`. It then
    equals the course default, and the golden results don't drift. The unrounded
    derivation is shown as work. Each system's precision rule cites its source; the US
    Standard column's precision is to be checked against the statute text.
  * its tolerance standard, as a citation:
    * A568 for uncoated steel sheet
    * A924 for coated (galvanized) sheet, which A653 references (to be verified)
    * A480 for stainless
    * B209 for aluminum, which points to ANSI H35.2 for tolerances (to be verified)
* **Tests:** a handful of spot-check values against MH29 Table 2 and TO 1-1A-9 Table
  A-19 only, never a reproduced table and never a vendor value.
* **Choices belong to the domain, not to calculators.** Every numeric path assumes
  numbers: `Param.check`, `run()`'s inputs, the formula symbols, `Result`, the CLI's
  NAME=VALUE parsing, and `DomainValues`. So material, gauge system, and gauge number
  are not calculator `Param`s:
  * core gains a separate spec type, `Choice` (key, label, and where its options come
    from), and `Domain` gains a `choices` field
  * the Sheet Metal page resolves a choice into **derived** numeric values for the
    existing params, so calculators, the CLI, and formulas stay numeric
  * options can depend on another choice (system → numbers in 2a, material → temper in
    2b). That is designed in now, so 2b doesn't redo it.
  * a calculator-level categorical `Param` waits until a calculator truly needs one,
    such as a gauge-lookup calculator
  * choices get their own validator, separate from `Domain.validate`, because a choice
    may need a default where a setting may not
* **A bare gauge number can't be expressed.** The gauge is one compound choice (system
  plus number, e.g. option key "msg:12"), so the rule is structural rather than a check.
  Option keys are public identifiers (AGENTS rule 5). Options list only defined entries,
  so a choice can't silently fall back to a default.
* **The CLI is unchanged.** ADR-0013 §7 gives the CLI no settings, so a CLI user passes
  T. A gauge-lookup command could come later.
* **On the Sheet Metal page,** choosing a system and a gauge fills thickness as a
  **derived** value, e.g. "0.1046 in (12 ga, Manufacturers' Standard, gauges v1)".
  * Typing a thickness breaks the link by precedence alone: a typed (domain) value
    beats a derived one, and clearing it restores the link. No extra link state.
  * Range errors name a derived source the way they name a domain one, e.g. "from 12 ga,
    Manufacturers' Standard (gauges v1) is …".
* **Aluminum defaults to decimal thickness entry.** AWG is offered but isn't the default,
  because aluminum is ordered by decimal thickness.

### 3. Phase 2b: materials

* **Starter set:** 5052-H32, 6061-T6, mild cold-rolled steel (CS), and 304 annealed (2B).
  Galvanized and hot-rolled pickled and oiled (HR P&O) ship as gauge plus base-steel
  notes only, until we find a source for them.
* **Minimum-radius warnings** are checks, not inputs. They run as a calculator-declared
  result check (amended in phase 2b.3, see [Amendments](#amendments)) over the resolved R
  and T and the chosen material, and add structured notes to the `Result`, so no
  calculator's compute step needs the material:
  * aluminum: AC 43.13 Table 4-6, labelled "aerospace bench practice"
  * mild steel: 2T from TO 1-1A-9's 1020/1025 entry, labelled as a conservative stand-in
  * 304: TO 1-1A-9, after a manual check of the table
  * Where sources disagree, warn at the **larger** radius and cite every source (M4).
  * Whenever a referenced minimum-radius check applies, the phase 1 rule-of-thumb
    warning (inside radius below the thickness) is dropped, so the two can't contradict
    each other. It still appears where no check applies.
  * **No applicable value is said aloud, never silent.** When no source covers the
    case, the app says so, with a `NoteKind.NO_APPLICABLE_VALUE` note. Examples: a
    thickness outside the table's band, an unlisted temper, a 180° hem against 90°
    tables, and galvanized or HR P&O, which have no source. Silence would read as "OK".
* **Strength** (stored now; used later for tonnage):
  * MIL-HDBK-5J for aluminum. A1008 stays unset.
  * 304: MIL-HDBK-5J, which covers it in a footnote to the AISI 301 table (Table
    2.7.1.0(b), p. 2-223); the values are to be verified. The A240 minimum we've seen
    came only through vendor pages, so it can't ship (§5.2). The fallback is the
    maintainer reading A240 in a legitimately accessed copy, if its license permits
    citing one isolated fact.
  * every strength value records its basis: specification minimum, typical, A-basis, or
    rule of thumb
  * tonnage must use the upper value, and strength checks the minimum. 304's typical
    value also came only from a vendor bulletin, so 304 tonnage waits for a source
    that passes §5.
* **K-factor and P** follow decisions M2 and M3. They are never shown as one confident
  value, and never marked verified.

### 4. Terminology

The glossary separates the neutral-axis **K-factor** from the FAA handbooks' setback
factor "K" = tan(θ/2). Help text that cites an FAA source says which one it means.

### 5. Release checklist for reference data (in place of a legal review)

The maintainer and the review session check every public release that adds or changes
reference data, phase 2a included. A release ships only if every item holds.

1. **Sources (copyright).** Every value is one of:
   * public domain
   * computed from a public-domain definition or a published formula
   * our own measurement
   * an isolated fact cited from a book or standard consulted in a legitimate copy, such
     as the 41.82 basis from MH29

   No value set is drawn substantially from a single cite-only source, and no table's
   layout is copied.
2. **Online terms and license agreements (contract).** Nothing comes from a website
   whose terms of use restrict reuse or couldn't be read, or from a document whose
   license agreement forbids it. This excludes The Fabricator for now, because its terms
   couldn't be read: nothing from Benson ships, not even an isolated fact in help text,
   until they can.
3. **Embedded third-party content.** Values that a government document credits to
   someone else are treated as cite-only. Examples:
   * the Raytheon chart and the TM Technologies chart (©1997) in 31B
   * the Aluminum Association values footnoted in MIL-HDBK-5J, such as 5052 H36/H38
4. **Safety rules hold.**
   * Where sources disagree, every check and warning uses the conservative value (M4).
   * Every strength used in a calculation states its basis. Tonnage uses the upper
     value and strength checks the minimum; for 304 the two differ widely.
   * A case with no applicable value is reported, not passed silently (§3).
5. **Liability labels.** Apache-2.0 already disclaims warranty and liability (sections 7
   and 8), and results already carry the app's disclaimer. Phase 2 adds:
   * gauge-derived thickness labelled **nominal**, with "check the material's
     specification or measure before cutting"
   * every warning labelled with its scope, e.g. "aerospace bench practice", from the
     `scope` field of the `Reference` it cites (§1)
6. **Currency.** Every value records its edition and access date. Superseded sources
   are flagged and re-checked at each release: for example, MIL-HDBK-5J was cancelled in
   2003, and TO 1-1A-9's newer revisions haven't been read.
7. **Corrections and removal.** The contributor docs invite anyone to report a wrong or
   rights-encumbered value. We fix or remove it promptly, and the citation on every value
   makes it traceable.

## Decisions by the maintainer

Approved on 2026-10-17, each as recommended. The alternatives stay on record.

| | Question | Recommended | Alternatives |
|---|---|---|---|
| M1 | Phasing | 2a gauge systems first; they are fully sourceable, high-confidence, and exercise all the new machinery: the reference layer, packaged data files, `Choice`, per-value derived sources, and provenance. Then 2b, materials, which adds data, checks, and the stress dimension. | Both at once |
| M2 | Revisit ADR-0013 decision E for K | Material choices drive only **material facts** live: gauge → thickness, minimum-radius warnings, and strength. K stays a user input. The material offers a **labeled starting value** (e.g. "0.447: FAA, aluminum bench forming"), applied only when the user clicks, with a prompt to calibrate by test bend. Once applied it is the user's own (domain) value, but it keeps its citation. | Keep E as approved (K derived live from the material); or offer no K suggestions at all |
| M3 | Whether to suggest P | **No P suggestion for now.** P stays a user input, the course's 0.156 stays the V-die default, and the help prompts a test bend. Revisit only if Benson's rule can be read first-hand under terms that pass §5.2. | (a) Strength scaling for steels only, stating the UTS basis, once the rule is verified and its terms pass §5.2; aluminum doesn't follow it. (b) A cited min/median/max range per material. Not advised: it draws a value set from one cite-only source, which the §5 checklist excludes |
| M4 | Sources that disagree | Show the range and every source. Checks and warnings use the conservative value. Never average. | Pick one preferred source per value |
| M5 | License of our data files | Apache-2.0, the same as the code: one license, with values attributed per entry. Public-domain values stay public domain. | CC0 for our compilation (most permissive); or CC BY 4.0 (requires attribution) |
| M6 | Starter material set | 5052-H32, 6061-T6, mild CR (CS), and 304 2B; galvanized and HR P&O as gauge plus notes. | A smaller set (aluminum only) or a larger one (wait for more sources) |
| M7 | Legal review | **None (not affordable).** The design ships only what needs no legal judgment, and the §5 checklist gates every public release of reference data, 2a included. | If a later feature needs something §5 excludes, look for free help first (e.g. a law-school IP clinic) rather than relaxing the checklist |

## Consequences

* The app can name exactly where every number came from, down to the table version, and
  how far to trust it.
* Gauge confusion, a real source of wrong parts, is designed out: a gauge is never
  accepted without its system, and each system discloses its density basis.
* The app doesn't pretend to know a shop's K-factor or die ratio. It suggests, labels,
  and asks for a test bend.
* Phase 2 adds the `Choice` spec type and the reference-data machinery to core, both
  standard library only. Calculators, the CLI, and formulas stay numeric.
* The packaging checklist gains the data files, with a test that loads them.
* Every public release of reference data runs the §5 checklist. Some useful data stays
  out until a source passes it: cited P ranges, recommended-radius tables, anything from
  The Fabricator, and 304 tonnage.
* ADR-0013 is marked "superseded in part by ADR-0014" at:
  * decision A: P is no longer derived from material (M3)
  * decision E: K and P are no longer live derived values (M2)
  * §11's phase-2 list: choices are domain-level rather than a calculator parameter
    kind, and "one active gauge table" becomes one compound gauge choice
* §11's "domain-level default bend method" is deferred to the ADR-0010 default-method
  question; it isn't part of phase 2.

## Alternatives considered

* **Shipping vendor or CAD-tool tables:** their terms forbid it.
* **Interpolating between sources:** this creates values no source states.
* **Material-driven K and P as live values:** this suggests a precision no source
  supports (M2).
* **Strength-scaled P for all materials** (the first draft's M3): it doesn't match the
  published aluminum figures, and the rule hadn't been read first-hand (Context 4).

## Amendments

### 2026-10-17: implementation clarifications for phase 2a

Accepted with the phase 2a plan; the decisions above are unchanged.

* **Source kind (§1, §5).** Each source declares its `kind`: book, standard, statute,
  government document, article, or website (`PublicationKind`). A book or a standard
  must name its edition, which makes that rule mechanically checkable. A source that
  credits its content to a third party (`third_party = true`) must be licensed as a
  cite-only fact (§5.3).
* **Bands and conditions wait for phase 2b (§1).** Thickness bands and conditions
  (temper, finish, bend axis, and so on) arrive with the data that needs them, so 2a
  adds no code for them. `ReferenceValue` holds a value in base units, its sources, its
  basis, its trust level, and the stated `TypedValue` when a source states the value.
* **Nominal precision (§2).** A standard's stated precision, such as Manufacturers'
  Standard 12 ga published as 0.1046 in, is data, not display rounding. It is applied in
  one place, `core.refdata.nominal()`, which takes the value in the unit the standard
  states and a `decimal` rounding mode, because systems differ (half-up, or truncation).
  This is the one exception to ADR-0005's display-only rounding, recorded in the
  guidelines (§2.7).
* **A basis for nominal values (§1).** `Basis` gains `nominal_definition`, for a value
  taken from a published definition, such as a gauge thickness.
* **Formulas live in code (§1).** Derivation expressions, such as weight ÷ density
  basis, live in the domain module and are reviewed and tested like calculator formulas
  (AGENTS rule 3). The TOML holds constants and definitions only.
* **No gauge by default in 2a (§2).** In phase 2a no gauge is selected by default, so
  thickness is entered as a decimal. The aluminum rule needs a material choice and
  moves to phase 2b.
* **The cite-only cap is per table (§1, §5.1).** Each table's `[table]` header sets
  `cite_only_cap`. For the 2a gauge table it is 1: the 41.82 density basis. Phase 2b
  sets its own with the maintainer.
* **Table schema.** A table has a `[table]` header (`name`, `version`,
  `cite_only_cap`), its `[[source]]` list, and domain content that its module reads.
  Unknown keys are refused, so a typo can't pass as an omission.

### 2026-10-17: the gauge choice and the nominal caution (maintainer, phase 2a)

* **D1: one compound gauge choice (§2).** The gauge is one `Choice` whose option keys
  name the system and the number, e.g. `"msg:12"`, so a bare gauge number can't be
  expressed. Each `Option` carries a `group`, the system, so a front end can show two
  levels. Truly dependent choices (`depends_on`) arrive in phase 2b, with material →
  temper.
* **D5: results carry the nominal caution (§5.5).** A `DerivedValue` may carry a `Note`,
  and `run()` adds it to the result whenever that derived value is actually used, not
  when a typed or explicit value overrides it. It is a warning whose subjects are the
  parameter keys and whose reference is the table. One note is added however many
  inputs derive from the same choice.
* **As built in `core.choices` and `core.domain`:**
  * `Choice(key, label, help, default)`: a choice may have a default option, which is
    why choices have their own check (`Domain.validate_choices`).
  * `Option(key, label, group)`. Option keys are public and stable, and follow
    `group:item` in lowercase letters, digits, and underscores.
  * `ChoiceResolver`, a protocol on `Domain.resolver`: `options(choice)` and
    `derive(selections)`.
  * `DerivedValue(value, source, stated, note)`, whose source must be a derived one.
  * `DomainValues.derived`, empty by default. `DomainSettings.set_choice()`,
    `clear_choice()`, and `choice()`, and `for_domain()` fills `derived` through
    `Domain.derived()`, which refuses a value for a key that isn't a setting or one
    outside the setting's range.
  * Precedence: explicit, then a set domain value, then a derived value, then the
    default. A range error names a derived source the way it names a domain one.
  * `nominal()` takes a `Fraction` (or a float at its exact binary value) and rounds by
    exact rational arithmetic, so a value exactly halfway rounds as the standard says.

### 2026-10-17: table schema hardened after review (phase 2a)

These replace the per-table cap and the float input of `nominal()` recorded above.

* **Schema version.** `[table]` declares `schema = 1`; a table in an unknown schema is
  refused. The domain module declares its content keys, and any other top-level key is
  refused, so a misspelt `[[sytem]]` fails loudly.
* **Kind and license agree (§5.1).** A public-domain source must be a statute or a
  government document, or state its `public_domain_basis` (e.g. "published before
  1930"). A book or a standard is a cite-only fact unless it states that basis.
* **Online terms are recorded (§5.2).** An article or website needs a `url`, a
  `terms_url`, the date its terms were checked (`terms_checked`), and
  `terms_outcome = "permits_reuse"`; anything else is refused. So a site whose terms
  couldn't be read can't be entered at all.
* **A defining source per value.** Each `ReferenceValue` names the one source its
  number comes from, separate from the sources that corroborate it. The value's license
  is its defining source's.
* **The cite-only cap is per source.** A cite-only source declares `cite_only_cap`, the
  number of values it may define; the gauge table's MH29 basis has 1. A code-level
  ceiling, `MAX_CITE_ONLY_PER_SOURCE` (1), bounds every cap. Raising it takes a code
  change and an amendment here.
* **Data is tied to its version.** A table's digest, a hash of its parsed content, is
  pinned per name and version in the tests, so changing data without bumping the
  version fails.
* **`nominal()` takes exact input only.** It accepts a `Fraction` or a `Decimal` and
  refuses a float, because some exact ties, such as US Standard 26 ga at 0.01875 in, sit
  just below the tie as floats. A value with no exact form, such as an AWG diameter, is
  computed as a `Decimal` at a stated working precision.

### 2026-10-17: dependent choices and derived provenance (maintainer, phase 2a)

These replace, in the gauge-choice entry above, the deferral of `depends_on` to phase 2b,
the resolver's `options(choice)`, and the wording of the derived note's subjects.

* **Derived provenance is required.** A `DerivedValue`'s source must name its table and
  version (`reference`), and `Domain.derived()` refuses a value whose source names
  another domain. Neither is filled in silently: a resolver that omits one has a bug,
  and the check fails as soon as the value is derived.
* **Dependent choices.** `Choice.depends_on` names the choices whose selections decide
  its options, as a temper depends on a material. The resolver's
  `options(choice, selections)` receives them.
  * Registration checks only the static parts: choice keys, that each parent is another
    declared choice, and that there is no cycle. Options are checked when they are
    computed; a malformed or repeated option key, or an option without a label, is a
    definition error.
  * Choices resolve in dependency order (`Domain.ordered_choices()`). Each takes the
    option the user chose if it is offered, else its default if that is offered, else
    nothing. A dependent choice's default applies only where its parents offer it; an
    independent choice whose default it doesn't offer is a definition error.
  * `set_choice()` accepts only an option offered under the current selections. When a
    selection changes, each dependent selection still offered is kept and the rest are
    cleared, so a change is never refused. `DomainSettings.cleared_choices()` names the
    ones cleared, so the GUI can announce them (2a.4).
* **Clear all restores each choice's default,** not no selection. The gauge has no
  default.
* **The derived note names its inputs.** Its subjects are the keys of the parameters
  that took the derived value, merged into one note when several did. A result carries
  a note only through a value that is used, so every `DerivedValue` a caution applies
  to carries the note itself.
* **Identifiers (Q3).**
  * Gauge option groups: `msg` (Manufacturers' Standard), `galv` (galvanized), `uss`
    (US Standard), and `awg`.
  * Phase 2b normalizes a designation into an option item by lowercasing it and turning
    `-`, `.`, and spaces into `_`, e.g. `al:6061_t6`, `ss:304_2b`.
  * A temper stays a separate, dependent choice; an option key never has a second colon.

### 2026-10-17: publications apart from sources (maintainer, phase 2a)

These replace, in the schema-hardening entry above, the source fields, the per-source
cap, and the rule that a statute or government document is public domain without a
stated basis. The schema changed before any table shipped, so it stays `schema = 1`.

* **A publication is declared once.** A table lists each work it cites as a
  `[[publication]]`: `id`, `kind`, `title`, `edition`, `url`, `license`,
  `public_domain_basis`, the online terms (`terms_url`, `terms_checked`,
  `terms_outcome`), `third_party`, and `cite_only_cap`. Each `[[source]]` cites a place
  in one: `id`, `publication`, `locator`, `accessed`, `scope`, and `detail`.
  * Kind, license, terms, and the cap belong to the publication, so citing a book in
    several places can't multiply its cap. The cap is counted per publication, under
    `MAX_CITE_ONLY_PER_PUBLICATION` (1), renamed from `MAX_CITE_ONLY_PER_SOURCE`.
  * A value still names one defining source, whose publication gives its license.
  * Two publications with the same title and edition are refused. They are compared
    casefolded, with whitespace and punctuation removed, so spelling variants of one
    work can't stand as two.
* **Every public-domain publication states its basis,** statutes and government
  documents included, e.g. "17 U.S.C. §105". A basis on a publication that isn't public
  domain is refused.
* **Public-domain hosts are allowlisted.** A test over the shipped tables requires each
  public-domain publication's url to be on a US government or military host (`.gov`,
  `.mil`) or a named mirror (everyspec.com, for DoD documents). A new host fails CI
  until someone adds it to the test on purpose. The allowlist is a tripwire, not a
  ruling: the basis states the claim, and a state `.gov` work needs its own, since
  17 U.S.C. §105 covers federal works only. The US Standard statute's url is the
  official one at uscode.house.gov, not a private mirror.
* **Own measurements are their own kind.** `PublicationKind.own_measurement` takes the
  `own_measurement` license, and no other kind does.
* **What the validator can't check.** It can't tell whether a value's defining source
  really states that value, or whether two differently worded editions are one work.
  Both stay with the release checklist (§5).
* **Correction to the identifiers above.** Phase 2b's material options name the
  designation without a temper, e.g. `al:6061` and `ss:304`. The temper is its own
  dependent choice, keyed by its material, e.g. `temper:6061_t6` or `temper:5052_h32`.
  The example `al:6061_t6` was wrong.

### 2026-10-17: declared parents and derived-note subjects (maintainer, phase 2a)

These refine the dependent-choices entry above.

* **A resolver sees only the parents a choice declares.** `options()` receives the
  selections of the choices in `depends_on` and no others, so the declaration is a
  fact. A choice can't read a parent it doesn't declare and then lose its option
  silently when that parent changes.
* **A cleared choice says what it fell back to.** `cleared_choices()` returns
  `ClearedChoice(key, outcome)`, where the outcome is `"default"` or `"none"`, so the
  GUI can say "reset to its default" or "cleared".
* **Only `run()` names a derived note's subjects.** A `DerivedValue` whose note already
  has subjects is refused.
* **A kept dependent may be offered under another parent selection.** A dependent option
  is kept wherever the parents' new selections still offer it, including when a parent
  falls back to its default. So it may survive under a different parent selection than
  the one it was chosen under, e.g. an O temper chosen under one alloy, kept when the
  material falls back to a default alloy that also offers O.

### 2026-10-17: the gauge table as built (maintainer, phase 2a)

These settle the open items of §2 for the four gauge systems.

* **The data.** `caddcalc/calculators/sheet_metal/data/gauges.toml` ("Gauge systems",
  version 1) holds each system's definition, never a copied thickness table: the
  statute's weight column, the cited constants, and each system's range, published
  precision, and tolerance citation. The formulas live in `sheet_metal/gauges.py`, which
  evaluates every thickness exactly (a `Fraction`, or a `Decimal` at 40 digits for AWG)
  and states it with `nominal()`.
* **Its sources.**
  * 15 U.S.C. §206, the weights, read in the official GPO text (2024 edition) at
    govinfo.gov. uscode.house.gov returned server errors when this was checked, so the
    url is GPO's; both are official, and the private mirror isn't used.
  * NBS Circular 391: the 40 lb/ft² per inch wrought-iron basis, the galvanized
    coating rule, and the AWG definition.
  * Machinery's Handbook, 29th ed.: the 41.82 lb/ft² per inch steel basis, its one
    cite-only value.
* **Ranges and precision.** Manufacturers' Standard 3–38 and galvanized 8–34, both at 4
  decimals rounded half up; US Standard 0000000–38 at the statute's exact decimals; AWG
  0000–40 at 4 decimals rounded half up, and 5 below 0.0100 in.
* **Galvanized 32 ga ships as computed.** The definition gives 0.013450… in, 0.0135 at
  4 decimals; Machinery's Handbook Table 2 lists 0.0134, though every other gauge it
  lists matches. 32 ga isn't a spot check.
* **Tolerance citations, by designation only.** A568 for Manufacturers' Standard; A924
  for galvanized, to which A653 conforms; A480 for US Standard; B209 with ANSI H35.2 for
  AWG, as aluminum sheet. The B209 → H35.2 link is confirmed from referenced-document
  listings, not from ASTM's own page.
* **Withdrawn from §2:** "A480 reportedly discourages gauge numbers". It wasn't
  confirmed; restore it only if someone reads it in a legitimately obtained copy.
* **The caution.** A result that uses a gauge's thickness carries "Nominal thickness;
  check the material's specification or measure before cutting." Its references are
  the table and the system's tolerance standards, since the note sends users to the
  specification.
* **The choice.** The Sheet Metal domain offers `gauge`, with no default. Option keys
  are the system and the size, e.g. `msg:12`, `uss:0000000`; a multi-zero size reads as
  Machinery's Handbook writes it ("7/0 ga", "4/0 AWG"), and `GaugeSystems.key()` accepts
  either form. The Sheet Metal page offers it in 2a.4.
* **Formulas shown and evaluated agree.** Each formula is also kept as the expression
  users will see (`FORMULAS`). A test evaluates that expression for every gauge and
  requires the same stated thickness as the exact evaluation.
* **Correction to the identifiers above.** The example `ss:304_2b` is dropped: 2B is a
  finish, not a temper, and how to model a finish is a phase 2b question.

### 2026-10-17: printed works, editions, and the cap across tables (maintainer, phase 2a)

These refine the publications entry above.

* **A printed public-domain work is named on purpose.** The host-allowlist test treats a
  public-domain publication with no url as off the list, unless the test names it by
  table and publication id, with a comment on why it is public domain. None ships.
* **Editions compare by their leading number.** An edition that starts with a number is
  that number in the duplicate check, so "29", "29th", and "29th ed." are one edition.
  Any other edition compares loosely, like the title.
* **The cap holds across tables.** Each `TableSpec` says how its domain module builds the
  table's values (`values`). A test counts the values each cite-only work defines across
  every shipped table, by its loose title and edition, against
  `MAX_CITE_ONLY_PER_PUBLICATION`.

### 2026-10-17: one formula string, evaluated exactly and shown (maintainer, phase 2a)

This replaces, in the gauge-table entry above, the formulas kept twice.

* **`core.expr.evaluate_exact`.** It uses the same parser and allow-list as `evaluate`,
  so one expression is both evaluated and shown.
  * Arithmetic is exact rational arithmetic (`Fraction`), and a decimal literal is read
    as written.
  * A power with a non-integer exponent alone is computed as a `Decimal` to the stated
    `digits`, then carried on exactly. A whole exponent above 1000 is refused.
  * A float or bool input is refused, as are functions and `pi`, which have no exact
    value.
* **Each gauge formula exists once,** as its expression in `gauges.FORMULAS`; the Python
  evaluators are gone. The float agreement test now holds `evaluate_exact` against
  `evaluate` for every gauge, at its system's precision.
* **A derived value shows its work.** `DerivedValue.work` is an optional `Step`, whose
  value must equal the derived value. When an input takes the value, `run()` gives the
  step that input's symbol and places it ahead of the calculator's own work.
  * `Step` moves to `core.steps` and gains `substitution`: the shown values of the
    expression's symbols, when they aren't the calculator's.
  * A gauge's work reads T = (w + c) / 16 / B = (70 + 0) / 16 / 41.82 = 0.1046 in, and
    its note says how the exact value was stated, e.g. "0.1046150167… in before
    rounding to 4 decimal places". The front ends show that note from 2a.4.

### 2026-10-17: the corrections path and the gauge table's citations (maintainer, phase 2a)

These settle release-checklist item 7 and refine the gauge-table entries above.

* **Corrections (§5.7).** CONTRIBUTING.md has a "Reporting a wrong or rights-encumbered
  value" section, and `.github/ISSUE_TEMPLATE/reference_value.md` asks for the table and
  version, the value or option key, what's wrong, the evidence, and any rights concern.
  Both promise to fix or remove a value promptly. The README and the sheet-metal user
  guide link to it.
* **The caution points to the standard.** Each system's caution reads, e.g., "Nominal
  thickness; mill tolerances apply (see ASTM A568/A568M, 2025, rev. a). Check the
  material's specification or measure before cutting." The pointer is built from the
  tolerance publications, so each designation is written once, as a title and an
  edition.
* **Tolerance scopes say only what the abstracts confirm.** A568: general requirements
  for carbon and HSLA steel sheet (A1008, A1011). A924: general requirements for hot-dip
  metallic-coated sheet (A653). A480: general requirements for flat-rolled stainless,
  with dimensional-tolerance annexes. ANSI H35.2: its title. B209, 2021 rev. a, is the
  latest revision seen, as of 2026-10-17.
* **The statute's url is pinned to the 2024 edition** (`year=2024`), matching its
  recorded edition.
* **The US Standard label keeps its scope**, e.g. "12 ga, US Standard 1893, as commonly
  used for stainless; practice varies (nominal)".
* **Version bumps start with the first public release.** The gauge table hasn't been
  released, so these changes keep it at version 1 and re-pin its digest. From the first
  release on, any change to a table's data bumps its version.

### 2026-10-17: a copied derived value keeps its caution (maintainer, phase 2a)

* **An explicit input can carry a note.** `run(explicit_notes=...)` gives some explicit
  inputs a note, such as the caution of the derived value an input was copied from.
  `run()` adds it like a derived value's note, naming the inputs that carry it, and
  merges it with the same note from a derived value. A note for a key that isn't an
  input, or one that already has subjects, is refused. This is how the calculator page
  keeps the caution on a copy of a gauge thickness (review item M3).

### 2026-10-17: the gauge picker (maintainer, phase 2a)

* **The settings page.** A choice whose options have groups shows two boxes, the group
  (the system) and the option (the number); changing the group clears the option. A
  choice without a default starts at "None", so thickness is typed. A setting's derived
  value shows as its placeholder, and under it with its source, caution, and work; a
  typed value overrides it by precedence, and clearing restores it. Choices a change
  cleared are announced, with what each fell back to.
* **Calculator pages (review M3).** A derived value is a family value: it shows,
  inherits read-only, and copies on untick exactly like a set one. The copy is named
  "copied from" the derived value's source and carries its note into results
  (`run(explicit_notes=...)`), until the user types a new value. The run gets the
  family's set and derived values minus the keys the calculator overrides.
* **Work notes.** The app and the CLI show a step's note under formula steps too, so a
  derived value's "before rounding" line appears with its work.

### 2026-10-17: exact evaluation bounded, and work shown in its own unit (maintainer, phase 2a)

These refine the one-formula-string entry above; they replace its exponent limit.

* **Values are bounded, not just exponents.** `evaluate_exact` refuses any value whose
  numerator or denominator would pass `MAX_EXACT_BITS` (100,000 bits). It checks every
  operation's result, and estimates a whole power's size before computing it, so nested
  powers, products, and sums can't run away; `((10 ** 1000) ** 1000) ** 1000` is refused
  at once.
* **Zero to a power.** A negative exponent is a division by zero; a positive one gives
  0; and `0 ** 0` is 1, as in `evaluate` and Python's own power.
* **Work in its own unit (KI-005).** A derived value's expression yields its own unit,
  such as inches for a gauge, whatever the display unit. `Step.expression_unit` names it,
  and the work shows the value in it, then in the display unit:
  T = (w + c) / 16 / B = (70 + 0) / 16 / 41.82 = 0.1046 in = 2.6568 mm. It must be a
  unit of the step's dimension, on a formula step.
* **JSON lists both keys for every step.** `substitution` maps the formula's symbols to
  the text shown for them, not to numbers, and `expression_unit` names the unit; each is
  `null` for an ordinary step.

### 2026-10-17: gauge-table citations and labels after review (maintainer, phase 2a)

These refine the corrections-path and gauge-picker entries above.

* **Standards are cited by designation only,** with no url: the ASTM store urls are
  removed rather than unverified ones added.
* **ANSI H35.2 is cited at its current edition, 2024,** found on the ANSI webstore. Only
  the citation changes; no H35.2 content ships.
* **Each system's label names its material,** as US Standard's already did:
  "Manufacturers' Standard, steel sheet", "Galvanized, coated steel sheet", and
  "AWG (Brown & Sharpe), nonferrous". Results name it in the derived value's source.
* **The wheel doesn't change a choice.** A choice's boxes take the focus only by click or
  tab, and ignore the mouse wheel, so scrolling past them can't change a gauge unseen.
* The table stays at version 1 and its digest is re-pinned; it hasn't been released.

### 2026-10-17: the work shows the stated value; inputs and digits bounded (maintainer, phase 2a)

These refine the bounded-evaluation entry above.

* **A derived value's work shows its stated value.** The work rounded the value in its
  expression's unit to the display decimals, so US Standard 12 ga read "= 0.1094 in
  (exact, as the system states it)", contradicting its own note and the stated
  0.109375 in. `Step.stated` now carries the value as its source states it, and the work
  shows that text, then the display-unit conversion: "= 0.109375 in = 2.7781 mm". A
  stated value must name the expression's unit and equal the step's value. JSON lists
  `stated` for every step, `null` when unused.
* **Inputs are bounded too.** An input past `MAX_EXACT_BITS` is a `CalculationError`, and
  is refused before it is built, so a huge `Decimal` costs nothing.
* **Digits are capped.** `digits` above `MAX_EXACT_DIGITS` (1000) is refused before any
  work.
* The gauge table is unchanged; its digest is the same.


### 2026-10-17: the stress dimension (maintainer, phase 2b.1)

* §1's stress dimension is built as ADR-0005's amendment describes: base unit MPa, display
  in ksi with inch lengths and MPa with metric ones (the maintainer's decision on flag 7
  of the 2b plan), with no separate stress control.
* The coverage tests that already ran over every `Dimension` now also check that a bare
  number reads in the display unit.

### 2026-10-17: bands, conditions, and per-parent defaults (maintainer, phase 2b.2)

These build in core what §1 and the 2a clarification "Bands and conditions wait for
phase 2b" deferred. The materials table that uses them, and its TOML shape, come with
its data in 2b.4.

* **`Band`** (`core.refdata`): a range in base units with included or excluded ends,
  following `Param`'s pattern, and the dimension it measures. `contains()` looks a value
  up; nothing interpolates between bands. A single listed point is a band whose ends are
  equal and included.
* **`ReferenceValue` gains `band`, `conditions`, and `quantity`.** Conditions are the case
  a value is for, as text keyed by lowercase identifiers, such as the material and temper
  option keys and the bend-angle case; they're kept read-only. `quantity` names what the
  value is, such as a minimum radius or a tensile strength, so one table can hold several
  quantities, and a min/typical/max range is three quantities.
* **"Bands in one table don't overlap" now means one series:** the values of one
  quantity, from one source, under one set of conditions. Within a series,
  `check_values` refuses overlapping bands, a mix of banded and unbanded values, and
  bands of different dimensions, so a lookup in one source finds at most one value.
  Different sources for the same case may overlap. *Why:* where sources disagree, every
  one is shown and the larger governs (M4; the maintainer's decision D1 takes 6061-T6
  from two sources at once), which the per-table wording would forbid.
* **`Option.default`** (the maintainer's decision on flag 2 of the 2b plan): a resolver
  may mark one offered option as the default, so a dependent choice's default can follow
  its parents, such as each material's single temper. A choice takes the option chosen
  for it, else `Choice.default` where offered, else the marked option. Marking more than
  one is a domain bug (`SpecError`). *Why:* `Choice.default` is one static key, which
  can't name a different temper for each material. An auto-select rule (a lone option is
  taken) was rejected, because its meaning would change when a material gains a second
  temper.
* **The cite-only cap counts reference-data values** (the maintainer's decision D7).
  §5.1's cap counts the values a table defines, and any value the app offers to apply,
  which therefore comes from a table, where the cap sees it; a button that computed a
  cited value in code would evade the cap. The coefficients in a method's formula, such
  as the course method's Machinery's Handbook equation, are part of the method, cited and
  rated with it (ADR-0004, ADR-0010), and aren't counted. So MH29's K values (Eq 33 and
  34) appear only as citations in the K-factor help, for the user to type, and
  `MAX_CITE_ONLY_PER_PUBLICATION` stays 1.

### 2026-10-17: result checks, selections, and applied values (maintainer, phase 2b.3)

The maintainer accepted these on flags 3 and 8 of the 2b plan. They are core additions;
`run()`'s signature is unchanged.

* **Checks are calculator-declared result checks.** §3 called the minimum-radius warning
  "a post-run domain check". It is a `ResultCheck` that a calculator lists in
  `Calculator.checks`; `run()` calls each after compute, with the run's context and the
  domain's selections, and a check may add notes through `ctx.note` (so subjects are
  checked and a limit-exceeded note cites its limit) but never steps, inputs, or
  outputs, which `run()` refuses. *Why:* the calculator, not the domain, knows which of
  its methods take R and T, so V-die opening and Cone can simply not declare it (flag 4),
  and a run without settings, such as the CLI's, still gets the checks that need none.
  The phase 1 inside-radius warning moves into the same check in 2b.6, so a referenced
  check and the rule of thumb can't both speak; a note compute had already added could
  not be withdrawn by a later domain check.
* **`DomainValues.selections`** holds the selection in effect for each choice, which
  `DomainSettings.for_domain()` fills, so a check sees the chosen material. Compute never
  sees selections: formulas stay numeric (§2).
* **Applied values keep their citation (M2).** `DomainSettings.set()` takes an `origin`,
  the `Reference` a value was applied from, and an optional `note`, such as a test-bend
  prompt; `DomainSettings.origin()` returns both as a `ValueOrigin`. The value is the
  user's own domain value (`SourceKind.DOMAIN`), and its source carries the citation as
  its `reference`, which `describe_source` words as "Sheet Metal settings, starting value
  from FAA-H-8083-31B, p. 4-63"; the input's row already names the K-factor. The note
  reaches results whenever the value is used, as a derived value's does. Typing over the
  value, clearing it, or Clear all drops the origin and the note. A note without an
  origin, or one with subjects, is refused.

### 2026-10-17: the materials table as built (maintainer, phase 2b.4)

`sheet_metal/data/materials.toml`, version 1, loaded and checked by
`sheet_metal.materials`. It follows the materials data brief's rows and the maintainer's
decisions D1–D10 and the 2b plan's flags.

* **Materials and keys (flag 1).** `al:5052` (H32), `al:6061` (T6), `cs:a1008` (mild
  cold-rolled, CS), `cs:a653` (galvanized), `cs:a1011` (hot-rolled, pickled and oiled),
  and `ss:304`, labelled "304, annealed (2B finish)": the finish is part of the material,
  not a choice. The carbon steels are named by their specification, as names only. Each
  temper is an option key keyed by its material (`temper:5052_h32`, `temper:6061_t6`,
  `temper:304_annealed`), so a second temper can be added without renaming; the carbon
  steels each have one, "As supplied" (2b.3b, below). Each material lists
  the gauge systems it is ordered by, for 2b.6's gauge-and-material warning.
* **Minimum radii are stated as their sources state them:** a multiple of T, a range of
  multiples, or a radius in inches, at the source's own listed thicknesses or bands.
  * 5052-H32: AC 43.13-1B Table 4-6. 6061-T6: Table 4-6 and TO 1-1A-9 Tables A-31/A-32,
    both kept, so 2b.6 can take the larger at each thickness (D1).
  * Mild steel: TO Table 2-15's 2T for 1020/1025, labelled a conservative stand-in for
    A1008 CS, from 0.016 to 0.187 in (D4).
  * 304: TO Table 2-16's ½ Hard 2T, labelled the conservative stand-in, with the 2015
    edition's generic annealed figure in its note (D3). Its bands are 0.012–0.051 in
    inclusive, over 0.051 to 0.090 in, and 0.190–0.250 in (flag 6); the gap has no
    value.
  * No steel or stainless value comes from the 2020 Tables A-31/A-32 (D9).
  * Galvanized and HR P&O have no rows. They state why in `radius_note`, which the loader
    requires of a material without rows.
* **Listed thicknesses become bands in one place** (D4): `listed_bands()` gives each
  listing the band `(previous + 2%, this + 2%]`, the first `[−2%, +2%]`, so a sheet
  within 2% of a listing reads there and one between listings reads at the next one up.
  The loader holds every row non-decreasing with thickness, which makes the next one up
  never the less conservative reading, and refuses listings whose 2% overlap. Explicit
  bands, such as Table 2-16's, are used as stated.
* **Values and their identity.** Each band gives one `ReferenceValue` per quantity:
  `min_radius` (a radius), `min_radius_t` (one multiple), or `min_radius_t_low` and
  `min_radius_t_high` (a range's bounds); `f_tu_l`, `f_tu_lt`, `f_ty_l`, and `f_ty_lt`;
  and `k_start`. Conditions name the material, the temper, and the bend angle the source
  states (`90` or `not_stated`).
* **`Basis.RECOMMENDED_MINIMUM`** is new, for a least value that published practice
  recommends, such as a minimum bend radius. *Why:* `SPEC_MINIMUM` means a property a
  material specification guarantees, which a bend radius from an advisory circular isn't.
  Radius rows are trusted as specification guidance, and strengths as handbook rules.
* **Strengths** are MIL-HDBK-5J's, stored with their basis: S-basis as
  `SPEC_MINIMUM`, and 6061-T6 at A-basis only (D5). MIL-HDBK-5J is cited knowingly as a
  cancelled source (D6; the release record says so). Mild steel takes the AISI 1025
  annealed row as a stated stand-in (flag 10), which replaces §3's "A1008 stays unset";
  304's note says its values are for AMS 5513 while 2B sheet is commonly bought to
  A240/A480.
* **K starting values:** FAA-H-8083-31B's stated 0.445 for the aluminums, with its note
  that the formula implies 0.4475, and EDD5's 0.4, its one cite-only value, for the
  materials the brief names. The loader marks both as rules of thumb whatever the table
  says. MH29's values are cited only in the K-factor help (D7, D8).
* **The 2015 edition of TO 1-1A-9** is declared for its notes only, its generic annealed
  stainless row and its bending practice, and defines no value.

### 2026-10-17: the material and temper choices (maintainer, phase 2b.5)

* The domain's choices are the gauge, the material, and the temper, which depends on the
  material. `SheetMetalResolver` combines the gauge resolver and `MaterialResolver`;
  each answers its own choices from its own table, and only the gauge derives a value.
* A material with one temper marks it as the default (`Option.default`, flag 2), so
  choosing the material selects it, and a material change moves it to the new
  material's temper without announcing a cleared choice. A temper the user chose, which
  the new material doesn't offer, is cleared and announced.
* A material derives no setting value (M2). It reaches results only through
  `DomainValues.selections`, for 2b.6's check.

### 2026-10-17: the minimum-radius check as built (maintainer, phase 2b.6)

`sheet_metal.checks.BendCheck`, a result check that *Bend allowance & deduction* and *Flat
length of a formed segment* declare (flag 4). V-die opening and the cone declare none.

* **Where a source covers the case,** the inside radius is checked against the larger
  minimum of every source that lists the thickness (D1), with a range held to its upper
  bound (D2). A radius equal to the minimum passes, within a relative 1e-9, so a radius
  typed as the minimum isn't flagged for its last bit. A radius below it gets a
  limit-exceeded note that states each source's value as the source does, with its
  listing and any stand-in label (D3), and cites every source and its scope. A zero
  minimum, 5052-H32 up to 0.032 in, allows a sharp bend.
* **Where only one source lists the thickness,** that source is used, and a
  no-applicable-value note names the one that doesn't reach it (flag 5).
* **No applicable value is said aloud,** each in its own note: a material with no source
  (galvanized and HR P&O, with the table's `radius_note`, which names the coating risk
  for galvanized); a material and temper no source lists; a bend past 90° at any end,
  which covers hems (D10; up to 90° takes the 90° value); and a thickness no source lists,
  with each source's listing, which covers Table 2-16's gap and mild steel's stop at
  0.187 in (D4).
* **The rule of thumb moved into the check.** An inside radius below the thickness gets
  the phase 1 warning, word for word, only where no referenced check applies: no
  material, or any no-applicable-value case above. Because checks run after compute, it
  now follows the calculator's own notes (the KI-013 angle warning, the K-factor warning,
  "Not makeable") instead of preceding them; without settings, the CLI's notes are
  otherwise unchanged.
* **Bending practice** (TO 1-1A-9, 2015, paras 2-239 and 2-240): form across the grain
  where possible, and bend a test piece first. It is noted whenever a referenced check
  applies, pass or fail, since grain direction is no lookup key in any source. Its text
  and source are the table's `[practice]` entry, added before the table's first
  release, so it stays version 1 with its digest re-pinned.
* **The gauge and the material (flag 9).** When the thickness in use is the chosen
  gauge's, and the gauge's system isn't one the material is ordered by (the table's
  `gauges` per material), a warning names both and suggests the decimal thickness. A
  thickness typed over the gauge doesn't depend on its system, so it isn't warned
  about. It is a warning, never a block.

### 2026-10-17: review fixes to the core and the materials data (maintainer, phase 2b.3b)

Support & Review's review of 2b.1–2b.3 found three Mediums and two Lows. The maintainer's
decisions on them, and on the 2b.4–2b.6 questions, are built here. Where they differ from
the entries above, these replace them.

* **An overridden applied value (M1).** A calculator field that overrides a family value
  drops its key from the settings' origins, as from its values and derived values; the
  page showed "has origins of unset" before. A copy made by unticking "Use Sheet Metal
  value" keeps the applied value's origin, as a copy of a derived value keeps its
  caution: results credit it as "copied from Sheet Metal settings, starting value from
  …" and carry its note until the user types over it.
* **A check changes nothing in place (M2).** Before the checks run, `run()` copies the
  inputs, outputs, steps, notes, and symbols. After each check they must be equal, except
  that notes may gain new ones at the end; a note the run already has is refused as a
  check's bug. A check that raises becomes `SpecError("<id>: check <name> failed: …")`
  from its exception. Notes come in a fixed order: those carried by the inputs, then
  compute's, then the checks'.
* **Series and lookups (M3).** A series is now a quantity, a source, the conditions, and
  the basis (`ReferenceValue.series`), so A-basis and B-basis values could coexist; D5
  ships A-basis only. An unbanded value covers every thickness, so it is its series' only
  value. `ReferenceValue.key`, the series and the band, identifies a value in its table.
  Lookups match conditions exactly, so within a table every value of a quantity names the
  same condition keys, or the table is refused. Each table declares its quantities
  (`TableSpec.quantities`, passed to `load_table` and `parse_table`), and a value of an
  undeclared one is refused. A shipped-table test checks that every condition naming a
  choice, such as a material or temper, names an option the domain offers. The gauge
  table's values gain quantities and conditions to match: `constant`, by name, and
  `thickness`, by gauge. Its data and digest are unchanged.
* **Tempers are keyed by their material (L1),** with Q3's rule: `temper:5052_h32`,
  `temper:6061_t6`, `temper:304_annealed`. A material change can't carry a temper across:
  a chosen temper the new material doesn't offer is cleared, the new material's default
  is selected, and the change is announced. Every material now has a temper, so every
  radius and strength value names one: the carbon steels each have one, "As supplied"
  (`temper:a1008_as_supplied`, `temper:a653_as_supplied`, `temper:a1011_as_supplied`),
  the brief's alternative to no temper. The examples in the entries above now use these
  keys.
* **D7 in code (L2).** A `ValueOrigin` names its table entry: the table's name and
  version and the `ReferenceValue` itself, whose `key` identifies it, with the citation of
  its source. `ValueOrigin.of(table, value, note)` builds one. `DomainSettings.set()` takes
  it as `origin` and accepts it only when the entry is a value of one of the domain's
  tables (`Domain.tables`, checked by `Domain.check_origin`), cites that entry's source,
  and gives the value being set. So nothing can be applied without a table entry. This
  replaces 2b.3's `origin` and `note` arguments. `KStart.entry` is the entry the K
  buttons will apply.
* **Bending practice appears only beside a limit-exceeded note,** not on passing bends,
  so results don't carry a standing warning. The Sheet Metal page's material facts (2b.7)
  will show it whenever the chosen material has a referenced check.
* **Accepted as built:** the rule of thumb now follows compute's notes; the gauge warning
  fires only while the thickness in use is the gauge's, with the table's mapping (msg:
  A1008 and A1011; galv: A653; uss: A1008, A1011, and 304; awg: the aluminums); and the
  `[practice]` entry at version 1. The materials table stays version 1, unreleased, with
  its digest re-pinned.

### 2026-10-17: short titles for citations (maintainer, phase 2b.7a)

* A `[[publication]]` may give a `short_title`, e.g. "FAA-H-8083-31B", and its sources'
  references carry it. `Reference.short` is the short title and the locator, or the full
  citation where there is no short title.
* Source labels and note texts name a citation by its short form: "Sheet Metal settings,
  starting value from FAA-H-8083-31B, Ch. 4, Step 4, printed p. 4-63, …", and the
  minimum-radius notes' "TO 1-1A-9 gives …". The full citation stays in the references,
  in JSON (`Reference.to_dict` gains `short_title`), and in a note's list of sources.
  *Why:* the full citation made an input's source line several lines long. This replaces
  2b.6's rule of naming a publication by its title up to the first comma.
* Every shipped publication has one. (Corrected in 2b.7c: the gauge table, already
  released, takes version 2.) Both tables stay version 1 with their digests
  re-pinned; for the gauge table, already released, the change is citation metadata
  only, and its release record says so.

### 2026-10-17: what a domain tells about its selections (phase 2b.7b)

* **`Domain.details`**, a `SelectionDetails`, tells a front end what the selections mean
  beyond the values they derive: `facts(selections)`, such as a material's minimum-radius
  rule, strengths, and notes, and `starting_values(selections)`, the cited values the
  user may apply. The sheet-metal resolver provides both (2b.7). *Why:* the window builds
  every settings page from its domain, and knows no domain's data; a material-facts block
  or K buttons written for sheet metal in the window would break that.
* **A `Fact`** is a heading, text, its references, and quantities in base units: each
  `{}` in the text takes the next quantity, shown in the display units, so a strength
  reads in ksi or MPa as the length preference sets it. `Domain.facts()` refuses a fact
  whose places and quantities don't match.
* **A `StartingValue`** is a setting key, the value as its source states it, its
  `ValueOrigin` (the table entry and the note results carry), and the label a front end
  offers it by. `Domain.starting_values()` checks each against the domain's settings and,
  through `check_origin`, its tables, so a starting value that couldn't be applied is a
  domain bug, found when it is offered.

### 2026-10-17: the materials GUI as built (maintainer, phase 2b.7)

* **Facts and starting values come from the domain** (`Domain.details`, 2b.7b): the
  sheet-metal resolver gives the chosen material's facts and K starting values, and the
  window shows any domain's the same way. The settings page shows a **Facts** row under
  the choices, hidden while there are none, with each fact's sources by their short
  form and scope. Strengths are quantities, so they show in ksi or MPa as the length
  preference sets.
* **The bending practice shows in the facts** whenever the chosen material has a
  referenced check, and in results only beside a limit-exceeded note (2b.3b).
* **K starting values are buttons under the K-factor field,** offered per material:
  FAA-H-8083-31B's 0.445 for the aluminums and EDD5's 0.4 for the four named materials.
  A click sets the value with its `ValueOrigin`, so the field's help names the starting
  value's source and repeats its test-bend prompt, and results carry the prompt as a
  warning while the value is in use. The prompt's text is the materials module's
  (`starting_value_note`), not the window's. Typing over the value drops both. MH29's values
  stay in the help text (D7).
* **The temper box offers no "None"** when the material marks a default: choosing
  "None" would only select the default again. A choice whose own default is offered
  behaves the same way.
* **Notes are styled by kind on calculator pages.** A limit-exceeded note's text uses
  the new `text_limit` role, and the fields it concerns get an `outline_limit` border; a
  no-applicable-value note's fields get a dashed `outline_no_value` border, which reads as
  "unchecked". Warnings and "Not makeable" keep `outline_note`. A field several notes
  concern takes the strongest: limit, then note, then unchecked. The palette test holds
  the new roles to the contrast minimums.
* **The settings page scrolls,** since a material's facts and the settings' help can
  outgrow the window.

### 2026-10-17: review fixes to citations and the check (maintainer, phase 2b.7c)

Support & Review's review of 2b.3–2b.3b: no High, two Mediums, four Lows; the data
matched the rendered pages value for value. These replace the entries above where they
differ.

* **The gauge table is version 2.** It was released at version 1, and by the rule
  above, version bumps start at the first public release, so any content change after
  it, even 2b.7a's citation metadata, takes a new version; otherwise "Gauge systems,
  version 1" would name two contents. Its values are unchanged, and its release record
  says so. The materials table is unreleased and stays version 1.
* **Remarks aren't citations (M1).** A `[[source]]` may give a `remark`, for reviewers,
  such as where an earlier edition has the same values. It is kept as
  `TableSource.remark` and never rendered. `detail` is now only a sub-locator, such as a
  chapter or a step, and a citation renders its locator before its detail. Short titles
  carry an edition where the table cites more than one, or a dated update, e.g. "AC
  43.13-1B (2024 ed. update)" and "TO 1-1A-9 (2020 Change 3)". Note texts and labels use
  the short title and locator, e.g. "AC 43.13-1B (2024 ed. update), Table 4-6, p. 4-17",
  and FAA's locator is now "p. 4-63", so the applied K reads "starting value from
  FAA-H-8083-31B, p. 4-63". The full citation, its scope, and its detail stay in the
  references, describe_note's list of sources, and JSON.
* **The check states its scope (M2, §5.5).** A limit-exceeded note reads "The inside
  radius is below the recommended minimum for 6061-T6 aluminum in aerospace bending
  practice (AC 43.13-1B (2024 ed. update), Table 4-6, p. 4-17; TO 1-1A-9 (2020 Change
  3), …) at this thickness: …". Each `[[min_radius]]` row names its `practice`, so the
  scope comes from the data, and the facts use the same words. The user guide says the
  sources are aircraft-repair and USAF/NAVAIR practice for 90° bends, and that
  press-brake production may differ.
* **Partial coverage is a warning (L1):** the check still applies, through the sources
  that cover the thickness.
* **The gauge warning goes by the source (L2).** A result check sees each input's
  source, read-only (`Context.sources`, filled by `run()`), and the gauge-and-material
  warning fires only when the thickness was derived from the gauge table, not when a
  typed thickness happens to equal the gauge's.
* **An applied K for another material (L3).** When the K-factor in use is a starting
  value applied for other materials than the chosen one, a warning says which it was
  given for and asks for a test bend.
* **The practice note cites the current edition (L4):** TO 1-1A-9, 17 Nov 2016 with
  Change 3, p. 2-80, ¶2.18.1.2c and ¶¶2.19.1–2.19.1.1, as Support & Review read it. The
  2015 edition stays only for the generic annealed stainless row.

### 2026-10-17: short references in notes, and copied K values checked (maintainer, phase 2b.7d)

* **`describe_note` names each source by its short form** (`Reference.short`) with its
  scope, since a note's text already names its sources inline. The full citations stay in
  the note's references and in JSON; the CLI's text output has no separate reference list.
  The 6061-T6 limit line at 0.063 in shrinks from about 1,060 characters to 791.
* **A calculator's copy of an applied K is checked like the family value.** The copy's
  explicit source carries the applied value's citation as its `reference`, so the bend
  check's warning for a K starting value given for other materials (2b.7c, L3) fires for
  the copy too. `InputSource.reference` may now be set on an explicit source for this.

### 2026-10-17: phase 2b as built (maintainer, phase 2b.8)

Phase 2b is built: the materials table, the material and temper choices, the
minimum-radius check, and the Sheet Metal page's facts and K starting values. The
release record is `docs/dev/research/release-checklist-materials-v1.md`, awaiting its
two sign-offs; the gauge table's version 2 awaits the review session's re-verification.
The maintainer's decisions, and where each is built:

| Decision | As built |
|---|---|
| D1. 6061-T6: the larger of TO's radius and AC's upper bound, both shown; Raytheon cited at most | Both rows ship; `BendCheck` takes the larger at each thickness and cites both. Fig 4-124 isn't shipped. |
| D2. A range warns below its upper bound and shows whole | `RadiusValue.minimum` uses the upper bound; the note and the facts show the range. |
| D3. 304 annealed takes Table 2-16's ½ Hard 2T, labelled, with A-16's ≈1t in the note | Shipped with its stand-in label; the 2015 edition is cited in the note only. |
| D4. Within ±2% of a listing, that listing; else the next one up; outside, no value; mild steel stops at 0.187 in | `listed_bands`, with every row held non-decreasing. |
| D5. No B-basis; 6061-T6 at A-basis only | `Basis` has no B-basis; a series includes its basis, so one could be added. |
| D6. MIL-HDBK-5J used deliberately though cancelled | Recorded in the release record, item 6. |
| D7. The cap counts reference-data values; MH29's K in help only | The 2b.2 amendment; `Domain.check_origin` means only a table entry can be applied. |
| D8. Both MH29 K values cited in help | In the K-factor help, to type. |
| D9. Don't report TO's 2020 column error; never source steel from A-31/A-32 | Steel and stainless come from Tables 2-15 and 2-16 only. |
| D10. Past 90° and hems: no value; up to 90°, the 90° value | `MAX_ANGLE`, and a no-applicable-value note naming the angle. |
| Flags 1–10 of the 2b plan | Keys `cs:a1008`, `cs:a653`, `cs:a1011`, `al:5052`, `al:6061`, `ss:304`; `Option.default`; calculator-declared result checks on the two bend calculators; one-source coverage noted; Table 2-16's bands; stress in ksi or MPa by the length unit; applied values with their origin; the gauge-and-material warning by source; both stand-ins disclosed. |

### 2026-10-17: the final review's Lows (maintainer, phase 2b.7e)

Support & Review's review of da31e0c..914432d found no High or Medium; §5 passes for the
materials table, and the gauge table's version 2 is re-verified. Its Lows, as built:

* **A copy of a gauge's thickness keeps the gauge warning (L5).** As for a copied K
  (2b.7d), the copy's explicit source carries what it was copied from, here the gauge
  table as its reference, so the gauge-and-material warning fires for the copy, and a
  thickness the user types still doesn't trigger it.
* **Choice boxes don't widen the settings page (L6).** A box sized itself to its
  longest option, such as the US Standard gauge system's, so the page could ask for more
  width than the window had. Every choice box is now sized to 24 characters, and its open
  list still shows each option whole.
* **The limit note names its sources once in its text (L7).** The parenthetical list of
  sources after the practice is gone: each source is named where it gives its value, and
  the list of sources with their scope follows the note. The 6061-T6 line at 0.063 in is
  671 characters.
* No table data changed.

### 2026-10-18: *Machinery's Handbook*'s 31st edition (maintainer)

* The citations move from the 29th edition (2012) to the 31st (Industrial Press, 2020),
  by the maintainer's decision. The formulas and values are the same, so no golden value
  moves. This ADR's MH29 references above record what was checked then, and stay as
  written; the current locators are:
  * the course formula, Eqs (32)–(34), and the angle rule: p. 1421 (MH29 pp. 1347 and
    1351); the worked example is now Fig. 13 (MH29's Fig. 12)
  * Table 13, the V-die bend deduction 1.67·B·G and its gauge column: p. 1422
  * the 41.82 lb/ft² per inch basis and Table 2: p. 2706 (MH29 p. 2608). Table 2 is now
    titled "Sheet Metal Gages in Approximate Decimals of an Inch", with the same values at
    12, 16, 20 and 24 ga, and lists 32 ga galvanized as MH29 did
  * the shift from AWG to decimals for aluminum and copper: p. 2707 (MH29 p. 2609)
* The gauge table becomes version 3: citation metadata only, with the cap still one
  value. Its record is in `docs/dev/research/release-checklist-gauges-v1.md`, for Support
  & Review and then the maintainer to sign.
* MH31's new Table 20, under the section heading "Sheet Metal Gauge Sizes" and printed
  as "Sheet Metal Gauge Conversion Cart" (p. 1453), isn't cited: its inch and
  millimetre columns disagree in places, and its stainless column isn't the steel
  Manufacturers' Standard Gage (`docs/dev/research/materials-data-sources.md`).

### 2026-10-19: notes in JSON's schema 1 (ADR-0024 E-4)

`Note.to_dict` is removed with `Result.to_dict`. A note in `formatting.result_json` keeps
its `kind`, `references` (each `Reference.to_dict`, which stays, with its scope and
short title) and `subjects`; its `text` and `detail` are filled as shown, in the run's
output set, as the window shows them, and each of its `quantities` gives its value in
base units and as shown. "Existing references and `to_dict` keep working" above means
`Reference.to_dict`.

### 2026-10-28: "No user files" and saved preferences (ADR-0025)

§1's "No user files" stands for reference data. Once ADR-0025 is accepted the app saves
one file, its preferences: how the app looks and behaves, never a family setting, a
material, a gauge or a table (ADR-0025 M3). User or shop tables, even read-only, remain
a separate decision, as §1 says.

### 2026-11-29: one materials library for every domain (ADR-0026)

With ADR-0026 accepted (2026-11-29):

* **The materials table is the app's, not Sheet Metal's.** Its entries are materials;
  each domain reads the properties it uses. Structural members (ADR-0026) is its second
  reader. Where the table and its module live once two domains read it is settled in
  the slice that first adds a structural property.
* **E (and G) join it later,** each value through §5's release checklist: public-domain
  sources such as MIL-HDBK-5J, never MMPDS, which is copyrighted. Until then a beam
  check takes E as an input with its source (ADR-0026 §3, §5).
* **An allowable stress never joins it:** it depends on the design code and method, not
  only on the material, so it stays an input with its source.
* The phase-2 schema, the precedence rule and the derived-value provenance stand.

### 2026-11-29: the shared libraries' home and schema (ADR-0027, proposed)

Once ADR-0027 is accepted, this ADR's reference data moves and grows:

* **Its home:** `materials.toml` and `gauges.toml`, their loaders and `REFERENCE_TABLES` move
  from Sheet Metal into the new `caddcalc.libraries` layer (ADR-0027 §1, §3; Q3 moves the
  gauges now). Sheet Metal keeps its domain, choices, checks and wording. This settles
  where the table lives, which the amendment above left open.
* **Typed definitions in §1's mechanism:** `core.refdata` gains `PropertyDef`,
  `ConditionDef` and two table kinds, a property set and a catalog; the loader checks every
  value's property, unit, conditions and basis against them (ADR-0027 §2).
* **§1's `Basis`** gains `B_BASIS` and `S_BASIS`, MIL-HDBK-5J's terms.
* **§3's materials** gain conditions for product form and grain direction (L, LT), beside
  temper and the thickness band, and the data of ADR-0027 §8: 6061's T4/T451 and
  T6/T62/T651 strengths, 5052's O, H32 and H34 at S-basis, and E, Ec, G, μ and density, all
  from MIL-HDBK-5J; AC 43.13-1B's bend radii for all six tempers. 6061-O keeps bend radii
  only. No α (Q2) and no TO 1-1A-9 typical strength (Q1).
* **M4 stands** for every library: all sources shown, checks on the conservative value.
* **An allowable stress still never joins.**
