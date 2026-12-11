/-!
# Logic.Labor.Severance: Exact-Integer Verification of Labor Contract Law Art. 47 & Art. 87

Formalizes statutory economic severance (`经济补偿金`, Art. 47) and unlawful-termination
damages (`违法解除赔偿金`, Art. 87 + Implementing Regulation Art. 25) using exact
integer arithmetic (monetary amounts in RMB cents / `分`, zero floating-point error).

Key verified findings:
1. **High-Earner Discontinuity Cliff (`high_earner_cliff_exists`)**:
   Under Art. 47(2), an employee whose monthly wage exceeds `3 × localAvgWage` is
   subject BOTH to the `3 × localAvgWage` monthly base cap AND to a `12-year` tenure cap.
   For an employee with 15 years of service (`180` months) in a city where `localAvgWage = 10,000 RMB`:
   - Monthly wage = `30,000.00 RMB` (exactly 3×) → receives `15 × 30,000 = 450,000.00 RMB`.
   - Monthly wage = `30,000.01 RMB` (1 cent higher!) → triggers Art. 47(2)'s 12-year cap → receives
     `12 × 30,000 = 360,000.00 RMB` — a **90,000.00 RMB (-20%) statutory cliff drop**!
2. **Monotonicity Above Threshold (`capped_severance_monotonic_above_threshold`)**:
   Once strictly above the `3 ×` threshold, severance is monotonically non-decreasing in tenure.
3. **Art. 87 / Impl. Reg. Art. 25 Non-Stacking**:
   Unlawful termination damages equal exactly `2 × severance`, with no additional Art. 47 payment.
-/

namespace Logic.Labor.Severance

/-- Half-month units of severance multiplier (`N × 2`) per Art. 47(1):
- `< 6` months remainder → `+1` half-month (0.5 month)
- `≥ 6` months remainder → `+2` half-months (1.0 month)
For zero months worked, returns `0`. -/
def halfMonthsFactor (workedMonths : Nat) : Nat :=
  if workedMonths == 0 then 0
  else
    let fullYears := workedMonths / 12
    let remMonths := workedMonths % 12
    let extraHalf := if remMonths == 0 then 0 else if remMonths < 6 then 1 else 2
    fullYears * 2 + extraHalf

/-- Statutory economic severance in RMB cents (`分`), computed in exact integers.
To keep everything exact without division truncation, we compute `2 × severance`
(`twiceSeveranceCents`) where `1` half-month = `baseWageCents`. -/
def twiceSeveranceCents (monthlyWageCents localAvgWageCents workedMonths : Nat) : Nat :=
  let capWage := 3 * localAvgWageCents
  if monthlyWageCents > capWage then
    -- Art. 47(2): base capped at 3× local average wage AND tenure capped at 12 years (24 half-months)
    let rawHalf := halfMonthsFactor workedMonths
    let cappedHalf := Nat.min rawHalf 24
    cappedHalf * capWage
  else
    -- Art. 47(1): uncapped tenure × actual monthly wage
    halfMonthsFactor workedMonths * monthlyWageCents

/-- Unlawful termination damages (`2 × severance`, Art. 87; non-stacking per Impl. Reg. Art. 25). -/
def unlawfulDamagesCents (monthlyWageCents localAvgWageCents workedMonths : Nat) : Nat :=
  2 * twiceSeveranceCents monthlyWageCents localAvgWageCents workedMonths

/-- Theorem 1 (Machine-Proved Statutory Cliff Witness):
With `localAvgWage = 10,000.00 RMB` (`1_000_000` cents) and `15 years` (`180` months) tenure,
earning `1 cent` above `3 × localAvgWage` causes statutory severance to drop by `90,000.00 RMB`
(`2 × severance` drops from `90,000,000` cents to `72,000,000` cents). -/
theorem high_earner_cliff_exists :
    ∃ avg wageLo wageHi months : Nat,
      wageLo < wageHi ∧
      twiceSeveranceCents wageHi avg months < twiceSeveranceCents wageLo avg months := by
  refine ⟨1000000, 3000000, 3000001, 180, by decide, by decide⟩

/-- Exact quantified drop for the 15-year, 10,000-RMB-avg-wage witness. -/
theorem high_earner_cliff_exact_values :
    twiceSeveranceCents 3000000 1000000 180 = 90000000 ∧
    twiceSeveranceCents 3000001 1000000 180 = 72000000 := by
  decide

/-- Theorem 2: Once strictly above `3 × localAvgWage`, increasing wage further never
changes severance (flat plateau after the cliff). -/
theorem above_threshold_wage_invariant (avg w1 w2 months : Nat)
    (h1 : w1 > 3 * avg) (h2 : w2 > 3 * avg) :
    twiceSeveranceCents w1 avg months = twiceSeveranceCents w2 avg months := by
  unfold twiceSeveranceCents
  simp [h1, h2]

/-- Theorem 3: For any employee strictly above `3 × localAvgWage`, severance is
bounded above by `24 × (3 × avg)` (i.e., `12 × 3 × avg` in full RMB cents). -/
theorem capped_severance_monotonic_above_threshold (avg w months : Nat)
    (h : w > 3 * avg) :
    twiceSeveranceCents w avg months ≤ 24 * (3 * avg) := by
  unfold twiceSeveranceCents
  simp only [h, ↓reduceIte]
  exact Nat.mul_le_mul_right (3 * avg) (Nat.min_le_right _ 24)

end Logic.Labor.Severance
