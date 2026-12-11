import Logic.Kernel.Hierarchy

/-!
# Logic.Labor.HierarchyCases: Real 4-Tier PRC Labor Law Conflict Resolution Demos

Instantiates `Logic.Hierarchy.resolveClash` on real statutory instruments from
Cluster B (`《劳动合同法》`, `《劳动法》`, `《劳动合同法实施条例》`,
`《劳务派遣暂行规定》`, provincial local regulations, and SPC Judicial Interpretations),
demonstrating how China's Legislation Law (`《立法法》` 2023) partial-order calculus
classifies concrete cross-tier conflicts.
-/

namespace Logic.Labor.HierarchyCases

open CnLaw Logic.Hierarchy

def norm_labor_contract_law : NormMeta :=
  { id := "cn/law/labor_contract#art66", tier := .npcscLaw, organ := "NPCSC", enactedOn := 20130701 }

def norm_labor_law_1994 : NormMeta :=
  { id := "cn/law/labor#art21", tier := .npcscLaw, organ := "NPCSC", enactedOn := 20181229 }

def norm_impl_reg : NormMeta :=
  { id := "cn/reg/labor_contract_impl#art25", tier := .adminReg, organ := "StateCouncil", enactedOn := 20080918 }

def norm_dispatch_dept_rule : NormMeta :=
  { id := "cn/dept/labor_dispatch#art4", tier := .deptRule, organ := "MOHRSS", enactedOn := 20140301 }

def norm_provincial_labor_reg : NormMeta :=
  { id := "cn/local/sample_prov_labor#art12", tier := .provincialLocalReg, organ := "ProvincialPC", enactedOn := 20200501 }

def norm_spc_labor_ji_1 : NormMeta :=
  { id := "cn/ji/labor_dispute_1#art32", tier := .judicialInterp, organ := "SPC", enactedOn := 20210101 }

/-- Case 1 (*Lex Superior*, Art. 99): NPCSC Law (`劳动合同法`) overrides State Council
Administrative Regulation (`劳动合同法实施条例`). -/
theorem case1_law_overrides_adminReg :
    resolveClash norm_labor_contract_law norm_impl_reg .equalOrIncomparable =
      .resolved "cn/law/labor_contract#art66" .lexSuperior := by
  decide

/-- Case 2 (*Lex Superior*, Art. 99): State Council Administrative Regulation overrides
Ministry Departmental Rule (`劳务派遣暂行规定`). -/
theorem case2_adminReg_overrides_deptRule :
    resolveClash norm_impl_reg norm_dispatch_dept_rule .equalOrIncomparable =
      .resolved "cn/reg/labor_contract_impl#art25" .lexSuperior := by
  decide

/-- Case 3 (Partial-Order Incomparability, Art. 106(2)):
Ministry Departmental Rule (`劳务派遣暂行规定`, MOHRSS) vs. Provincial Local Regulation
cannot auto-resolve; must escalate via State Council → NPCSC. -/
theorem case3_deptRule_vs_provincialReg_escalates :
    resolveClash norm_dispatch_dept_rule norm_provincial_labor_reg .equalOrIncomparable =
      .escalate .stateCouncilThenNPCSC "Legislation Law Art. 106(2)" := by
  decide

/-- Case 4 (Art. 105 New-General vs. Old-Special Escalation):
NPCSC's older special rule (`劳动合同法`, 2013) vs. NPCSC's newer general amendment (`劳动法`, 2018)
must escalate to the enacting organ (`NPCSC`) rather than silently letting either canon override. -/
theorem case4_same_organ_new_general_vs_old_special_escalates :
    resolveClash norm_labor_contract_law norm_labor_law_1994 .leftMoreSpecial =
      .escalate (.enactingOrgan "NPCSC") "Legislation Law Art. 105 (new general vs old special)" := by
  decide

/-- Case 5 (Art. 110 Recording & Review):
SPC Judicial Interpretation vs. State Council Administrative Regulation escalates to NPCSC. -/
theorem case5_judicialInterp_vs_adminReg_escalates :
    resolveClash norm_spc_labor_ji_1 norm_impl_reg .equalOrIncomparable =
      .escalate .npcsc "Legislation Law Art. 110 (Recording & Review)" := by
  decide

end Logic.Labor.HierarchyCases
