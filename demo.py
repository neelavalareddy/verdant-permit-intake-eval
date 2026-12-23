from verdant_eval.cli import run
def main():
    rep,dp,jp,mp=run(seed=42,n=600); o,b,c=rep["overall"],rep["burden"],rep["calibration"]
    print("SYNTHETIC DATA - fictional applications, simulated flagger")
    print("dataset:",dp,"sha256",rep["dataset_sha256"])
    print("overall precision %.4f recall %.4f F1 %.4f"%(o["precision"],o["recall"],o["f1"]))
    print("false flags/app %.4f  missed-issue rate %.4f"%(b["false_flags_per_application"],b["missed_issue_rate"]))
    print("ECE %.4f  Brier %.4f"%(c["ece"],c["brier"]))
    sb=rep["by_ordinance_version"]["delta_v2_minus_v1"]["per_issue"]["setback_violation"]; print("setback recall delta (v2 - v1): %+.4f"%sb["recall"])
    best=rep["review_queue"]["recommended"]; print("recommended review threshold:",best["threshold"] if best else None); print("reports:",jp,mp)
if __name__=="__main__": main()
