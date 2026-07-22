# Population Health Risk Trend Analysis -- task runner
#
#   make install    install Python dependencies
#   make data       generate synthetic EHR extracts (10k patients)
#   make prep       run Pandas/NumPy indicator preparation
#   make build      load everything into the DuckDB warehouse
#   make analyze    run SQL analyses -> outputs/
#   make powerbi    export the Power BI star-schema dataset
#   make all        data -> prep -> build -> analyze -> powerbi
#   make clean      remove generated artifacts

PATIENTS ?= 10000
SEED     ?= 42
DB       ?= pophealth.duckdb

.PHONY: all install data prep build analyze powerbi clean

all: data prep build analyze powerbi

install:
	pip install -r requirements.txt

data:
	python src/generate_ehr_data.py --patients $(PATIENTS) --seed $(SEED) --out data

prep:
	python src/prepare_indicators.py --data data

build:
	python src/build_database.py --db $(DB) --data data

analyze:
	python src/run_analysis.py --db $(DB) --sql sql --out outputs

powerbi:
	python src/export_powerbi_dataset.py --db $(DB) --out powerbi/dataset

clean:
	rm -f data/*.parquet $(DB) $(DB).wal outputs/*.csv outputs/summary.md powerbi/dataset/*.csv
	@echo "Cleaned generated artifacts."
