import CnLaw.Kernel.Basic
import CnLaw.Kernel.Fault
import Logic.Kernel.Grid
import Logic.Kernel.Hierarchy

/-!
# Logic.Controls: Negative Controls (STANDARDS.md §5)

Ships deliberate false / broken statutory scenarios and proves via Lean 4's
kernel (`decide`) that our checkers strictly REJECT invalid references,
repealed-act citations, duplicate/gapped numbering, and inconsistent/incomplete
rule grids — guaranteeing that the verification checks are non-vacuous.
-/

namespace Logic.Controls

open CnLaw Logic.Grid Logic.Hierarchy

private def sampleLiveAct : Act := {
  id := "ctrl/live", title := "测试现行法", tier := .npcscLaw, enactedOn := 20240101, status := .inForce,
  articles := [
    { num := 1, ext := 0, label := "第一条", status := .inForce, subs := [("k1", .inForce), ("k2", .inForce)] },
    { num := 2, ext := 0, label := "第二条", status := .inForce, subs := [("k1", .inForce)] }
  ]
}

private def sampleRepealedAct : Act := {
  id := "ctrl/repealed", title := "测试废止法", tier := .npcLaw, enactedOn := 19991001, status := .repealed,
  articles := []
}

private def sampleGappedAct : Act := {
  id := "ctrl/gapped", title := "测试跳号法", tier := .adminReg, enactedOn := 20200101, status := .inForce,
  articles := [
    { num := 1, ext := 0, label := "第一条", status := .inForce, subs := [("k1", .inForce)] },
    { num := 3, ext := 0, label := "第三条", status := .inForce, subs := [("k1", .inForce)] }
  ]
}

private def sampleDupAct : Act := {
  id := "ctrl/dup", title := "测试重号法", tier := .adminReg, enactedOn := 20200101, status := .inForce,
  articles := [
    { num := 1, ext := 0, label := "第一条", status := .inForce, subs := [("k1", .inForce)] },
    { num := 1, ext := 0, label := "第一条", status := .inForce, subs := [("k1", .inForce)] }
  ]
}

private def ctrlCorpus : Corpus := [sampleLiveAct, sampleRepealedAct, sampleGappedAct, sampleDupAct]

/-- Negative Control 1: A citation to a non-existent article (`Art. 99`) MUST be rejected by `Ref.ok`,
and its `articleMissing` fault certificate MUST hold. -/
theorem neg_dangling_article_rejected :
    let badRef : Ref := {
      srcAct := "ctrl/live", srcKey := (1, 0), srcSub := "k1",
      dstAct := "ctrl/live", dstKey := some (99, 0), dstSub := "",
      refSyntax := .internalExplicit, quote := "本法第九十九条"
    }
    badRef.ok ctrlCorpus = false ∧
    (StructuralCert.articleMissing "ctrl/live" (99, 0)).holds ctrlCorpus = true := by
  decide

/-- Negative Control 2: A citation to a non-existent implicit paragraph (`k3` when only `k1, k2` exist)
MUST be rejected by `Ref.ok`, and its `subMissing` certificate MUST hold. -/
theorem neg_dangling_paragraph_rejected :
    let badRef : Ref := {
      srcAct := "ctrl/live", srcKey := (1, 0), srcSub := "k2",
      dstAct := "ctrl/live", dstKey := some (1, 0), dstSub := "k3",
      refSyntax := .internalRelative, quote := "本条第三款"
    }
    badRef.ok ctrlCorpus = false ∧
    (StructuralCert.subMissing "ctrl/live" (1, 0) "k3").holds ctrlCorpus = true := by
  decide

/-- Negative Control 3: A citation to a repealed statute MUST be rejected by `Ref.ok`,
and its `actInactive` certificate MUST hold. -/
theorem neg_repealed_act_ref_rejected :
    let badRef : Ref := {
      srcAct := "ctrl/live", srcKey := (2, 0), srcSub := "k1",
      dstAct := "ctrl/repealed", dstKey := some (1, 0), dstSub := "",
      refSyntax := .externalExplicit, quote := "《测试废止法》第一条"
    }
    badRef.ok ctrlCorpus = false ∧
    (StructuralCert.actInactive "ctrl/repealed").holds ctrlCorpus = true := by
  decide

/-- Negative Control 4: Skipped article numbering (`1, 3`) MUST fail `sequentialNumbering`
and satisfy `nonSequential`. -/
theorem neg_numbering_gap_caught :
    sampleGappedAct.sequentialNumbering = false ∧
    (StructuralCert.nonSequential "ctrl/gapped").holds ctrlCorpus = true := by
  decide

/-- Negative Control 5: Duplicate article numbering (`1, 1`) MUST satisfy `duplicateKey`. -/
theorem neg_duplicate_article_caught :
    (StructuralCert.duplicateKey "ctrl/dup" (1, 0)).holds ctrlCorpus = true := by
  decide

/-- Negative Control 6: Two clashing rules on the same grid point MUST fail `gridConsistent`
and be surfaced by `findContradiction`. -/
theorem neg_contradictory_rules_caught :
    let r1 : ExecRule Nat Nat := ⟨"R1", "x ≤ 10 → 1", fun x => x <= 10, fun _ => 1⟩
    let r2 : ExecRule Nat Nat := ⟨"R2", "x ≥ 5 → 2",  fun x => 5 <= x,  fun _ => 2⟩
    gridConsistent [r1, r2] [0, 5, 10, 15] = false ∧
    findContradiction [r1, r2] [0, 5, 10, 15] = some 5 := by
  decide

/-- Negative Control 7: A rule set missing an interior interval MUST fail `gridComplete`
and be surfaced by `findGap`. -/
theorem neg_gap_in_rules_caught :
    let r1 : ExecRule Nat Nat := ⟨"R1", "x < 3 → 0",  fun x => x < 3,  fun _ => 0⟩
    let r2 : ExecRule Nat Nat := ⟨"R2", "x ≥ 12 → 2", fun x => 12 <= x, fun _ => 2⟩
    gridComplete [r1, r2] [0, 2, 3, 12] = false ∧
    findGap [r1, r2] [0, 2, 3, 12] = some 3 := by
  decide

end Logic.Controls
