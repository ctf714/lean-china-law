/-!
# CnLaw.Kernel.Basic: PRC Statutory Structure, Locations, and Cross-References

Core data types and kernel-checkable predicates for modeling the statutory
hierarchy of the People's Republic of China (`中华人民共和国法律体系`),
aligned with `lexifina/awesome-formal-law` (`STANDARDS.md` draft 0.1).

Trusted Computing Base (TCB) boundary:
* The Python compiler serializes verbatim statutory structure (`Act`, `Article`,
  implicit paragraphs `k1, k2, ...`, explicit items `x1, x2, ...`) and parsed
  cross-references (`Ref`) into Lean 4 data.
* Lean 4's kernel independently computes all lookups, existence checks,
  in-force checks, numbering checks, and fault certificates via `decide`.
  No `sorry`, no `native_decide`, standard axioms only.
-/

namespace CnLaw

/-- Normative tiers under the PRC Legislation Law (`《中华人民共和国立法法》`, 2023 revision). -/
inductive NormTier where
  | constitution        -- 宪法
  | npcLaw              -- 全国人大制定的基本法律
  | npcscLaw            -- 全国人大常委会制定的其他法律
  | legislativeInterp   -- 全国人大常委会法律解释（同法律效力，立法法第53条）
  | adminReg            -- 行政法规（国务院）
  | supervisionReg      -- 监察法规（国家监察委员会）
  | judicialInterp      -- 司法解释（最高人民法院、最高人民检察院）
  | provincialLocalReg  -- 省级地方性法规
  | municipalLocalReg   -- 设区的市地方性法规
  | deptRule            -- 国务院部门规章
  | localGovRule        -- 地方政府规章
  deriving DecidableEq, Repr, Inhabited

/-- Legal force status of an act, article, or subdivision. -/
inductive Status where
  | inForce
  | repealed
  | amended
  | superseded
  | notYetInForce
  | unknown
  deriving DecidableEq, Repr, Inhabited

/-- A single statutory article (`条`), carrying its numeric index, optional
amendment suffix (e.g. `1` for `第一百三十三条之一`, `0` for plain articles),
verbatim heading, status, and list of subdivisions (`k1`, `k2`, `k1/x1`, ...). -/
structure Article where
  num    : Nat
  ext    : Nat := 0
  label  : String
  status : Status
  subs   : List (String × Status)
  deriving DecidableEq, Repr, Inhabited

/-- Key identifying an article within an act: `(articleNumber, amendmentSuffix)`. -/
abbrev ArtKey := Nat × Nat

def Article.key (a : Article) : ArtKey := (a.num, a.ext)

/-- A statutory instrument (law, administrative regulation, judicial interpretation, etc.). -/
structure Act where
  id        : String
  title     : String
  tier      : NormTier
  enactedOn : Nat          -- YYYYMMDD effective date
  status    : Status
  articles  : List Article
  deriving DecidableEq, Repr, Inhabited

namespace Article

/-- Does subdivision path `path` exist in this article? `""` denotes the whole article. -/
def hasSub (a : Article) (path : String) : Bool :=
  path == "" || a.subs.any (fun p => p.1 == path)

/-- Does subdivision path `path` exist and remain in force? -/
def liveSub (a : Article) (path : String) : Bool :=
  a.status == .inForce &&
    (path == "" || a.subs.any (fun p => p.1 == path && p.2 == .inForce))

/-- Number of implicit paragraphs (`k1`, `k2`, ...) recorded directly on this article. -/
def paragraphCount (a : Article) : Nat :=
  (a.subs.filter (fun p => p.1.startsWith "k" && !p.1.contains '/')).length

theorem liveSub_implies_hasSub {a : Article} {p : String}
    (h : a.liveSub p = true) : a.hasSub p = true := by
  unfold liveSub at h
  unfold hasSub
  simp only [Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq] at h ⊢
  rcases h with ⟨_, hp⟩
  rcases hp with rfl | hmem
  · left; rfl
  · right
    rw [List.any_eq_true] at hmem ⊢
    rcases hmem with ⟨x, hx, hcond⟩
    simp only [Bool.and_eq_true, beq_iff_eq] at hcond
    exact ⟨x, hx, by simp [hcond.1]⟩

end Article

namespace Act

/-- Lookup an article by its `(num, ext)` key. -/
def findArticle (act : Act) (k : ArtKey) : Option Article :=
  act.articles.find? (fun a => a.key == k)

/-- Count how many entries carry the same `(num, ext)` key (2+ indicates duplicate numbering). -/
def countKey (act : Act) (k : ArtKey) : Nat :=
  (act.articles.filter (fun a => a.key == k)).length

/-- Does the act contain an article with key `k` and subdivision `sub`? -/
def hasLoc (act : Act) (k : ArtKey) (sub : String) : Bool :=
  match act.findArticle k with
  | some a => a.hasSub sub
  | none   => false

/-- Is the act in force, and does `(k, sub)` exist and remain in force? -/
def liveLoc (act : Act) (k : ArtKey) (sub : String) : Bool :=
  act.status == .inForce &&
  match act.findArticle k with
  | some a => a.liveSub sub
  | none   => false

theorem liveLoc_implies_hasLoc {act : Act} {k : ArtKey} {sub : String}
    (h : act.liveLoc k sub = true) : act.hasLoc k sub = true := by
  unfold liveLoc at h
  unfold hasLoc
  simp only [Bool.and_eq_true] at h
  rcases h with ⟨_, hmatch⟩
  cases hfind : act.findArticle k with
  | none => simp [hfind] at hmatch
  | some a =>
    simp [hfind] at hmatch ⊢
    exact Article.liveSub_implies_hasSub hmatch

/-- All plain article numbers (ext = 0) in order of appearance. -/
def plainNums (act : Act) : List Nat :=
  (act.articles.filter (fun a => a.ext == 0)).map (·.num)

/-- Check whether plain article numbers are strictly sequential starting at 1 (`1, 2, ..., n`). -/
def sequentialNumbering (act : Act) : Bool :=
  let nums := act.plainNums
  nums == (List.range nums.length).map (· + 1)

end Act

/-- A statutory corpus is a finite association list of acts indexed by `Act.id`. -/
abbrev Corpus := List Act

namespace Corpus

def findAct (c : Corpus) (actId : String) : Option Act :=
  c.find? (fun a => a.id == actId)

/-- Target location exists in the corpus (regardless of whether it is still in force). -/
def hasTarget (c : Corpus) (actId : String) (k : ArtKey) (sub : String) : Bool :=
  match c.findAct actId with
  | some act => act.hasLoc k sub
  | none     => false

/-- Target location exists and is currently in force. -/
def liveTarget (c : Corpus) (actId : String) (k : ArtKey) (sub : String) : Bool :=
  match c.findAct actId with
  | some act => act.liveLoc k sub
  | none     => false

/-- Target act exists in the corpus, but is explicitly recorded as repealed/superseded. -/
def targetActInactive (c : Corpus) (actId : String) : Bool :=
  match c.findAct actId with
  | some act => act.status != .inForce
  | none     => false

/-- Target act exists, but article `k` does not exist in it. -/
def targetArticleMissing (c : Corpus) (actId : String) (k : ArtKey) : Bool :=
  match c.findAct actId with
  | some act => (act.findArticle k).isNone
  | none     => false

/-- Target article exists, but subdivision `sub` (e.g., paragraph `k3`) does not exist in it. -/
def targetSubMissing (c : Corpus) (actId : String) (k : ArtKey) (sub : String) : Bool :=
  match c.findAct actId with
  | some act =>
    match act.findArticle k with
    | some a => !a.hasSub sub
    | none   => false
  | none     => false

theorem liveTarget_implies_hasTarget {c : Corpus} {actId : String} {k : ArtKey} {sub : String}
    (h : c.liveTarget actId k sub = true) : c.hasTarget actId k sub = true := by
  unfold liveTarget at h
  unfold hasTarget
  cases hact : c.findAct actId with
  | none => simp [hact] at h
  | some act =>
    simp [hact] at h ⊢
    exact Act.liveLoc_implies_hasLoc h

end Corpus

/-- Kind of citation syntax found in Chinese statutory prose. -/
inductive RefSyntax where
  | internalRelative   -- 前款 / 前两款 / 本条第一款 / 本法前条
  | internalExplicit   -- 本法第六十六条第一款
  | externalExplicit   -- 《中华人民共和国XX法》第X条第Y款
  | externalActLevel   -- 依照《中华人民共和国XX法》的规定（条号未指明）
  deriving DecidableEq, Repr, Inhabited

/-- A parsed statutory cross-reference from `(srcAct, srcKey, srcSub)` to `(dstAct, dstKey, dstSub)`.
If `dstKey` is `none`, the citation refers to the target act as a whole. -/
structure Ref where
  srcAct    : String
  srcKey    : ArtKey
  srcSub    : String
  dstAct    : String
  dstKey    : Option ArtKey
  dstSub    : String
  refSyntax : RefSyntax
  quote     : String
  deriving DecidableEq, Repr, Inhabited

namespace Ref

/-- Check that a single cross-reference resolves to an existing, in-force target in `c`. -/
def ok (c : Corpus) (r : Ref) : Bool :=
  match r.dstKey with
  | some k => c.liveTarget r.dstAct k r.dstSub
  | none   =>
    match c.findAct r.dstAct with
    | some act => act.status == .inForce
    | none     => false

/-- Check that every reference in a list resolves to a live target in `c`. -/
def allOk (c : Corpus) (rs : List Ref) : Bool :=
  rs.all (ok c)

theorem allOk_sound {c : Corpus} {rs : List Ref} (h : allOk c rs = true) :
    ∀ r ∈ rs, r.ok c = true := by
  unfold allOk at h
  rw [List.all_eq_true] at h
  exact h

end Ref

end CnLaw
