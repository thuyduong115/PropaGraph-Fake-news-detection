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

# compose chạy với -f infra/... sẽ tìm infra/.env, nên chỉ rõ .env ở gốc repo
COMPOSE = docker compose --env-file .env -f infra/docker-compose.yml

docker:
	$(COMPOSE) up --build

db:
	$(COMPOSE) up -d db
