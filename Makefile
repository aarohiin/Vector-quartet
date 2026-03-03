# Bharat Sewa Assistant - Makefile
# Quick commands for development and deployment

.PHONY: help setup deploy-infra deploy-lambda deploy-frontend deploy-all seed-data test clean

# Default target
help:
	@echo "Bharat Sewa Assistant - Available Commands"
	@echo "=========================================="
	@echo "make setup           - Setup local development environment"
	@echo "make deploy-infra    - Deploy Terraform infrastructure"
	@echo "make deploy-lambda   - Build and deploy Lambda functions"
	@echo "make deploy-frontend - Build and deploy frontend"
	@echo "make deploy-all      - Deploy everything"
	@echo "make seed-data       - Seed initial scheme data"
	@echo "make test            - Run tests"
	@echo "make clean           - Clean build artifacts"
	@echo ""
	@echo "Environment: ENV=dev|staging|prod (default: dev)"

# Variables
ENV ?= dev
AWS_REGION ?= us-east-1
PROJECT_NAME = bharat-sewa

# Setup local environment
setup:
	@echo "Setting up local development environment..."
	cd scripts && ./setup-local.sh

# Deploy infrastructure
deploy-infra:
	@echo "Deploying infrastructure to $(ENV)..."
	cd scripts && ./deploy.sh $(ENV) infra

# Deploy Lambda functions
deploy-lambda:
	@echo "Deploying Lambda functions to $(ENV)..."
	cd scripts && ./deploy.sh $(ENV) lambda

# Deploy frontend
deploy-frontend:
	@echo "Deploying frontend to $(ENV)..."
	cd scripts && ./deploy.sh $(ENV) frontend

# Deploy everything
deploy-all:
	@echo "Deploying everything to $(ENV)..."
	cd scripts && ./deploy.sh $(ENV) all

# Seed data
seed-data:
	@echo "Seeding data to $(ENV)..."
	cd scripts && ./deploy.sh $(ENV) data

# Run tests
test:
	@echo "Running tests..."
	cd backend/layers/common-python && python -m pytest tests/ -v || true
	cd ../../..

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.zip" -delete 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".terraform" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "tfplan" -delete 2>/dev/null || true
	@echo "Clean complete"

# Build Lambda layer
build-layer:
	@echo "Building Lambda layer..."
	cd backend/layers/common-python && \
	pip install -r requirements.txt -t python/lib/python3.11/site-packages/ && \
	zip -r common-layer.zip python/

# Build Lambda functions
build-lambdas:
	@echo "Building Lambda functions..."
	cd backend/lambdas/voice-handler && zip -r function.zip . -x "*.pyc" -x "__pycache__/*"
	cd ../eligibility-engine && zip -r function.zip . -x "*.pyc" -x "__pycache__/*"
	cd ../data-processor && zip -r function.zip . -x "*.pyc" -x "__pycache__/*"
	cd ../notification-service && zip -r function.zip . -x "*.pyc" -x "__pycache__/*"
	cd ../user-service && zip -r function.zip . -x "node_modules/*" -x "*.log"

# Build frontend
build-frontend:
	@echo "Building frontend..."
	cd frontend && npm install && npm run build

# Format code
format:
	@echo "Formatting code..."
	cd backend/layers/common-python && black python/ 2>/dev/null || echo "black not installed"
	cd ../../..

# Lint code
lint:
	@echo "Linting code..."
	cd backend/layers/common-python && flake8 python/ 2>/dev/null || echo "flake8 not installed"
	cd ../../..

# Terraform commands
tf-init:
	cd infrastructure/terraform && terraform init

tf-plan:
	cd infrastructure/terraform && terraform plan -var="environment=$(ENV)"

tf-apply:
	cd infrastructure/terraform && terraform apply -var="environment=$(ENV)"

tf-destroy:
	cd infrastructure/terraform && terraform destroy -var="environment=$(ENV)"
