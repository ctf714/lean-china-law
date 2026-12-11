import Logic.Kernel.Grid

/-!
# Logic.Labor.Probation: Mechanized Verification of PRC Labor Contract Law Art. 19

Formalizes Article 19 of the Labor Contract Law of the PRC (`《中华人民共和国劳动合同法》第十九条`):
- Paragraph 1:
  * 3 months ≤ term < 12 months  → probation cap = 1 month
  * 12 months ≤ term < 36 months → probation cap = 2 months
  * term ≥ 36 months or open-ended (`无固定期限`) → probation cap = 6 months
- Paragraph 3:
  * task-based contract (`以完成一定工作任务为期限`) or term < 3 months → no probation (0 months)

Uses `Logic.Grid` to prove consistency, completeness, and liveness across all
threshold boundaries (`0, 1, 2, 3, 11, 12, 35, 36, 60` months × contract types).
-/

namespace Logic.Labor.Probation

open Logic.Grid

inductive ContractKind where
  | fixedTerm
  | openEnded
  | taskBased
  deriving DecidableEq, Repr, Inhabited

structure ProbationCase where
  kind       : ContractKind
  termMonths : Nat          -- Relevant when `kind = .fixedTerm`
  deriving DecidableEq, Repr, Inhabited

def art19Rules : List (ExecRule ProbationCase Nat) := [
  { citation := "《劳动合同法》第19条第3款(任务型)"
    words    := "以完成一定工作任务为期限的劳动合同……不得约定试用期。"
    applies  := fun c => c.kind == .taskBased
    outcome  := fun _ => 0 },
  { citation := "《劳动合同法》第19条第3款(不满3个月)"
    words    := "劳动合同期限不满三个月的，不得约定试用期。"
    applies  := fun c => c.kind == .fixedTerm && c.termMonths < 3
    outcome  := fun _ => 0 },
  { citation := "《劳动合同法》第19条第1款(3个月以上不满1年)"
    words    := "劳动合同期限三个月以上不满一年的，试用期不得超过一个月；"
    applies  := fun c => c.kind == .fixedTerm && 3 <= c.termMonths && c.termMonths < 12
    outcome  := fun _ => 1 },
  { citation := "《劳动合同法》第19条第1款(1年以上不满3年)"
    words    := "劳动合同期限一年以上不满三年的，试用期不得超过二个月；"
    applies  := fun c => c.kind == .fixedTerm && 12 <= c.termMonths && c.termMonths < 36
    outcome  := fun _ => 2 },
  { citation := "《劳动合同法》第19条第1款(3年以上固定期限)"
    words    := "三年以上固定期限……的劳动合同，试用期不得超过六个月。"
    applies  := fun c => c.kind == .fixedTerm && 36 <= c.termMonths
    outcome  := fun _ => 6 },
  { citation := "《劳动合同法》第19条第1款(无固定期限)"
    words    := "……无固定期限的劳动合同，试用期不得超过六个月。"
    applies  := fun c => c.kind == .openEnded
    outcome  := fun _ => 6 }
]

/-- Representative threshold grid covering every boundary and interior interval. -/
def boundaryGrid : List ProbationCase :=
  let months := [0, 1, 2, 3, 4, 11, 12, 13, 35, 36, 37, 60]
  months.map (fun m => ⟨.fixedTerm, m⟩) ++ [⟨.openEnded, 0⟩, ⟨.taskBased, 0⟩]

/-- Theorem 1: Article 19's probation-cap rules are consistent, complete, and live
across every boundary case in `boundaryGrid`. -/
theorem art19_grid_sound : gridSound art19Rules boundaryGrid = true := by
  decide

/-- Theorem 2: Boundary precision check — an exact 12-month (1-year) fixed-term
contract yields a 2-month cap (NOT 1 month), matching statutory "以上" (inclusive)
and "不满" (strictly less than). -/
theorem art19_boundary_12m_is_2m_not_1m :
    outcomesAt art19Rules ⟨.fixedTerm, 12⟩ = [2] := by
  decide

/-- Theorem 3: Exact 3-month boundary yields a 1-month cap, while 2 months yields 0. -/
theorem art19_boundary_3m :
    outcomesAt art19Rules ⟨.fixedTerm, 2⟩ = [0] ∧
    outcomesAt art19Rules ⟨.fixedTerm, 3⟩ = [1] := by
  decide

end Logic.Labor.Probation
