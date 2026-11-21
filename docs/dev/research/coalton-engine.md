# A Coalton calculation engine: evaluated, not adopted (2026-11-21)

The question: should the calculator's formulas run in a typed Coalton engine, beside or
instead of the Python one? A prototype plan of 2026-11-02 proposed testing it on the bend
allowance. CouplerCADD has since built a Coalton solver core and a Coalton linear algebra
library, which answer most of the plan's unknowns. This note records the decision.

## What CouplerCADD's work measured

From [couplercadd-solver-core](https://github.com/inmymoonsuit/couplercadd-solver-core)
(main deb0ded) and [coalton-linalg](https://github.com/inmymoonsuit/coalton-linalg)
(main 7f33e5f, v0.13.1), and their lanes' records, on the maintainer's Windows desktop
with SBCL 2.6.10:

* **Why it exists there: speed.** The same drag step in Python and numpy grows from
  milliseconds to seconds and minutes as a coupled group grows; the core stays in
  milliseconds. The library is sparse and dense numerical linear algebra.
* **How it's attached:** its own repository, pinned by commit; reached through a pipe
  with a versioned greeting; Python stays the reference, generates the core's fixtures,
  owns every tolerance, and takes back any step the core can't prove. The core is
  optional and, at the time of writing, measured but not yet called.
* **Costs:** a saved SBCL executable is ready in 42–56 ms, but is 73.6 MB with the
  compiler (13–19 MB zipped); SBCL commits about 232 MB at start; SBCL faults on a long
  path, so the toolchain is reached through a short junction; Windows only so far.
* **Licences:** SBCL (public domain, with some BSD and MIT notices), Coalton and
  coalton-linalg (MIT) are compatible with this project's Apache-2.0.
* **What caught defects there:** numerical checks against exact references and planted
  faults. A wrong sign on a derivative was caught by numbers, not by the type checker.

## Decision

**Keep the calculation engine in Python.** Nothing here needs Coalton's speed: the
formulas are closed-form and take microseconds. An engine would roughly double the
packaged download (the app is about 75 MB, 28 MB zipped), add a process of about 230 MB,
a second runtime for every platform, and an ADR undoing the dependency-free core
(ADR-0003). The one benefit left to test, static typing of units and arguments, is
narrow beside the units registry and per-field units the app already checks at run time
(ADR-0019, ADR-0024), and unproven. The 2026-11-02 prototype plan is shelved.

**Adopted instead:** CouplerCADD's verification method, in Python: every formula step
checked against an exact reference, with planted faults (ADR-0004, amendment of
2026-11-21).

## Revisit when

A calculator family needs real numerical solving that pure Python can't do fast enough:
constraint-driven layouts, frame or truss analysis, large least-squares fits. Then pin
coalton-linalg or the solver core as CouplerCADD does (Python the reference, the engine
optional, a hand-back when it can't answer), with an ADR. None of today's calculators or
the roadmap's next families (tolerancing, fasteners, piping offsets) is in that class.
