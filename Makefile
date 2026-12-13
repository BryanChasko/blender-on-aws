SCRIPTS := bin/blender-box bin/pack-webp provision/launch.sh provision/user-data.sh $(wildcard examples/*/*.sh)
PY := $(wildcard examples/*/*.py)
JSON := $(wildcard iam/*.json)
DOCS := $(shell find . -name '*.md' -not -path './.scratch/*' -not -path './.git/*') $(SCRIPTS) $(PY) $(JSON)

.PHONY: check
check:
	@for f in $(SCRIPTS); do bash -n "$$f" || exit 1; done
	@shellcheck -S warning $(SCRIPTS)
	@python3 -m py_compile $(PY)
	@for f in $(JSON); do python3 -m json.tool "$$f" >/dev/null || exit 1; done
	@python3 bin/check-docs $(DOCS)
	@echo "check ok"
