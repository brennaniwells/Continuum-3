PYTHON ?= python3

.PHONY: help test demo check

help:
	@echo "make test   - run the prototype test suite"
	@echo "make demo   - run the end-to-end kernel walkthrough"
	@echo "make check  - test + demo"

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

demo:
	$(PYTHON) -m prototypes.python.demo

check: test demo
