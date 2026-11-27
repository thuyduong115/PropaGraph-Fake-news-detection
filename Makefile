# Dùng trên Linux / WSL / CI. Trên Windows không có make: python tools/run.py <lệnh>
PY ?= python

.PHONY: setup dev web test lint format check docker db

setup:
	$(PY) tools/run.py setup

dev:
	$(PY) tools/run.py dev

test:
	$(PY) tools/run.py test

lint:
	$(PY) tools/run.py lint

format:
	$(PY) tools/run.py format

check:
	$(PY) tools/check_artifacts.py

web:
	$(PY) tools/run.py web

docker:
	docker compose -f infra/docker-compose.yml up --build

db:
	docker compose -f infra/docker-compose.yml up -d db
