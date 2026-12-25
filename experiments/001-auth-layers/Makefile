.PHONY: test run

test: .venv/ready
	.venv/bin/python -m unittest -v test_lab

run: .venv/ready
	.venv/bin/python matrix.py

.venv/ready: requirements.txt
	python3 -m venv .venv
	.venv/bin/pip install --quiet --disable-pip-version-check -r requirements.txt
	touch $@
