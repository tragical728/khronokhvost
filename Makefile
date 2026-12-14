PY ?= python3

.PHONY: run test docs

run:
	$(PY) main.py --player Alex --difficulty normal

test:
	$(PY) -m unittest discover -s tests -v

docs:
	$(PY) -m sphinx -b html -d build/doctrees docs docs/html
