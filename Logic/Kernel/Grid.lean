/-!
# Logic.Kernel.Grid: Finite-Grid Exhaustive Decision Procedures for Statutory Rules

Provides kernel-checked decidable verification over finite representative grids
of statutory thresholds (e.g., contract term months, probation caps, severance
years, salary multiples). A rule set is proved consistent, complete, and
free of dead rules over every sample point in the grid with `decide`.
-/

namespace Logic.Grid

/-- An executable statutory rule over a finite/decidable case type `Case`. -/
structure ExecRule (Case Out : Type) where
  citation : String
  words    : String
  applies  : Case → Bool
  outcome  : Case → Out

section Checks
variable {Case Out : Type} [DecidableEq Out]

/-- Outcomes assigned by all applicable rules on a single case `c`. -/
def outcomesAt (rules : List (ExecRule Case Out)) (c : Case) : List Out :=
  (rules.filter (fun r => r.applies c)).map (fun r => r.outcome c)

/-- All values in a list are pairwise equal (consistent at case `c`). -/
def allEqual : List Out → Bool
  | []      => true
  | x :: xs => xs.all (· == x)

/-- Consistent across every case in finite grid `grid`. -/
def gridConsistent (rules : List (ExecRule Case Out)) (grid : List Case) : Bool :=
  grid.all (fun c => allEqual (outcomesAt rules c))

/-- Complete across every case in finite grid `grid` (every case matched by ≥ 1 rule). -/
def gridComplete (rules : List (ExecRule Case Out)) (grid : List Case) : Bool :=
  grid.all (fun c => !(outcomesAt rules c).isEmpty)

/-- Every rule fires on at least one case in `grid` (no dead rules). -/
def gridAllLive (rules : List (ExecRule Case Out)) (grid : List Case) : Bool :=
  rules.all (fun r => grid.any (fun c => r.applies c))

/-- Combined grid soundness check: consistent, complete, and live. -/
def gridSound (rules : List (ExecRule Case Out)) (grid : List Case) : Bool :=
  gridConsistent rules grid && gridComplete rules grid && gridAllLive rules grid

/-- Find the first case in `grid` where two rules clash (counterexample search). -/
def findContradiction (rules : List (ExecRule Case Out)) (grid : List Case) : Option Case :=
  grid.find? (fun c => !allEqual (outcomesAt rules c))

/-- Find the first case in `grid` uncovered by any rule (gap search). -/
def findGap (rules : List (ExecRule Case Out)) (grid : List Case) : Option Case :=
  grid.find? (fun c => (outcomesAt rules c).isEmpty)

theorem gridConsistent_iff_no_findContradiction (rules : List (ExecRule Case Out)) (grid : List Case) :
    gridConsistent rules grid = true ↔ findContradiction rules grid = none := by
  unfold gridConsistent findContradiction
  induction grid with
  | nil => simp
  | cons c cs ih =>
    simp only [List.all_cons, List.find?_cons, Bool.and_eq_true]
    cases h : allEqual (outcomesAt rules c)
    · simp
    · simp [ih]

omit [DecidableEq Out] in
theorem gridComplete_iff_no_findGap (rules : List (ExecRule Case Out)) (grid : List Case) :
    gridComplete rules grid = true ↔ findGap rules grid = none := by
  unfold gridComplete findGap
  induction grid with
  | nil => simp
  | cons c cs ih =>
    simp only [List.all_cons, List.find?_cons, Bool.and_eq_true]
    cases h : (outcomesAt rules c).isEmpty
    · simp [ih]
    · simp

end Checks

end Logic.Grid
