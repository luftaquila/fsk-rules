NODE ?= node
BASE ?= /

.DEFAULT_GOAL := all
.PHONY: all tools pdf web serve clean help

all: pdf web

node_modules: package.json package-lock.json
	npm ci
	@touch node_modules

tools: node_modules
	$(NODE) tools/fetch.ts

pdf: tools
	$(NODE) tools/pdf.ts out/rules.pdf

web: tools
	$(NODE) tools/web.ts --base $(BASE) out/web

serve: web
	python3 -m http.server 8000 --directory out/web

clean:
	rm -rf .build out

help:
	@echo "make              PDF와 웹 문서 빌드"
	@echo "make pdf          out/rules.pdf"
	@echo "make web          out/web (BASE=/경로/ 로 게시 경로 지정, 기본 /)"
	@echo "make serve        웹 문서를 http://localhost:8000 에서 보기 (BASE=/ 일 때)"
	@echo "make tools        Pandoc, Typst 내려받기 (빌드 때 자동)"
	@echo "make clean        빌드 결과 삭제"
