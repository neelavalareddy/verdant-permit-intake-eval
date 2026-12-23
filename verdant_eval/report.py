import json, os
from . import metrics as M
from .synth import ISSUES, ORDINANCES, SYNTHETIC_NOTICE, dataset_hash
def build_report(apps,seed=None,max_false_flag_rate=.02):
 q=M.queue_tradeoff(apps); rep={"synthetic_notice":SYNTHETIC_NOTICE,"seed":seed,"n_applications":len(apps),"dataset_sha256":dataset_hash(apps),"ordinance_rules":ORDINANCES,"overall":M.overall(apps),"per_issue":M.per_issue(apps),"burden":M.burden(apps),"calibration":M.calibration(apps),"by_permit_type":M.slice_by(apps,"permit_type"),"by_ordinance_version":M.drift(apps),"review_queue":{"policy":"flags with confidence >= threshold reach the applicant unreviewed; lower-confidence flags go to a human who discards false flags. Missed issues are not recovered by routing.","target_max_false_flag_rate":max_false_flag_rate,"rows":q,"recommended":M.recommend_threshold(q,max_false_flag_rate)},"failure_examples":M.failure_examples(apps)}; rep["recommendations"]=recommendations(rep); return rep
def recommendations(rep):
 recs=[]
 for issue,m in rep["per_issue"].items():
  if m["fp"]>=5 and m["precision"]<.75: recs.append("Over-flagging on %s: precision %.3f with %d false flags. Tighten the rule or route these flags to staff review before they reach applicants."%(issue,m["precision"],m["fp"]))
  if m["fn"]>=5 and m["recall"]<.75: recs.append("Under-flagging on %s: recall %.3f (%d missed). Add near-threshold test cases and check which rule version the checker applies."%(issue,m["recall"],m["fn"]))
 d=rep["by_ordinance_version"]
 if "v1" in d and "v2" in d:
  for issue,dm in d["delta_v2_minus_v1"]["per_issue"].items():
   if dm["recall"]<=-.1: recs.append("Ordinance drift on %s: recall %.3f under v1 vs %.3f under v2 (delta %+.3f). Pin rule thresholds to each application's ordinance version and keep a regression set per ordinance release."%(issue,d["v1"]["per_issue"][issue]["recall"],d["v2"]["per_issue"][issue]["recall"],dm["recall"]))
 c=rep["calibration"]
 if c["ece"]>.05:
  w=max(c["bins"],key=lambda b:abs(b["gap"])*b["count"]); recs.append("Confidence is miscalibrated: ECE %.3f; worst bin [%.1f, %.1f) has mean confidence %.3f vs accuracy %.3f over %d flags. Recalibrate (e.g. per-issue isotonic/histogram binning) before using confidence for routing."%(c["ece"],w["lo"],w["hi"],w["mean_confidence"],w["accuracy"],w["count"]))
 best=rep["review_queue"]["recommended"]
 if best: recs.append("Review-queue threshold %.2f keeps the auto-surfaced false-flag rate at %.3f (target <= %.3f) with %.1f%% of flags auto-surfaced and %.2f human reviews per 100 applications."%(best["threshold"],best["residual_false_flag_rate"],rep["review_queue"]["target_max_false_flag_rate"],100*best["coverage"],best["human_reviews_per_100_apps"]))
 else: recs.append("No tested threshold meets the %.3f false-flag target; keep all flags in human review until precision improves."%rep["review_queue"]["target_max_false_flag_rate"])
 b=rep["burden"]; recs.append("Staff/applicant burden baseline: %.3f false flags per application; %.1f%% of true issues missed. Track both per release."%(b["false_flags_per_application"],100*b["missed_issue_rate"])); return recs
def _table(headers,rows): return "\n".join(["| "+" | ".join(headers)+" |","|"+"---|"*len(headers)]+["| "+" | ".join(str(c) for c in r)+" |" for r in rows])
def render_markdown(rep):
 o,b,c=rep["overall"],rep["burden"],rep["calibration"]; L=["# Verdant permit-intake completeness eval: report","","> **SYNTHETIC.** "+rep["synthetic_notice"],"","- Applications: %d  |  seed: %s  |  dataset sha256: `%s`"%(rep["n_applications"],rep["seed"],rep["dataset_sha256"]),"","## Overall (micro)","",_table(["TP","FP","FN","precision","recall","F1","macro F1"],[[o[x] for x in ("tp","fp","fn","precision","recall","f1","macro_f1")]]),"","## Per issue","",_table(["issue","TP","FP","FN","precision","recall","F1"],[[i]+[m[x] for x in ("tp","fp","fn","precision","recall","f1")] for i,m in rep["per_issue"].items()]),"","## Staff / applicant burden","","- False flags per application: %s"%b["false_flags_per_application"],"- Applications with >=1 false flag: %s"%b["applications_with_false_flag_rate"],"- Missed-issue rate (FN / true issues): %s"%b["missed_issue_rate"],"- Applications with >=1 missed issue: %s"%b["applications_with_missed_issue_rate"],"","## Calibration","","ECE (%d bins): **%s**  |  Brier: %s  |  flags: %d"%(c["n_bins"],c["ece"],c["brier"],c["n_predictions"]),"",_table(["bin","count","mean conf","accuracy","gap"],[["[%.1f, %.1f)"%(r["lo"],r["hi"]),r["count"],r["mean_confidence"],r["accuracy"],r["gap"]] for r in c["bins"]]),"","## Recommendations",""]+["%d. %s"%(i+1,x) for i,x in enumerate(rep["recommendations"])]; return "\n".join(L)+"\n"
def write_reports(rep,out_dir,stem="sample_report"):
 os.makedirs(out_dir,exist_ok=True); jp=os.path.join(out_dir,stem+".json"); mp=os.path.join(out_dir,stem+".md")
 with open(jp,"w",encoding="utf-8",newline="\n") as f: f.write(json.dumps(rep,sort_keys=True,indent=2)+"\n")
 with open(mp,"w",encoding="utf-8",newline="\n") as f: f.write(render_markdown(rep))
 return jp,mp
