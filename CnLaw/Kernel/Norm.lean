import CnLaw.Kernel.Basic

/-!
# CnLaw.Kernel.Norm: Typed Deontic Norms for Chinese Statutes

Models the normative modalities standard in PRC legislative drafting
(`立法技术规范`): `应当`/`必须` (obligation), `不得`/`禁止` (prohibition),
`可以` (permission), `有权` (power), `但是……除外` (exception), `是指`
(definition), `处……/承担……责任` (sanction), and delegated rulemaking
(`具体办法由……规定`).
-/

namespace CnLaw

inductive Modality where
  | obligation   -- 应当 / 必须
  | prohibition  -- 不得 / 禁止
  | permission   -- 可以
  | power        -- 有权 / 负责
  | exemption    -- 免除 / 除外 / 但书
  | definition   -- 是指 / 本法所称
  | sanction     -- 处以罚款 / 承担法律责任
  | delegation   -- 具体规定由国务院/部门制定
  deriving DecidableEq, Repr, Inhabited

/-- Two modalities on the same action/case directly clash in deontic logic. -/
def Modality.clashes : Modality → Modality → Bool
  | .obligation,  .prohibition => true
  | .prohibition, .obligation  => true
  | .prohibition, .permission  => true
  | .permission,  .prohibition => true
  | _,            _            => false

theorem Modality.clashes_symm (a b : Modality) : a.clashes b = b.clashes a := by
  cases a <;> cases b <;> rfl

/-- A typed normative statement extracted from a statutory subdivision. -/
structure NormEntry where
  id           : String
  actId        : String
  artKey       : ArtKey
  sub          : String
  modality     : Modality
  subject      : String
  action       : String
  openTexture  : Bool := false   -- Marks discretionary phrases ("情节严重", "合理期限")
  quote        : String
  deriving DecidableEq, Repr, Inhabited

/-- Verify that every extracted norm attaches to an existing, in-force subdivision. -/
def NormEntry.grounded (c : Corpus) (n : NormEntry) : Bool :=
  c.liveTarget n.actId n.artKey n.sub

def allNormsGrounded (c : Corpus) (ns : List NormEntry) : Bool :=
  ns.all (NormEntry.grounded c)

end CnLaw
