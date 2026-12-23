import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from verdant_eval import metrics as M
from verdant_eval.report import build_report, render_markdown, write_reports
from verdant_eval.synth import dataset_hash, generate_dataset, ground_truth, load_jsonl, save_jsonl
def _app(i,ptype,ver,truth,preds): return {"id":"FIX-%d"%i,"permit_type":ptype,"ordinance_version":ver,"truth_issues":truth,"predicted":[{"issue":k,"confidence":c} for k,c in preds]}
FIXTURE=[_app(1,"fence","v1",["missing_doc"],[("missing_doc",.9)]),_app(2,"adu","v1",[],[("parking_shortfall",.8)]),_app(3,"adu","v2",["setback_violation","parking_shortfall"],[("parking_shortfall",.7)]),_app(4,"deck","v2",["setback_violation"],[])]
class MetricMath(unittest.TestCase):
 def test_prf_values(self): self.assertEqual(M.prf(8,2,4)["precision"],.8); self.assertAlmostEqual(M.prf(8,2,4)["recall"],.6667,4); self.assertAlmostEqual(M.prf(8,2,4)["f1"],.7273,4)
 def test_prf_zero_division(self): self.assertEqual((M.prf(0,0,0)["precision"],M.prf(0,0,0)["recall"],M.prf(0,0,0)["f1"]),(0.,0.,0.))
 def test_per_issue_and_overall_fixture(self):
  pi=M.per_issue(FIXTURE); self.assertEqual((pi["missing_doc"]["tp"],pi["missing_doc"]["fp"]),(1,0)); p=pi["parking_shortfall"]; self.assertEqual((p["tp"],p["fp"],p["fn"]),(1,1,0)); self.assertAlmostEqual(p["precision"],.5); self.assertAlmostEqual(p["f1"],.6667,4); self.assertEqual(pi["setback_violation"]["fn"],2); o=M.overall(FIXTURE); self.assertEqual((o["tp"],o["fp"],o["fn"]),(2,1,2)); self.assertAlmostEqual(o["precision"],.6667,4); self.assertAlmostEqual(o["recall"],.5); self.assertAlmostEqual(o["f1"],.5714,4)
 def test_burden_fixture(self):
  b=M.burden(FIXTURE); self.assertAlmostEqual(b["false_flags_per_application"],.25); self.assertAlmostEqual(b["missed_issue_rate"],.5); self.assertAlmostEqual(b["applications_with_missed_issue_rate"],.5); self.assertAlmostEqual(b["applications_with_false_flag_rate"],.25)
class Calibration(unittest.TestCase):
 def test_ece_and_brier_fixture(self):
  c=M.calibration(FIXTURE); self.assertEqual(c["n_predictions"],3); self.assertAlmostEqual(c["ece"],.4,4); self.assertAlmostEqual(c["brier"],.2467,4); self.assertEqual([b["count"] for b in c["bins"]],[1,1,1])
 def test_confidence_one_in_last_bin(self):
  c=M.calibration([_app(1,"fence","v1",["missing_doc"],[("missing_doc",1.)])]); self.assertEqual(c["bins"][0]["lo"],.9); self.assertAlmostEqual(c["ece"],0.)
 def test_perfect_calibration_zero_ece(self):
  apps=[_app(i,"fence","v1",["missing_doc"] if i<1 else [],[("missing_doc",.5)]) for i in range(2)]; self.assertAlmostEqual(M.calibration(apps)["ece"],0.)
class DriftSplit(unittest.TestCase):
 def test_fixture_split(self):
  d=M.drift(FIXTURE); self.assertEqual(d["v1"]["n_applications"],2); self.assertEqual(d["v2"]["n_applications"],2); self.assertAlmostEqual(d["v1"]["overall"]["recall"],1.); self.assertAlmostEqual(d["v2"]["overall"]["recall"],.3333,4); self.assertAlmostEqual(d["delta_v2_minus_v1"]["overall"]["recall"],-.6667,3)
 def test_ground_truth_threshold_changes(self):
  app={"permit_type":"deck","documents":["site_plan","structural_drawings","survey"],"setback_ft":6.,"height_ft":10.,"parking_spaces":None,"survey_age_days":100,"address_site":"1 A St","address_form":"1 A St"}; self.assertEqual(ground_truth(dict(app,ordinance_version="v1")),[]); self.assertEqual(ground_truth(dict(app,ordinance_version="v2")),["setback_violation"])
 def test_planted_patterns_visible(self):
  apps=generate_dataset(600,42); d=M.drift(apps)["delta_v2_minus_v1"]["per_issue"]["setback_violation"]; self.assertLess(d["recall"],-.10); pi=M.per_issue(apps); self.assertGreater(pi["missing_doc"]["precision"],.9); self.assertLess(pi["parking_shortfall"]["precision"],pi["missing_doc"]["precision"])
class QueueTradeoff(unittest.TestCase):
 def test_monotonic(self):
  rows=M.queue_tradeoff(generate_dataset(300,7))
  for a,b in zip(rows,rows[1:]): self.assertGreaterEqual(a["coverage"],b["coverage"]); self.assertGreaterEqual(a["residual_false_flags"],b["residual_false_flags"]); self.assertLessEqual(a["human_review_flags"],b["human_review_flags"])
 def test_fixture_threshold(self):
  row=M.queue_tradeoff(FIXTURE,(.75,))[0]; self.assertEqual((row["auto_flags"],row["human_review_flags"]),(2,1)); self.assertEqual(row["residual_false_flags"],1); self.assertAlmostEqual(row["coverage"],.6667,4)
 def test_recommend_threshold(self): self.assertEqual(M.recommend_threshold(M.queue_tradeoff(FIXTURE,(.5,.85)),0.)["threshold"],.85)
class Determinism(unittest.TestCase):
 def test_same_seed_same_hash(self): self.assertEqual(dataset_hash(generate_dataset(120,42)),dataset_hash(generate_dataset(120,42))); self.assertNotEqual(dataset_hash(generate_dataset(120,42)),dataset_hash(generate_dataset(120,43)))
 def test_report_identical(self): self.assertEqual(json.dumps(build_report(generate_dataset(150,5),5),sort_keys=True),json.dumps(build_report(generate_dataset(150,5),5),sort_keys=True))
 def test_jsonl_roundtrip(self):
  apps=generate_dataset(50,3)
  with tempfile.TemporaryDirectory() as d:
   p=os.path.join(d,"x.jsonl"); save_jsonl(apps,p,seed=3); self.assertEqual(dataset_hash(load_jsonl(p)),dataset_hash(apps))
 def test_all_records_marked_synthetic(self): self.assertTrue(all(a["synthetic"] for a in generate_dataset(50,1)))
class ReportGeneration(unittest.TestCase):
 def test_write_reports(self):
  rep=build_report(generate_dataset(200,11),11)
  for k in ("overall","per_issue","burden","calibration","by_permit_type","by_ordinance_version","review_queue","failure_examples","recommendations"): self.assertIn(k,rep)
  with tempfile.TemporaryDirectory() as d:
   jp,mp=write_reports(rep,d)
   with open(jp,encoding="utf-8") as fh: self.assertEqual(json.load(fh)["n_applications"],200)
   with open(mp,encoding="utf-8") as fh: md=fh.read()
  self.assertIn("SYNTHETIC",md); self.assertIn("## Recommendations",md); self.assertEqual(md,render_markdown(rep))
if __name__=="__main__": unittest.main()
