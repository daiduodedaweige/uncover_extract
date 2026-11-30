PYTHON ?= python3
VDB ?= merged0608.vdb
RTL_ROOT ?= rtl
OUT ?= out/extrace_result/coverage-instances
METRICS ?= line tgl branch cond
TEST_ARGS ?= --all-tests
EXTRA_ARGS ?=

.DEFAULT_GOAL := extract
.PHONY: extract clean

extract:
	$(PYTHON) uncover_extract.py --vdb "$(VDB)" --rtl-root "$(RTL_ROOT)" \
		--metrics $(METRICS) $(TEST_ARGS) --out "$(OUT)" $(EXTRA_ARGS)

clean:
	bash clean.sh
