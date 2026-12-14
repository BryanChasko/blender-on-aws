SCRIPTS := bin/blender-ec2 bin/pack-webp provision/launch.sh provision/user-data.sh $(wildcard examples/*/*.sh)
PY := $(wildcard examples/*/*.py tools/*/*.py)
JSON := $(wildcard iam/*.json)
DOCS := $(shell find . -name '*.md' -not -path './.scratch/*' -not -path './.git/*' -not -path './infra/*/node_modules/*') $(SCRIPTS) $(PY) $(JSON)

.PHONY: check
check:
	@for f in $(SCRIPTS); do bash -n "$$f" || exit 1; done
	@shellcheck -S warning $(SCRIPTS)
	@python3 -m py_compile $(PY)
	@for f in $(JSON); do python3 -m json.tool "$$f" >/dev/null || exit 1; done
	@python3 bin/check-docs $(DOCS)
	@$(MAKE) --no-print-directory iac
	@echo "check ok"

# iac: validate the three infrastructure-as-code samples under infra/. each sample has a separate validator. the cdk
# dependencies and the sam and cdk build output are removed at the end, so the docs scan in check never reads them.
.PHONY: iac
iac:
	@status=0; \
	cfn-lint infra/cloudformation/*.yaml || status=1; \
	(cd infra/sam && sam validate --lint && sam build && python3 -m pytest -q -p no:cacheprovider functions) || status=1; \
	(cd infra/cdk && npm ci --no-audit --no-fund && npx cdk synth --quiet >/dev/null) || status=1; \
	rm -rf infra/cdk/node_modules infra/cdk/cdk.out infra/sam/.aws-sam; \
	exit $$status
