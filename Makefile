.PHONY: test

test:
	@set -e; for dir in experiments/*/; do echo "== $$dir"; $(MAKE) --no-print-directory -C "$$dir" test; done
