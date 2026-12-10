# Convenience targets; thin wrappers over scripts/.
SHELL := /usr/bin/env bash
.DEFAULT_GOAL := help

.PHONY: help
help: ## show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

.PHONY: check builds
check: ## what App Store Connect still needs: make check BUNDLE=com.example.app (needs ASC_KEY_ID, ASC_ISSUER_ID)
	./scripts/asc.sh check $(BUNDLE)
builds: ## uploaded builds and their export compliance: make builds BUNDLE=com.example.app
	./scripts/asc.sh builds $(BUNDLE)

# Skills are self-contained: the scripts and examples they use are copied into them.
SUBMISSION := asc.py asc.sh archive-upload.sh inspect-archive.sh
SCREENSHOTS := asc.py asc.sh frame-screenshots.py
SANDBOX := inspect-archive.sh
.PHONY: sync-skills check-skills install-skills
sync-skills: ## copy scripts/ and examples/ into the skills that bundle them
	@for f in $(SUBMISSION); do cp scripts/$$f skills/app-store-submission/scripts/; done
	@for f in $(SCREENSHOTS); do cp scripts/$$f skills/app-store-screenshots/scripts/; done
	@for f in $(SANDBOX); do cp scripts/$$f skills/mac-app-store-sandbox/scripts/; done
	@cp examples/captions.json skills/app-store-screenshots/assets/
	@cp examples/helper.entitlements examples/mac-app.entitlements skills/mac-app-store-sandbox/assets/
	@echo "skills synced"
check-skills: ## validate skills, and that bundled copies match scripts/ and examples/
	python3 scripts/validate-skills.py skills
	@for f in $(SUBMISSION); do cmp -s scripts/$$f skills/app-store-submission/scripts/$$f || { echo "stale: app-store-submission/scripts/$$f (make sync-skills)"; exit 1; }; done
	@for f in $(SCREENSHOTS); do cmp -s scripts/$$f skills/app-store-screenshots/scripts/$$f || { echo "stale: app-store-screenshots/scripts/$$f"; exit 1; }; done
	@for f in $(SANDBOX); do cmp -s scripts/$$f skills/mac-app-store-sandbox/scripts/$$f || { echo "stale: mac-app-store-sandbox/scripts/$$f"; exit 1; }; done
	@cmp -s examples/captions.json skills/app-store-screenshots/assets/captions.json || { echo "stale captions.json"; exit 1; }
	@for f in helper.entitlements mac-app.entitlements; do cmp -s examples/$$f skills/mac-app-store-sandbox/assets/$$f || { echo "stale $$f"; exit 1; }; done
	@echo "skills are consistent"
install-skills: sync-skills ## install the skills to ~/.claude/skills
	./scripts/install-skills.sh

.PHONY: lint
lint: ## syntax-check every script and example
	@fail=0; for f in scripts/*.sh; do bash -n "$$f" || { echo "FAIL $$f"; fail=1; }; done; \
	for f in scripts/*.py; do python3 -m py_compile "$$f" || fail=1; done; \
	for f in examples/*.plist examples/*.entitlements; do plutil -lint -s "$$f" || fail=1; done; \
	python3 -m json.tool examples/captions.json >/dev/null || fail=1; \
	command -v shellcheck >/dev/null && shellcheck -S warning scripts/*.sh || true; \
	test $$fail -eq 0 && echo "all scripts and examples parse cleanly"
