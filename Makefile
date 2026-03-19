.PHONY: install setup generate features train evaluate serve test

install:
	pip install -r requirements.txt

setup:
	mkdir -p data/raw data/processed data/scraped models notebooks tests src

generate:
	python src/scraper.py

features:
	python src/features.py

train:
	python src/train.py

evaluate:
	python src/evaluate.py

serve:
	uvicorn src.api:app --reload

test:
	pytest tests/
