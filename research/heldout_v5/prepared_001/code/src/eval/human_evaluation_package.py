"""Create the blinded human-evaluation package from frozen outputs only."""
from __future__ import annotations
import csv, hashlib, json, random
from pathlib import Path
from .controlled_experiment import _v3_items, _v4_items
from .experiment_adapter import load_items

SEEDS={"annotator_01":1101,"annotator_02":2202,"annotator_03":3303}
FORBIDDEN_METADATA=("condition","grounding_status","grounding_method","confidence","chain_status","human_validation","ground_truth","reviewer_rationale","evaluation_score","expected_answer")

def _neutral_evidence(item):
    ctx=item.model_context(); out={}
    for key,value in ctx.items():
        if key in {"case_id","claim_id","claim_text"}: continue
        if key=="claim_to_code_grounding":
            clean=[]
            for edge in value or []:
                clean.append({k:edge[k] for k in ("target_file","language","repository","commit_sha","source_location","evidence") if k in edge})
            if clean: out["Code and repository observations"]=clean
        elif key=="provenance_metadata":
            if value: out["Source provenance"]=value
        elif key=="knowledge_graph_edges":
            if value: out["Related technical context"]=value
        elif key=="multi_hop_reasoning_traces":
            if value: out["Reasoning context"]=value
        elif key=="repository_evidence":
            if value: out["Repository evidence"]=value
        elif key=="external_evidence":
            if value: out["External technical evidence"]=value
    return out or {"Available technical evidence":"No additional technical evidence was provided to the model for this item."}

def _items(root):
    setup=Path("chaincheck_experiment_setup_v1.zip"); exp=root/"experiments/controlled_experiment_v1"; e3=root/"experiments/e3_artifacts"
    e0=load_items("E0",setup); by={c:load_items(c,setup) for c in ("E0","E1","E2")}; all_items={"E0":by["E0"],"E1":by["E1"],"E2":by["E2"]}
    all_items["E3_v3"]=[]; all_items["E3_v4"]=[]
    for case in sorted({x.case_id for x in e0}):
        cs=[x for x in e0 if x.case_id==case]; all_items["E3_v3"]+=_v3_items(cs,e3,case); all_items["E3_v4"]+=_v4_items(cs,e3,case)
    results={x["condition"]+"/"+x["case_id"]+"/"+x["claim_id"]:x for x in json.loads((exp/"provenance/results.json").read_text())}
    rows=[]
    for condition,items in all_items.items():
        for item in items:
            key=condition+"/"+item.case_id+"/"+item.claim_id; r=results[key]
            raw=json.loads((exp/r["raw_path"]).read_text())["response"]
            rows.append({"heval_id":"", "case_name":item.case_id.replace("_"," ").title(), "claim_text":item.claim_text,
                         "available_evidence":json.dumps(_neutral_evidence(item),sort_keys=True,ensure_ascii=False),
                         "generated_question":raw,"_mapping":{"condition":condition,"case_id":item.case_id,"claim_id":item.claim_id,"original_question_id":key,"prompt_hash":r["prompt_hash"],"generation_timestamp":r["timestamp"]}})
    return rows

def build_package(root: Path):
    root=Path(root); out=root/"experiments/controlled_experiment_v1/human_evaluation"; rows=_items(root)
    assert len(rows)==100 and len({x["_mapping"]["original_question_id"] for x in rows})==100
    mapping=[]
    for i,row in enumerate(sorted(rows,key=lambda x:x["_mapping"]["original_question_id"]),1):
        row["heval_id"]=f"HEVAL-{i:04d}"; mapping.append({"heval_id":row["heval_id"],**row["_mapping"]})
    (out/"researcher_only").mkdir(parents=True,exist_ok=True)
    (out/"researcher_only/researcher_only_mapping.json").write_text(json.dumps(mapping,indent=2)+"\n")
    fields=["heval_id","case_name","claim_text","available_evidence","generated_question"]
    for name,seed in SEEDS.items():
        shuffled=list(rows); random.Random(seed).shuffle(shuffled); d=out/name; d.mkdir(parents=True,exist_ok=True)
        with (d/"blinded_questions.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows({k:r[k] for k in fields} for r in shuffled)
        (d/"package_metadata.json").write_text(json.dumps({"seed":seed,"item_count":len(shuffled),"randomized":True},indent=2)+"\n")
    return out
