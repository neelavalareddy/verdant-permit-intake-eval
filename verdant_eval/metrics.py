import math
from .synth import ISSUES, ORDINANCES
DEFAULT_THRESHOLDS = tuple(round(0.50 + 0.05 * i, 2) for i in range(10))
def prf(tp, fp, fn):
    p=tp/(tp+fp) if tp+fp else 0.0; r=tp/(tp+fn) if tp+fn else 0.0; f=2*p*r/(p+r) if p+r else 0.0
    return {"tp":tp,"fp":fp,"fn":fn,"precision":round(p,4),"recall":round(r,4),"f1":round(f,4)}
def outcomes(app):
    truth=set(app["truth_issues"]); pred={p["issue"] for p in app["predicted"]}; return truth&pred,pred-truth,truth-pred
def confusion(apps):
    counts={i:[0,0,0] for i in ISSUES}
    for app in apps:
        for k,group in enumerate(outcomes(app)):
            for issue in group: counts.setdefault(issue,[0,0,0])[k]+=1
    return counts
def per_issue(apps): return {i:prf(*c) for i,c in confusion(apps).items()}
def overall(apps):
    counts=confusion(apps); res=prf(sum(c[0] for c in counts.values()),sum(c[1] for c in counts.values()),sum(c[2] for c in counts.values())); active=[prf(*c)["f1"] for c in counts.values() if sum(c)]; res["macro_f1"]=round(sum(active)/len(active),4) if active else 0.0; return res
def burden(apps):
    n=len(apps); fp_total=fn_total=true_total=flags=apps_fp=apps_fn=0
    for app in apps:
        _,fp,fn=outcomes(app); fp_total+=len(fp); fn_total+=len(fn); true_total+=len(app["truth_issues"]); flags+=len(app["predicted"]); apps_fp+=bool(fp); apps_fn+=bool(fn)
    return {"n_applications":n,"flags_per_application":round(flags/n,4) if n else 0.0,"false_flags_per_application":round(fp_total/n,4) if n else 0.0,"applications_with_false_flag_rate":round(apps_fp/n,4) if n else 0.0,"missed_issue_rate":round(fn_total/true_total,4) if true_total else 0.0,"applications_with_missed_issue_rate":round(apps_fn/n,4) if n else 0.0,"true_issues":true_total,"false_flags":fp_total,"missed_issues":fn_total}
def _bin_index(conf,n_bins): return min(int(math.floor(round(conf*n_bins,9))),n_bins-1)
def calibration(apps,n_bins=10):
    bins=[[0,0.0,0] for _ in range(n_bins)]; brier=total=0
    for app in apps:
        truth=set(app["truth_issues"])
        for p in app["predicted"]:
            ok=int(p["issue"] in truth); b=bins[_bin_index(p["confidence"],n_bins)]; b[0]+=1; b[1]+=p["confidence"]; b[2]+=ok; brier+=(p["confidence"]-ok)**2; total+=1
    rows=[]; ece=0.0
    for i,(cnt,csum,corr) in enumerate(bins):
        if cnt:
            mc,acc=csum/cnt,corr/cnt; ece+=cnt/total*abs(acc-mc); rows.append({"lo":round(i/n_bins,4),"hi":round((i+1)/n_bins,4),"count":cnt,"mean_confidence":round(mc,4),"accuracy":round(acc,4),"gap":round(acc-mc,4)})
    return {"n_predictions":total,"n_bins":n_bins,"ece":round(ece,4),"brier":round(brier/total,4) if total else 0.0,"bins":rows}
def slice_by(apps,key):
    groups={}
    for app in apps: groups.setdefault(app[key],[]).append(app)
    out={}
    for k in sorted(groups):
        res=overall(groups[k]); b=burden(groups[k]); res.update(n_applications=b["n_applications"],false_flags_per_application=b["false_flags_per_application"],missed_issue_rate=b["missed_issue_rate"]); out[k]=res
    return out
def drift(apps):
    res={}
    for v in sorted(ORDINANCES):
        sub=[a for a in apps if a["ordinance_version"]==v]; res[v]={"overall":overall(sub),"per_issue":per_issue(sub),"n_applications":len(sub)}
    delta={"overall":{},"per_issue":{}}
    if "v1" in res and "v2" in res:
        for m in ("precision","recall","f1"): delta["overall"][m]=round(res["v2"]["overall"][m]-res["v1"]["overall"][m],4)
        for issue in ISSUES: delta["per_issue"][issue]={m:round(res["v2"]["per_issue"][issue][m]-res["v1"]["per_issue"][issue][m],4) for m in ("precision","recall","f1")}
    res["delta_v2_minus_v1"]=delta; return res
def queue_tradeoff(apps,thresholds=DEFAULT_THRESHOLDS):
    flags=[]
    for app in apps:
        truth=set(app["truth_issues"]); flags.extend((p["confidence"],p["issue"] in truth) for p in app["predicted"])
    total,n=len(flags),len(apps); rows=[]
    for t in sorted(thresholds):
        auto=[ok for c,ok in flags if c>=t]; fp=sum(not ok for ok in auto); human=total-len(auto); rows.append({"threshold":t,"auto_flags":len(auto),"human_review_flags":human,"coverage":round(len(auto)/total,4) if total else 0.0,"residual_false_flags":fp,"residual_false_flag_rate":round(fp/len(auto),4) if auto else 0.0,"residual_false_flags_per_100_apps":round(100.0*fp/n,2) if n else 0.0,"human_reviews_per_100_apps":round(100.0*human/n,2) if n else 0.0})
    return rows
def recommend_threshold(rows,max_false_flag_rate=0.02):
    return next((row for row in rows if row["auto_flags"] and row["residual_false_flag_rate"]<=max_false_flag_rate),None)
def _evidence(app,issue):
    if issue=="missing_doc": return {"missing":[d for d in app["required_documents"] if d not in app["documents"]]}
    if issue=="setback_violation": return {"setback_ft":app["setback_ft"],"min_setback_ft":ORDINANCES[app["ordinance_version"]]["min_setback_ft"]}
    if issue=="height_violation": return {"height_ft":app["height_ft"],"limit_ft":app["height_limit_ft"]}
    if issue=="parking_shortfall": return {"parking_spaces":app["parking_spaces"]}
    if issue=="expired_survey": return {"survey_age_days":app["survey_age_days"]}
    return {"address_site":app["address_site"],"address_form":app["address_form"]}
def failure_examples(apps,k=5):
    false_flags=[]; missed=[]; fn_counts={i:c[2] for i,c in confusion(apps).items()}
    for app in apps:
        conf={p["issue"]:p["confidence"] for p in app["predicted"]}; _,fp,fn=outcomes(app); base={"id":app["id"],"permit_type":app["permit_type"],"ordinance_version":app["ordinance_version"]}
        for issue in fp: false_flags.append(dict(base,issue=issue,confidence=conf[issue],evidence=_evidence(app,issue)))
        for issue in fn: missed.append(dict(base,issue=issue,evidence=_evidence(app,issue)))
    false_flags.sort(key=lambda r:(-r["confidence"],r["id"],r["issue"])); missed.sort(key=lambda r:(-fn_counts[r["issue"]],r["id"])); return {"top_confident_false_flags":false_flags[:k],"top_missed_issues":missed[:k]}
