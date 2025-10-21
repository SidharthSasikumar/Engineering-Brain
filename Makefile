.PHONY: install run ingest-api eval test lint

install:
pip install -r requirements.txt

run:
uvicorn api.app:app --reload

ingest-git:
python ingest/cli.py load-git --repo $$REPO --tenant-id $$TENANT --groups $$GROUPS

ingest-confluence:
python ingest/cli.py load-confluence --space $$SPACE --tenant-id $$TENANT --groups $$GROUPS

ingest-jira:
python ingest/cli.py load-jira --project $$PROJECT --tenant-id $$TENANT --groups $$GROUPS

ingest-spec:
python ingest/cli.py load-spec --file $$FILE --tenant-id $$TENANT --groups $$GROUPS

eval:
python scripts/run_ragas_eval.py --fixture fixtures/sample_corpus

test:
pytest
