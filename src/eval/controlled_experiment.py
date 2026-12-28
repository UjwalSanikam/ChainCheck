"""Locked, single-pass controlled Ollama experiment runner.

This module is deliberately separate from production question generation. It
does no retries, no fallback generation, no evaluation, and never reads truth.
"""
from __future__ import annotations
import hashlib, json, os, platform, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from .experiment_adapter import ExperimentItem, load_items
from .experiment_generation import SYSTEM_PROMPT, build_prompt, validate_question, OLLAMA_MODEL_TAG, OLLAMA_TEMPERATURE, MAX_GENERATION_TOKENS

EXPECTED_DIGEST = "dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364"
CONDITIONS = ("E0", "E1", "E2", "E3_v3", "E3_v4")

def _api(host: str, path: str, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(host.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urlopen(req, timeout=120) as response:
        return response.read()

def ollama_preflight(host="http://127.0.0.1:11434"):
    data = json.loads(_api(host, "/api/tags"))
    model = next((m for m in data.get("models", []) if m.get("name") == OLLAMA_MODEL_TAG), None)
    if model is None: raise RuntimeError(f"required model missing: {OLLAMA_MODEL_TAG}")
    if model.get("digest") != EXPECTED_DIGEST: raise RuntimeError(f"digest mismatch: {model.get('digest')}")
    return {"reachable": True, "model": model.get("name"), "digest": model.get("digest")}

def _v4_items(spec_items, artifacts: Path, case_id: str):
    context = json.loads((artifacts / case_id / "processed/e3_context.json").read_text())
    edges = json.loads((artifacts.parent / "e3_artifacts_v4" / case_id / "v4_claim_code_grounding.json").read_text(encoding="utf-8"))["edges"]
    by_id = {c["claim_id"]: c for c in context["claims"]}
    out=[]
    for base in spec_items:
        c=by_id[base.claim_id]
        evidence={k:c.get(k,{}) for k in ("repository_evidence","external_evidence","knowledge_graph_edges","multi_hop_reasoning_traces","provenance_metadata")}
        evidence["claim_to_code_grounding"]=[e for e in edges if e["claim_id"]==base.claim_id]
        out.append(ExperimentItem("E3",base.case_id,base.claim_id,base.claim_text,evidence))
    return out

def _v3_items(spec_items, artifacts: Path, case_id: str):
    context = json.loads((artifacts / case_id / "processed/e3_context.json").read_text())
    by_id={c["claim_id"]:c for c in context["claims"]}; out=[]
    for base in spec_items:
        c=by_id[base.claim_id]
        out.append(ExperimentItem("E3",base.case_id,base.claim_id,base.claim_text,{k:c.get(k,{}) for k in ("repository_evidence","external_evidence","claim_to_code_grounding","knowledge_graph_edges","multi_hop_reasoning_traces","provenance_metadata")}))
    return out

def prepare_prompts(setup_zip: Path, root: Path):
    base={c:load_items(c,setup_zip) for c in ("E0","E1","E2")}
    e3base=load_items("E0",setup_zip); artifacts=root/"experiments/e3_artifacts"
    all_items={"E0":base["E0"],"E1":base["E1"],"E2":base["E2"]}
    all_items["E3_v3"]=[]; all_items["E3_v4"]=[]
    for case in sorted({x.case_id for x in e3base}):
        claims=[x for x in e3base if x.case_id==case]
        all_items["E3_v3"] += _v3_items(claims,artifacts,case)
        all_items["E3_v4"] += _v4_items(claims,artifacts,case)
    for condition in CONDITIONS:
        all_items[condition].sort(key=lambda x:(x.case_id,x.claim_id))
    for condition,items in all_items.items():
        for item in items:
            prompt=build_prompt(item)
            yield condition,item,prompt

def run_experiment(setup_zip: Path, root: Path, out: Path, host="http://127.0.0.1:11434"):
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"refusing to overwrite an existing research run: {out}")
    from .e3_adapter import load_case_specs, _verify_repo, GROUNDING_SHA
    root = Path(root).resolve()
    actual = hashlib.sha256((root / "src/grounding/claim_to_code_grounding.py").read_bytes()).hexdigest()
    if actual != GROUNDING_SHA:
        raise ValueError("frozen v3 implementation checksum mismatch")
    for spec in load_case_specs(setup_zip, root / "config/repository_manifest.json"):
        _verify_repo(spec)
    prepared_inputs = list(prepare_prompts(setup_zip, root))
    expected = {(x.case_id, x.claim_id) for x in load_items("E0", setup_zip)}
    for condition in CONDITIONS:
        units = [(x.case_id, x.claim_id) for c, x, _ in prepared_inputs if c == condition]
        if len(units) != len(expected) or set(units) != expected:
            raise ValueError(f"incomplete or duplicated claim identities for {condition}")
    pre=ollama_preflight(host); out.mkdir(parents=True,exist_ok=False)
    config={"model":OLLAMA_MODEL_TAG,"digest":pre["digest"],"temperature":0,"max_tokens":512,"questions_per_claim":1,"conditions":list(CONDITIONS),"retry_policy":"none","system_prompt_version":"experiment-neutral-v1"}
    (out/"config").mkdir(exist_ok=True); (out/"config/model_config.json").write_text(json.dumps(config,indent=2)+"\n"); (out/"config/experiment_config.json").write_text(json.dumps(config,indent=2)+"\n"); (out/"config/prompt_config.json").write_text(json.dumps({"system_prompt":SYSTEM_PROMPT,"system_prompt_version":"experiment-neutral-v1"},indent=2)+"\n")
    prepared=[]
    for condition,item,prompt in prepared_inputs:
        ph=hashlib.sha256(prompt.encode()).hexdigest(); stem=f"{condition}/{item.case_id}/{item.claim_id}"
        pp=out/"prompts"/(stem+".txt"); pp.parent.mkdir(parents=True,exist_ok=True)
        pp.write_bytes(prompt.encode("utf-8"))
        prepared.append({"condition":condition,"case_id":item.case_id,"claim_id":item.claim_id,"prompt_hash":ph,"prompt_path":str(pp.relative_to(out)),"model":OLLAMA_MODEL_TAG,"digest":pre["digest"],"temperature":0,"max_tokens":512,"system_prompt_version":"experiment-neutral-v1"})
    (out/"config/prompt_manifest.json").write_text(json.dumps(prepared,indent=2)+"\n")
    results=[]; started_all=time.perf_counter()
    for meta in prepared:
        condition,case,claim=meta["condition"],meta["case_id"],meta["claim_id"]; prompt=(out/meta["prompt_path"]).read_text(); t=time.perf_counter(); timestamp=datetime.now(timezone.utc).isoformat()
        raw_path=out/"raw_outputs"/condition/case/(claim+".json"); norm_path=out/"normalized_outputs"/condition/case/(claim+".json"); raw_path.parent.mkdir(parents=True,exist_ok=True); norm_path.parent.mkdir(parents=True,exist_ok=True)
        status="SUCCESS"; question=None; failure=None; raw=b""
        try:
            raw=_api(host,"/api/generate",{"model":OLLAMA_MODEL_TAG,"prompt":prompt,"system":SYSTEM_PROMPT,"stream":False,"options":{"temperature":0,"num_predict":512}})
            raw_path.write_bytes(raw); response=json.loads(raw); text=response.get("response",""); question=validate_question(text); norm_path.write_text(json.dumps({"question":question},indent=2)+"\n")
        except Exception as exc:
            status="FAILED"; failure={"error_type":type(exc).__name__,"error_message":str(exc),"retry_count":0}; raw_path.write_bytes(raw); norm_path.write_text(json.dumps({"question":None},indent=2)+"\n")
            fp=out/"failures/failures.json"; fp.parent.mkdir(exist_ok=True); existing=json.loads(fp.read_text()) if fp.exists() else []; existing.append({**meta,"status":status,**failure}); fp.write_text(json.dumps(existing,indent=2)+"\n")
        results.append({**meta,"status":status,"question":question,"timestamp":timestamp,"elapsed_seconds":round(time.perf_counter()-t,6),"raw_path":str(raw_path.relative_to(out)),"normalized_path":str(norm_path.relative_to(out)),"failure":failure})
    (out/"provenance/results.json").parent.mkdir(exist_ok=True); (out/"provenance/results.json").write_text(json.dumps(results,indent=2)+"\n")
    (out/"manifest.json").write_text(json.dumps({"experiment":"controlled_chaincheck_v1","generated":datetime.now(timezone.utc).isoformat(),"total":len(results),"successful":sum(x["status"]=="SUCCESS" for x in results),"failed":sum(x["status"]=="FAILED" for x in results),"elapsed_seconds":round(time.perf_counter()-started_all,3),"environment":{"platform":platform.platform(),"python":platform.python_version(),"ollama_host":host},"config":config},indent=2)+"\n")
    return pre,results
