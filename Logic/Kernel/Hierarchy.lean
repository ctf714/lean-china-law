import CnLaw.Kernel.Basic

/-!
# Logic.Kernel.Hierarchy: PRC Legislation Law (《立法法》2023) Partial-Order Resolution & Escalation Calculus

Unlike total-order rank canons (where every pair of statutory tiers is linearly
ordered), Articles 98–110 of the Legislation Law of the People's Republic of China
(`《中华人民共和国立法法》`, 2023 revision) define a **strict partial order**
augmented with **mandatory institutional adjudication (`裁决机制`)** when
incomparable norms clash:

1. **Art. 98–101 (*Lex Superior* / 上位法优于下位法)**:
   Constitution > Laws (= Legislative Interpretations, Art. 53) > Administrative Regulations
   > Provincial Local Regulations > Municipal Local Regulations > Local Government Rules;
   Administrative Regulations > Departmental Rules.
2. **Art. 106(2)**: Departmental Rules (`部门规章`) vs. Local Regulations (`地方性法规`)
   are **incomparable** → State Council issues opinion; if favoring the departmental rule,
   it must escalate to the NPCSC (`全国人大常委会`) for final adjudication.
3. **Art. 106(3)**: Departmental Rules vs. Departmental Rules, or Departmental Rules vs.
   Local Government Rules, are **incomparable** → adjudicated by the State Council (`国务院`).
4. **Art. 105**: Within the **same enacting organ**, if a newer general provision clashes
   with an older special provision (`新的一般规定与旧的特别规定不一致`), neither *lex posterior*
   nor *lex specialis* auto-wins → adjudicated by the enacting body itself (`制定机关裁决`).
5. **Art. 110 (Recording & Review / 备案审查)**: Clashes between Judicial Interpretations
   (`司法解释`) and Administrative Regulations / Rules escalate to the NPCSC.

This module mechanizes these rules in pure Lean 4 and proves order-theoretic,
determinism, and canon-soundness theorems without `sorry` or extra axioms.
-/

namespace Logic.Hierarchy

open CnLaw

/-- Strict superiority relation (`a ≻ b`, "`a` has strictly higher legal effect than `b`")
under Articles 98–101 of the PRC Legislation Law (2023). -/
def strictlySuperior (a b : NormTier) : Bool :=
  match a, b with
  -- Constitution is strictly above every other tier (Art. 98)
  | .constitution, .constitution => false
  | .constitution, _             => true
  -- Laws (NPC / NPCSC / Legislative Interp) > AdminReg, SupervisionReg, JudicialInterp, LocalRegs, Rules (Art. 99)
  | .npcLaw, .adminReg | .npcLaw, .supervisionReg | .npcLaw, .judicialInterp
  | .npcLaw, .provincialLocalReg | .npcLaw, .municipalLocalReg
  | .npcLaw, .deptRule | .npcLaw, .localGovRule => true
  | .npcscLaw, .adminReg | .npcscLaw, .supervisionReg | .npcscLaw, .judicialInterp
  | .npcscLaw, .provincialLocalReg | .npcscLaw, .municipalLocalReg
  | .npcscLaw, .deptRule | .npcscLaw, .localGovRule => true
  | .legislativeInterp, .adminReg | .legislativeInterp, .supervisionReg | .legislativeInterp, .judicialInterp
  | .legislativeInterp, .provincialLocalReg | .legislativeInterp, .municipalLocalReg
  | .legislativeInterp, .deptRule | .legislativeInterp, .localGovRule => true
  -- Administrative Regulations > Local Regulations, Dept Rules, Local Gov Rules (Art. 99)
  | .adminReg, .provincialLocalReg | .adminReg, .municipalLocalReg
  | .adminReg, .deptRule | .adminReg, .localGovRule => true
  -- Provincial Local Regulations > Municipal Local Regulations & Local Gov Rules (Art. 100)
  | .provincialLocalReg, .municipalLocalReg | .provincialLocalReg, .localGovRule => true
  -- Municipal Local Regulations > Local Gov Rules of same/lower level (Art. 100)
  | .municipalLocalReg, .localGovRule => true
  | _, _ => false

/-- Theorem 1: `strictlySuperior` is irreflexive. -/
theorem strictlySuperior_irrefl (t : NormTier) : strictlySuperior t t = false := by
  cases t <;> rfl

/-- Theorem 2: `strictlySuperior` is asymmetric. -/
theorem strictlySuperior_asymm (a b : NormTier) :
    strictlySuperior a b = true → strictlySuperior b a = false := by
  cases a <;> cases b <;> decide

/-- Theorem 3: `strictlySuperior` is transitive. -/
theorem strictlySuperior_trans (a b c : NormTier) :
    strictlySuperior a b = true → strictlySuperior b c = true → strictlySuperior a c = true := by
  cases a <;> cases b <;> cases c <;> decide

/-- Theorem 4: The PRC statutory hierarchy is genuinely a *partial* order (NOT total):
departmental rules and provincial local regulations are mutually incomparable. -/
theorem deptRule_provincialLocalReg_incomparable :
    strictlySuperior .deptRule .provincialLocalReg = false ∧
    strictlySuperior .provincialLocalReg .deptRule = false := by
  decide

theorem strictlySuperior_not_total :
    ∃ a b : NormTier, a ≠ b ∧ strictlySuperior a b = false ∧ strictlySuperior b a = false :=
  ⟨.deptRule, .provincialLocalReg, by decide, by decide, by decide⟩

/-- Statutory adjudication authorities designated by 《立法法》第105–110条. -/
inductive Adjudicator where
  | npc                   -- 全国人民代表大会
  | npcsc                 -- 全国人民代表大会常务委员会
  | stateCouncil          -- 国务院
  | stateCouncilThenNPCSC -- 国务院提意见；认为应适用部门规章的须提请全国人大常委会裁决（第106条第2项）
  | enactingOrgan (organ : String) -- 原制定机关裁决（第105条）
  deriving DecidableEq, Repr, Inhabited

/-- Legal canon applied to resolve a clash. -/
inductive Canon where
  | lexSuperior        -- 上位法优于下位法（第98–101条）
  | lexPosterior       -- 新法优于旧法（第103条）
  | lexSpecialis       -- 特别法优于一般法（第103条）
  | specialAndNewer    -- 特别法且为新法（第103条双重吻合）
  deriving DecidableEq, Repr, Inhabited

/-- Specificity relationship between two conflicting rules. -/
inductive Specificity where
  | leftMoreSpecial
  | rightMoreSpecial
  | equalOrIncomparable
  deriving DecidableEq, Repr, Inhabited

def Specificity.flip : Specificity → Specificity
  | .leftMoreSpecial     => .rightMoreSpecial
  | .rightMoreSpecial    => .leftMoreSpecial
  | .equalOrIncomparable => .equalOrIncomparable

/-- Metadata attached to a statutory norm for hierarchy resolution. -/
structure NormMeta where
  id        : String
  tier      : NormTier
  organ     : String   -- Enacting body identifier (e.g. "NPCSC", "StateCouncil", "MOHRSS")
  enactedOn : Nat      -- YYYYMMDD effective date
  deriving DecidableEq, Repr, Inhabited

/-- Outcome of resolving a clash between two norms under the PRC Legislation Law. -/
inductive ResolutionOutcome where
  | resolved (winnerId : String) (canon : Canon)
  | escalate (authority : Adjudicator) (statuteRef : String)
  deriving DecidableEq, Repr, Inhabited

/-- Determine the statutory escalation authority when two norms are hierarchy-incomparable. -/
def incomparableEscalator (r1 r2 : NormMeta) : ResolutionOutcome :=
  match r1.tier, r2.tier with
  -- Art. 106(2): Dept rule vs Local regulation
  | .deptRule, .provincialLocalReg | .provincialLocalReg, .deptRule
  | .deptRule, .municipalLocalReg  | .municipalLocalReg, .deptRule =>
      .escalate .stateCouncilThenNPCSC "Legislation Law Art. 106(2)"
  -- Art. 106(3): Dept rule vs Local gov rule, or Dept rule vs Dept rule (different ministries)
  | .deptRule, .localGovRule | .localGovRule, .deptRule
  | .deptRule, .deptRule =>
      .escalate .stateCouncil "Legislation Law Art. 106(3)"
  -- Art. 106(1) / Art. 105: NPC basic law vs NPCSC law
  | .npcLaw, .npcscLaw | .npcscLaw, .npcLaw =>
      .escalate .npc "Legislation Law Art. 99 / Art. 108"
  -- Judicial interpretation vs Admin/Supervision/Local/Dept norms → NPCSC Recording & Review (Art. 110)
  | .judicialInterp, _ | _, .judicialInterp =>
      .escalate .npcsc "Legislation Law Art. 110 (Recording & Review)"
  -- Supervision regulation vs Admin regulation → NPCSC
  | .supervisionReg, _ | _, .supervisionReg =>
      .escalate .npcsc "Legislation Law Art. 110 (NPCSC)"
  -- Same tier, different organs (e.g., two different local governments)
  | _, _ =>
      .escalate .stateCouncil "Legislation Law Art. 106 / Superior Organ"

/-- Core PRC Legislation Law clash resolver (`resolveClash`).
Given two clashing norms `r1`, `r2` and their relative specificity `spec`,
returns either a uniquely resolved winner with its canon, or a mandatory
statutory escalation to the competent adjudicator. -/
def resolveClash (r1 r2 : NormMeta) (spec : Specificity) : ResolutionOutcome :=
  -- Step 1: Lex Superior (Arts. 98–101)
  if strictlySuperior r1.tier r2.tier then
    .resolved r1.id .lexSuperior
  else if strictlySuperior r2.tier r1.tier then
    .resolved r2.id .lexSuperior
  -- Step 2: Same enacting organ & same tier → Arts. 103 & 105
  else if r1.tier == r2.tier && r1.organ == r2.organ then
    match spec with
    | .leftMoreSpecial =>
        if r1.enactedOn >= r2.enactedOn then
          .resolved r1.id (if r1.enactedOn > r2.enactedOn then .specialAndNewer else .lexSpecialis)
        else
          -- r1 is OLDER SPECIAL, r2 is NEWER GENERAL → Art. 105 escalation!
          .escalate (.enactingOrgan r1.organ) "Legislation Law Art. 105 (new general vs old special)"
    | .rightMoreSpecial =>
        if r2.enactedOn >= r1.enactedOn then
          .resolved r2.id (if r2.enactedOn > r1.enactedOn then .specialAndNewer else .lexSpecialis)
        else
          -- r2 is OLDER SPECIAL, r1 is NEWER GENERAL → Art. 105 escalation!
          .escalate (.enactingOrgan r1.organ) "Legislation Law Art. 105 (new general vs old special)"
    | .equalOrIncomparable =>
        if r1.enactedOn > r2.enactedOn then
          .resolved r1.id .lexPosterior
        else if r2.enactedOn > r1.enactedOn then
          .resolved r2.id .lexPosterior
        else
          .escalate (.enactingOrgan r1.organ) "Legislation Law Art. 105 (simultaneous equal-specificity clash)"
  -- Step 3: Incomparable tiers or distinct peer organs → Art. 106 / Art. 110 escalation
  else
    incomparableEscalator r1 r2

/-- Theorem 5 (Lex Superior Soundness): whenever `r1` is strictly superior to `r2`,
`r1` always wins regardless of enactment date or specificity. -/
theorem resolveClash_superior_wins (r1 r2 : NormMeta) (spec : Specificity)
    (h : strictlySuperior r1.tier r2.tier = true) :
    resolveClash r1 r2 spec = .resolved r1.id .lexSuperior := by
  unfold resolveClash
  simp [h]

/-- Theorem 6 (Art. 106(2) Escalation Soundness): any clash between a departmental rule
and a provincial local regulation ALWAYS escalates to State Council → NPCSC. -/
theorem resolveClash_art106_2_escalates (r1 r2 : NormMeta) (spec : Specificity)
    (h1 : r1.tier = .deptRule) (h2 : r2.tier = .provincialLocalReg) :
    resolveClash r1 r2 spec = .escalate .stateCouncilThenNPCSC "Legislation Law Art. 106(2)" := by
  unfold resolveClash incomparableEscalator
  simp [h1, h2, strictlySuperior]

/-- Theorem 7 (Art. 105 New-General vs. Old-Special Escalation Soundness):
when the same organ enacts a newer general rule clashing with an older special rule,
neither *lex posterior* nor *lex specialis* overrides the other; the enacting organ must adjudicate. -/
theorem resolveClash_art105_escalates (r1 r2 : NormMeta)
    (ht : r1.tier = r2.tier) (ho : r1.organ = r2.organ)
    (hdate : r1.enactedOn < r2.enactedOn) :
    resolveClash r1 r2 .leftMoreSpecial =
      .escalate (.enactingOrgan r1.organ) "Legislation Law Art. 105 (new general vs old special)" := by
  unfold resolveClash
  have hnotge : ¬ (r1.enactedOn ≥ r2.enactedOn) := Nat.not_le.mpr hdate
  simp [ht, ho, hnotge, strictlySuperior_irrefl]

/-- Theorem 8 (Order-Invariance / Anti-Bias): swapping the two clashing norms and flipping
specificity produces the exact same outcome (same winner or same escalation authority). -/
theorem resolveClash_symm (r1 r2 : NormMeta) (spec : Specificity) :
    resolveClash r1 r2 spec = resolveClash r2 r1 spec.flip := by
  unfold resolveClash
  by_cases h12 : strictlySuperior r1.tier r2.tier = true
  · have h21 : strictlySuperior r2.tier r1.tier = false := strictlySuperior_asymm _ _ h12
    simp [h12, h21]
  · have h12f : strictlySuperior r1.tier r2.tier = false := Bool.eq_false_iff.mpr h12
    by_cases h21 : strictlySuperior r2.tier r1.tier = true
    · simp [h12f, h21]
    · have h21f : strictlySuperior r2.tier r1.tier = false := Bool.eq_false_iff.mpr h21
      simp only [h12f, h21f, Bool.false_eq_true, ↓reduceIte]
      by_cases heq : (r1.tier == r2.tier && r1.organ == r2.organ) = true
      · simp only [Bool.and_eq_true, beq_iff_eq] at heq
        rcases heq with ⟨ht, ho⟩
        have heq' : (r2.tier == r1.tier && r2.organ == r1.organ) = true := by
          simp [ht, ho]
        simp only [ht, ho, beq_self_eq_true, Bool.and_self, ↓reduceIte]
        cases spec with
        | leftMoreSpecial =>
          simp only [Specificity.flip]
        | rightMoreSpecial =>
          simp only [Specificity.flip]
        | equalOrIncomparable =>
          simp only [Specificity.flip]
          by_cases hgt : r1.enactedOn > r2.enactedOn
          · have hng : ¬ (r2.enactedOn > r1.enactedOn) := Nat.not_lt.mpr (Nat.le_of_lt hgt)
            simp [hgt, hng]
          · by_cases hlt : r2.enactedOn > r1.enactedOn
            · simp [hgt, hlt]
            · simp [hgt, hlt]
      · have heqf : (r1.tier == r2.tier && r1.organ == r2.organ) = false := Bool.eq_false_iff.mpr heq
        have heqf' : (r2.tier == r1.tier && r2.organ == r1.organ) = false := by
          cases hte : (r1.tier == r2.tier) <;> cases hoe : (r1.organ == r2.organ)
          · have : (r2.tier == r1.tier) = false := by
              rw [beq_eq_false_iff_ne] at hte ⊢; exact Ne.symm hte
            simp [this]
          · have : (r2.tier == r1.tier) = false := by
              rw [beq_eq_false_iff_ne] at hte ⊢; exact Ne.symm hte
            simp [this]
          · have : (r2.organ == r1.organ) = false := by
              rw [beq_eq_false_iff_ne] at hoe ⊢; exact Ne.symm hoe
            simp [this]
          · simp [hte, hoe] at heqf
        simp only [heqf, heqf', Bool.false_eq_true, ↓reduceIte]
        unfold incomparableEscalator
        cases r1.tier <;> cases r2.tier <;> rfl

end Logic.Hierarchy
