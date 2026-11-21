import csv, json
from pathlib import Path

ROOT=Path(__file__).parents[1]
PACKAGE=ROOT/"experiments/controlled_experiment_v1/human_evaluation"

def test_three_blinded_packages_have_same_100_item_set():
    sets=[]
    for name in ("annotator_01","annotator_02","annotator_03"):
        rows=list(csv.DictReader((PACKAGE/name/"blinded_questions.csv").open()))
        assert len(rows)==100 and len({r["heval_id"] for r in rows})==100
        sets.append([r["heval_id"] for r in rows])
    assert set(sets[0])==set(sets[1])==set(sets[2])
    assert sets[0]!=sets[1] and sets[1]!=sets[2]

def test_researcher_mapping_is_complete_and_not_in_blinded_csv():
    mapping=json.loads((PACKAGE/"researcher_only/researcher_only_mapping.json").read_text())
    assert len(mapping)==100 and len({x["heval_id"] for x in mapping})==100
    assert {x["condition"] for x in mapping}=={"E0","E1","E2","E3_v3","E3_v4"}
    assert all("condition" not in r for p in PACKAGE.glob("annotator_*/blinded_questions.csv") for r in csv.DictReader(p.open()))

def test_blinded_fields_contain_no_experiment_metadata_keys():
    forbidden=("condition","grounding_status","grounding_method","chain_status","human_validation","ground_truth","reviewer_rationale","evaluation_score","expected_answer")
    for p in PACKAGE.glob("annotator_*/blinded_questions.csv"):
        rows=list(csv.DictReader(p.open()))
        for row in rows:
            assert not any(k in row for k in forbidden)
            assert row["generated_question"]
