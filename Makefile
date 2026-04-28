.PHONY: install dev lint test train deploy seed clean

install:
	python -m pip install -e .

dev:
	python -m pip install -e ".[dev,cdk,train]"

lint:
	ruff check .
	ruff format --check .
	mypy api/ pipeline/

test:
	pytest --cov=api --cov=pipeline --cov-report=term-missing

train:
	python -m model.train

layer:
	python scripts/build_layer.py

deploy:
	cd cdk && cdk deploy --all --require-approval never

seed:
	python scripts/seed_employees.py

clean:
	rm -rf cdk.out .pytest_cache htmlcov .coverage __pycache__
	find . -type d -name __pycache__ -exec rm -rf {} +
