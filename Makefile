SHELL := /bin/bash
PREFIX ?= /root/autodl-tmp/abbeladder-env
IMAGE  ?= abbeladder:latest
MM     := docker/vendor/bin/micromamba

.PHONY: env check selfcheck image audit versions clean

## 建环境（无 Docker 机器；有 Docker 用 make image）
env:
	./native/setup.sh

## 检查器单元测试（秒级，不需要 MEEP；FFT 记账 + 分辨率测量）
check:
	./native/run.sh pytest

## 5 项物理自检（3–8 分钟）
selfcheck:
	./native/run.sh selfcheck

## 构建镜像（有 Docker 的机器）
image:
	./docker/build.sh $(IMAGE)

## 提交前审计（防 data/GT、日志、密钥入库）
audit:
	./scripts/audit_repo.sh --staged

## 锁定版本
versions:
	@mkdir -p env
	@{ echo "# AbbeLadder environment versions"; \
	   echo; echo "## micromamba list"; \
	   MAMBA_ROOT_PREFIX=/root/autodl-tmp/.mamba $(MM) list -p $(PREFIX); \
	   echo; echo "## pip freeze"; \
	   $(PREFIX)/bin/python -m pip freeze; } > env/versions.txt
	@echo "-> env/versions.txt"

clean:
	rm -rf runs/*
