/-!
# Logic.Kernel.Sound: General Theory of Sound Statutory Bodies

A self-contained, zero-Mathlib Lean 4 formalization of logical soundness for
a body of statutory rules, duties, definitions, and stated legislative intent,
inspired by `lexifina/lean-us-law`'s `Logic/Kernel/Sound.lean` and extended
with amendment monotonicity theorems.
-/

namespace Logic

/-- A rule covering cases satisfying `cond` and prescribing an outcome `out`. -/
structure Rule (Case Out : Type) where
  citation : String
  words    : String
  cond     : Case → Prop
  out      : Case → Out

/-- A duty imposed on cases satisfying `when`, satisfied when conduct meets `meet`. -/
structure Duty (Case : Type) where
  citation : String
  words    : String
  when     : Case → Prop
  meet     : Case → Prop

/-- A set of statutory definitions constraining interpretations `Term → Val`. -/
structure Defs (Term Val : Type) where
  admissible : (Term → Val) → Prop

/-- A statutory body of rules, duties, definitions, and stated purpose. -/
structure Body (Case Out Term Val : Type) where
  rules  : List (Rule Case Out)
  duties : List (Duty Case) := []
  defs   : Defs Term Val := ⟨fun _ => True⟩
  intent : Case → Out → Prop := fun _ _ => True

section Properties
variable {Case Out Term Val : Type}

/-- Two rules clash on case `c` if both apply and assign distinct outcomes. -/
def Contradiction (rules : List (Rule Case Out)) : Prop :=
  ∃ r1 ∈ rules, ∃ r2 ∈ rules, ∃ c : Case, r1.cond c ∧ r2.cond c ∧ r1.out c ≠ r2.out c

/-- Consistency: no case receives two conflicting outcomes. -/
def Consistent (rules : List (Rule Case Out)) : Prop :=
  ∀ r1 ∈ rules, ∀ r2 ∈ rules, ∀ c : Case, r1.cond c → r2.cond c → r1.out c = r2.out c

/-- Completeness on domain `dom`: every case in `dom` is covered by at least one rule. -/
def Complete (rules : List (Rule Case Out)) (dom : Case → Prop) : Prop :=
  ∀ c : Case, dom c → ∃ r ∈ rules, r.cond c

/-- A gap is a domain case uncovered by any rule. -/
def Gap (rules : List (Rule Case Out)) (dom : Case → Prop) : Prop :=
  ∃ c : Case, dom c ∧ ∀ r ∈ rules, ¬ r.cond c

/-- A dead rule can never apply to any case. -/
def Rule.Dead (r : Rule Case Out) : Prop :=
  ∀ c : Case, ¬ r.cond c

/-- An impossible duty applies to some case where it cannot be met. -/
def Duty.Impossible (d : Duty Case) : Prop :=
  ∃ c : Case, d.when c ∧ ¬ d.meet c

/-- A rule is faithful to stated intent if its prescribed outcome is permitted whenever it applies. -/
def Rule.Faithful (r : Rule Case Out) (intent : Case → Out → Prop) : Prop :=
  ∀ c : Case, r.cond c → intent c (r.out c)

/-- An inverted rule produces an outcome contradicting stated intent on some applicable case. -/
def Rule.Inverted (r : Rule Case Out) (intent : Case → Out → Prop) : Prop :=
  ∃ c : Case, r.cond c ∧ ¬ intent c (r.out c)

/-- Satisfiability of statutory definitions (no paradox). -/
def Defs.Satisfiable (d : Defs Term Val) : Prop :=
  ∃ env, d.admissible env

/-- Determinacy of statutory definitions (at most one admissible meaning, no open circle). -/
def Defs.Determined (d : Defs Term Val) : Prop :=
  ∀ env1 env2, d.admissible env1 → d.admissible env2 → env1 = env2

/-- Soundness of a statutory body on domain `dom`. -/
structure Body.Sound (B : Body Case Out Term Val) (dom : Case → Prop) : Prop where
  consistent : Consistent B.rules
  complete   : Complete B.rules dom
  live       : ∀ r ∈ B.rules, ¬ r.Dead
  meetable   : ∀ d ∈ B.duties, ¬ d.Impossible
  defined    : B.defs.Satisfiable
  determined : B.defs.Determined
  faithful   : ∀ r ∈ B.rules, r.Faithful B.intent

/-- Tagged witness of any logical fault breaking soundness. -/
inductive Body.LogicFault (B : Body Case Out Term Val) (dom : Case → Prop) : Prop where
  | contradiction (h : Contradiction B.rules)
  | gap           (h : Gap B.rules dom)
  | dead          (r : Rule Case Out) (hr : r ∈ B.rules) (h : r.Dead)
  | unmeetable    (d : Duty Case) (hd : d ∈ B.duties) (h : d.Impossible)
  | paradox       (h : ¬ B.defs.Satisfiable)
  | circular      (h : ¬ B.defs.Determined)
  | inverted      (r : Rule Case Out) (hr : r ∈ B.rules) (h : r.Inverted B.intent)

theorem Body.LogicFault.unsound {B : Body Case Out Term Val} {dom : Case → Prop}
    (f : B.LogicFault dom) : ¬ B.Sound dom := by
  intro hs
  cases f with
  | contradiction h =>
    rcases h with ⟨r1, hr1, r2, hr2, c, h1, h2, hne⟩
    exact hne (hs.consistent r1 hr1 r2 hr2 c h1 h2)
  | gap h =>
    rcases h with ⟨c, hdom, hnone⟩
    rcases hs.complete c hdom with ⟨r, hr, hrc⟩
    exact hnone r hr hrc
  | dead r hr hdead =>
    exact hs.live r hr hdead
  | unmeetable d hd himp =>
    exact hs.meetable d hd himp
  | paradox h =>
    exact h hs.defined
  | circular h =>
    exact h hs.determined
  | inverted r hr hinv =>
    rcases hinv with ⟨c, hrc, hnot⟩
    exact hnot (hs.faithful r hr c hrc)

/-- Completeness of the fault taxonomy: a statutory body is sound iff it has no logic fault. -/
theorem Body.sound_iff_no_fault (B : Body Case Out Term Val) (dom : Case → Prop) :
    B.Sound dom ↔ ¬ B.LogicFault dom := by
  constructor
  · intro hs hf
    exact hf.unsound hs
  · intro hno
    refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
    · intro r1 hr1 r2 hr2 c h1 h2
      by_cases heq : r1.out c = r2.out c
      · exact heq
      · exact False.elim (hno (.contradiction ⟨r1, hr1, r2, hr2, c, h1, h2, heq⟩))
    · intro c hdom
      by_cases hex : ∃ r ∈ B.rules, r.cond c
      · exact hex
      · exfalso
        apply hno
        apply Body.LogicFault.gap
        exact ⟨c, hdom, fun r hr hrc => hex ⟨r, hr, hrc⟩⟩
    · intro r hr hdead
      exact hno (.dead r hr hdead)
    · intro d hd himp
      exact hno (.unmeetable d hd himp)
    · by_cases hdef : B.defs.Satisfiable
      · exact hdef
      · exact False.elim (hno (.paradox hdef))
    · by_cases hdet : B.defs.Determined
      · exact hdet
      · exact False.elim (hno (.circular hdet))
    · intro r hr c hrc
      by_cases hint : B.intent c (r.out c)
      · exact hint
      · exact False.elim (hno (.inverted r hr ⟨c, hrc, hint⟩))

/-- Amendment monotonicity 1: repealing rules (passing to a sublist/subset) never introduces a contradiction. -/
theorem repeal_preserves_consistency {rs rs' : List (Rule Case Out)}
    (hsub : ∀ r ∈ rs', r ∈ rs) (hcons : Consistent rs) : Consistent rs' := by
  intro r1 hr1 r2 hr2 c h1 h2
  exact hcons r1 (hsub r1 hr1) r2 (hsub r2 hr2) c h1 h2

/-- Amendment monotonicity 2: enacting additional rules never creates a coverage gap. -/
theorem enact_preserves_completeness {rs rs' : List (Rule Case Out)} {dom : Case → Prop}
    (hsub : ∀ r ∈ rs, r ∈ rs') (hcomp : Complete rs dom) : Complete rs' dom := by
  intro c hdom
  rcases hcomp c hdom with ⟨r, hr, hrc⟩
  exact ⟨r, hsub r hr, hrc⟩

end Properties

end Logic
