import CnLaw.Kernel.Basic

/-!
# CnLaw.Kernel.Fault: STANDARDS.md Fault Taxonomy and Kernel Certificates

Encodes the five-family fault taxonomy from `lexifina/awesome-formal-law`
(`STANDARDS.md` draft 0.1) with PRC-specific kinds and kernel-verified
certificates (`Cert`) checked directly against `Corpus` data.
-/

namespace CnLaw

/-- The five standardized fault families (`STANDARDS.md` §2). -/
inductive FaultFamily where
  | reference
  | numbering
  | wording
  | logic
  | outdated
  deriving DecidableEq, Repr, Inhabited

/-- Epistemic basis of a fault (`STANDARDS.md` §3). -/
inductive FaultBasis where
  | proved      -- Verified by Lean 4 kernel directly against official structure/rules
  | mechanical  -- Found by deterministic pattern/lexicon scan (e.g. obsolete agency name)
  | reading     -- Found by semantic reading (requires independent double-check)
  deriving DecidableEq, Repr, Inhabited

/-- Specific fault kinds mapped onto the five families. -/
inductive FaultKind where
  -- reference family
  | danglingRef          -- Target article or paragraph does not exist
  | refToInactive        -- Target act or article is repealed / superseded
  | wrongReference       -- Wrong level word or self-reference
  -- numbering family
  | duplicateDesignation -- Two articles or subdivisions share one number
  | designationGap       -- Skipped article or item number
  -- wording family
  | figureSlip           -- Conflicting numerals / units / bounds
  | wrongWord            -- Typo or mismatched statutory title
  -- logic family
  | contradiction        -- Two norms cannot both be complied with
  | gap                  -- Uncovered case in domain
  | impossibleRule       -- Dead rule or unmeetable duty
  | circular             -- Circular definition
  | conflictingDefinition
  | invertedRule         -- Contradicts stated legislative intent
  -- outdated family
  | expired              -- Passed deadline worded as live
  | staleName            -- Obsolete organ/ministry name post-2018/2023 institutional reform
  | supersededNorm       -- Provision overtaken by higher/later codification
  deriving DecidableEq, Repr, Inhabited

def FaultKind.family : FaultKind → FaultFamily
  | .danglingRef | .refToInactive | .wrongReference => .reference
  | .duplicateDesignation | .designationGap => .numbering
  | .figureSlip | .wrongWord => .wording
  | .contradiction | .gap | .impossibleRule | .circular
  | .conflictingDefinition | .invertedRule => .logic
  | .expired | .staleName | .supersededNorm => .outdated

/-- A kernel-checkable structural certificate linking a fault claim directly to `Corpus`. -/
inductive StructuralCert where
  | actInactive (dstAct : String)
  | articleMissing (dstAct : String) (dstKey : ArtKey)
  | subMissing (dstAct : String) (dstKey : ArtKey) (dstSub : String)
  | duplicateKey (actId : String) (k : ArtKey)
  | nonSequential (actId : String)
  deriving DecidableEq, Repr, Inhabited

/-- Kernel evaluation of a structural certificate against `Corpus`. -/
def StructuralCert.holds (c : Corpus) : StructuralCert → Bool
  | .actInactive dstAct =>
      c.targetActInactive dstAct
  | .articleMissing dstAct dstKey =>
      c.targetArticleMissing dstAct dstKey
  | .subMissing dstAct dstKey dstSub =>
      c.targetSubMissing dstAct dstKey dstSub
  | .duplicateKey actId k =>
      match c.findAct actId with
      | some act => act.countKey k > 1
      | none     => false
  | .nonSequential actId =>
      match c.findAct actId with
      | some act => !act.sequentialNumbering
      | none     => false

/-- A structured fault record ready for kernel verification and STANDARDS.md export. -/
structure Fault where
  id             : String
  kind           : FaultKind
  basis          : FaultBasis
  srcAct         : String
  srcKey         : ArtKey
  srcSub         : String
  targetCitation : String
  words          : String
  explanation    : String
  cert           : Option StructuralCert := none
  deriving DecidableEq, Repr, Inhabited

/-- A proved structural fault must carry a certificate that genuinely holds in `c`. -/
def Fault.certVerified (c : Corpus) (f : Fault) : Bool :=
  match f.cert with
  | some cert => cert.holds c
  | none      => false

def allFaultCertsVerified (c : Corpus) (fs : List Fault) : Bool :=
  fs.all (Fault.certVerified c)

theorem allFaultCertsVerified_sound {c : Corpus} {fs : List Fault}
    (h : allFaultCertsVerified c fs = true) :
    ∀ f ∈ fs, f.certVerified c = true := by
  unfold allFaultCertsVerified at h
  rw [List.all_eq_true] at h
  exact h

end CnLaw
