.PHONY: help app dry test lint power agree clean

help:
	@echo "app    build label.html from items.json"
	@echo "dry    run the harness with no API calls"
	@echo "test   run the test suite"
	@echo "lint   byte-compile every module"
	@echo "power  run the design power simulation"
	@echo "agree  agreement over labels/*.csv"

app:
	python make_label_app.py

dry:
	python run_pilot.py --dry-run

test:
	python -m pytest tests -q

lint:
	python -m compileall -q agreement.py power.py run_pilot.py analyse_pilot.py \
		make_label_app.py make_design_figure.py build_pdfs.py check_quota.py

power:
	python power.py --quick

agree:
	python agreement.py "labels/*.csv"

clean:
	rm -rf __pycache__ tests/__pycache__ .pytest_cache
