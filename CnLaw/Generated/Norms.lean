import CnLaw.Kernel.Norm
import CnLaw.Generated.S00
import CnLaw.Generated.S03
import CnLaw.Generated.S05

/-! Auto-generated L4 Typed Normative Rules compiled from Legal JSON IR (`tools/ir_pipeline.py`). -/

namespace CnLaw.Generated

def extractedNorms : List NormEntry := [
  { id := "cn/law/labor_contract#a19.1", actId := "cn/law/labor_contract", artKey := (19, 0), sub := "k1", modality := .prohibition, subject := "用人单位", action := "试用期不得超过法定1/2/6个月上限", openTexture := false, quote := "劳动合同期限三个月以上不满一年的，试用期不得超过一个月" },
  { id := "cn/law/labor_contract#a19.2", actId := "cn/law/labor_contract", artKey := (19, 0), sub := "k2", modality := .prohibition, subject := "用人单位", action := "同一用人单位与同一劳动者只能约定一次试用期", openTexture := false, quote := "同一用人单位与同一劳动者只能约定一次试用期。" },
  { id := "cn/law/labor_contract#a19.3", actId := "cn/law/labor_contract", artKey := (19, 0), sub := "k3", modality := .prohibition, subject := "用人单位", action := "任务型或不满三个月合同不得约定试用期", openTexture := false, quote := "以完成一定工作任务为期限的劳动合同或者劳动合同期限不满三个月的，不得约定试用期。" },
  { id := "cn/law/labor_contract#a47.1", actId := "cn/law/labor_contract", artKey := (47, 0), sub := "k1", modality := .obligation, subject := "用人单位", action := "按每满一年支付一个月工资标准支付经济补偿", openTexture := false, quote := "经济补偿按劳动者在本单位工作的年限，每满一年支付一个月工资的标准向劳动者支付。" },
  { id := "cn/law/labor_contract#a47.2", actId := "cn/law/labor_contract", artKey := (47, 0), sub := "k2", modality := .exemption, subject := "用人单位", action := "月工资高于社平三倍的按三倍且最高十二年封顶计发", openTexture := false, quote := "向其支付经济补偿的年限最高不超过十二年。" },
  { id := "cn/law/labor_contract#a66.1", actId := "cn/law/labor_contract", artKey := (66, 0), sub := "k2", modality := .definition, subject := "临时性工作岗位", action := "存续时间不超过六个月的岗位", openTexture := false, quote := "前款规定的临时性工作岗位是指存续时间不超过六个月的岗位" },
  { id := "cn/law/labor_contract#a66.2", actId := "cn/law/labor_contract", artKey := (66, 0), sub := "k3", modality := .delegation, subject := "国务院劳动行政部门", action := "规定劳务派遣用工占总用工量的具体比例上限", openTexture := false, quote := "不得超过其用工总量的一定比例，具体比例由国务院劳动行政部门规定。" },
  { id := "cn/law/labor_contract#a87.1", actId := "cn/law/labor_contract", artKey := (87, 0), sub := "k1", modality := .sanction, subject := "用人单位", action := "违法解除或终止合同按经济补偿标准的二倍支付赔偿金", openTexture := false, quote := "应当依照本法第四十七条规定的经济补偿标准的二倍向劳动者支付赔偿金。" },
  { id := "cn/reg/labor_contract_impl#a25.1", actId := "cn/reg/labor_contract_impl", artKey := (25, 0), sub := "k1", modality := .exemption, subject := "用人单位", action := "已依法支付违法解除赔偿金的不再重复支付经济补偿", openTexture := false, quote := "依照劳动合同法第八十七条的规定支付了赔偿金的，不再支付经济补偿。" },
  { id := "cn/dept/labor_dispatch#a4.1", actId := "cn/dept/labor_dispatch", artKey := (4, 0), sub := "k1", modality := .prohibition, subject := "用工单位", action := "使用的被派遣劳动者数量不得超过其用工总量的10%", openTexture := false, quote := "使用的被派遣劳动者数量不得超过其用工总量的10%。" },
]

def extractedNormsGrounded : Bool :=
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (19, 0) with | some a => a.liveSub "k1" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (19, 0) with | some a => a.liveSub "k2" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (19, 0) with | some a => a.liveSub "k3" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (47, 0) with | some a => a.liveSub "k1" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (47, 0) with | some a => a.liveSub "k2" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (66, 0) with | some a => a.liveSub "k2" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (66, 0) with | some a => a.liveSub "k3" | none => false) &&
  (act_0067.id == "cn/law/labor_contract" && act_0067.status == .inForce && match act_0067.findArticle (87, 0) with | some a => a.liveSub "k1" | none => false) &&
  (act_0411.id == "cn/reg/labor_contract_impl" && act_0411.status == .inForce && match act_0411.findArticle (25, 0) with | some a => a.liveSub "k1" | none => false) &&
  (act_0295.id == "cn/dept/labor_dispatch" && act_0295.status == .inForce && match act_0295.findArticle (4, 0) with | some a => a.liveSub "k1" | none => false)

theorem all_norms_grounded : extractedNormsGrounded = true := by decide

end CnLaw.Generated
