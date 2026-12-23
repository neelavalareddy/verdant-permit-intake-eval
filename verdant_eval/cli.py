import argparse
import os
from .report import build_report, write_reports
from .synth import dataset_hash, generate_dataset, load_jsonl, save_jsonl
def run(seed=42,n=600,data_dir="data",out_dir="reports"):
    apps=generate_dataset(n=n,seed=seed); os.makedirs(data_dir,exist_ok=True); data_path=os.path.join(data_dir,"synthetic_permits_%d.jsonl"%n); save_jsonl(apps,data_path,seed=seed); rep=build_report(apps,seed=seed); jp,mp=write_reports(rep,out_dir); return rep,data_path,jp,mp
def main(argv=None):
    ap=argparse.ArgumentParser(prog="verdant_eval",description="SYNTHETIC permit-intake flag eval"); sub=ap.add_subparsers(dest="cmd",required=True)
    g=sub.add_parser("generate"); g.add_argument("--seed",type=int,default=42); g.add_argument("--n",type=int,default=600); g.add_argument("--out",default="data/synthetic_permits_600.jsonl")
    e=sub.add_parser("evaluate"); e.add_argument("--data",required=True); e.add_argument("--out-dir",default="reports"); e.add_argument("--seed",type=int,default=None)
    r=sub.add_parser("run"); r.add_argument("--seed",type=int,default=42); r.add_argument("--n",type=int,default=600); r.add_argument("--data-dir",default="data"); r.add_argument("--out-dir",default="reports")
    a=ap.parse_args(argv)
    if a.cmd=="generate":
        apps=generate_dataset(n=a.n,seed=a.seed); d=os.path.dirname(a.out)
        if d: os.makedirs(d,exist_ok=True)
        save_jsonl(apps,a.out,seed=a.seed); print("wrote %s (%d SYNTHETIC apps, sha256 %s)"%(a.out,len(apps),dataset_hash(apps)))
    elif a.cmd=="evaluate":
        apps=load_jsonl(a.data); jp,mp=write_reports(build_report(apps,seed=a.seed),a.out_dir); print("wrote %s and %s"%(jp,mp))
    else:
        rep,dp,jp,mp=run(a.seed,a.n,a.data_dir,a.out_dir); print("wrote %s, %s, %s"%(dp,jp,mp))
    return 0
