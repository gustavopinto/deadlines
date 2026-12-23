PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.DEFAULT_GOAL := ajuda
.PHONY: ajuda instalar verificar verificar-tudo atualizar testar lint site limpar

ajuda: ## Lista os comandos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

$(VENV)/.pronto: pyproject.toml
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --quiet --disable-pip-version-check -e '.[dev]'
	@touch $@

instalar: $(VENV)/.pronto ## Cria o ambiente virtual e instala as dependências

verificar: instalar ## Confere os prazos dos próximos 60 dias
	@$(BIN)/deadlines-verificar $(ARGS) || [ $$? -eq 1 ]

verificar-tudo: instalar ## Confere todos os prazos futuros e os eventos "a definir"
	@$(BIN)/deadlines-verificar --todos $(ARGS) || [ $$? -eq 1 ]

atualizar: instalar ## Grava as mudanças seguras no JSON e lista o que falta conferir
	@$(BIN)/deadlines-verificar --atualizar $(ARGS) || [ $$? -eq 1 ]

testar: instalar ## Roda os testes (sem internet)
	$(BIN)/pytest -q

lint: instalar ## Analisa o código com o ruff
	$(BIN)/ruff check src tests

site: ## Abre o site em http://localhost:8080
	$(PYTHON) -m http.server 8080 --bind 127.0.0.1

limpar: ## Remove o ambiente virtual e os caches
	rm -rf $(VENV) .pytest_cache .ruff_cache src/*.egg-info
	find src tests -name __pycache__ -type d -prune -exec rm -rf {} +
