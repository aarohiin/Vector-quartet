#!/bin/bash

# Bharat Sewa Assistant - Deployment Script
# Usage: ./deploy.sh [environment] [component]
# Example: ./deploy.sh dev all

set -e

ENVIRONMENT=${1:-dev}
COMPONENT=${2:-all}
PROJECT_NAME="bharat-sewa"
AWS_REGION=${AWS_REGION:-us-east-1}

echo "========================================"
echo "Bharat Sewa Assistant - Deployment"
echo "Environment: $ENVIRONMENT"
echo "Component: $COMPONENT"
echo "Region: $AWS_REGION"
echo "========================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check AWS CLI
    if ! command -v aws &> /dev/null; then
        print_error "AWS CLI is not installed"
        exit 1
    fi
    
    # Check Terraform
    if ! command -v terraform &> /dev/null; then
        print_error "Terraform is not installed"
        exit 1
    fi
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS credentials not configured"
        exit 1
    fi
    
    print_status "Prerequisites check passed"
}

# Deploy infrastructure with Terraform
deploy_infrastructure() {
    print_status "Deploying infrastructure..."
    
    cd ../infrastructure/terraform
    
    # Initialize Terraform
    print_status "Initializing Terraform..."
    terraform init
    
    # Select workspace
    terraform workspace select $ENVIRONMENT 2>/dev/null || terraform workspace new $ENVIRONMENT
    
    # Plan
    print_status "Planning Terraform changes..."
    terraform plan -var="environment=$ENVIRONMENT" -out=tfplan
    
    # Apply
    print_status "Applying Terraform changes..."
    terraform apply tfplan
    
    cd ../../scripts
    print_status "Infrastructure deployment complete"
}

# Build and deploy Lambda layer
deploy_lambda_layer() {
    print_status "Building Lambda layer..."
    
    cd ../backend/layers/common-python
    
    # Install dependencies
    pip install -r requirements.txt -t python/lib/python3.11/site-packages/
    
    # Create layer zip
    zip -r common-layer.zip python/
    
    cd ../../../scripts
    print_status "Lambda layer built"
}

# Build and deploy Lambda functions
deploy_lambda_functions() {
    print_status "Deploying Lambda functions..."
    
    LAMBDA_FUNCTIONS=(
        "voice-handler"
        "eligibility-engine"
        "user-service"
        "data-processor"
        "notification-service"
    )
    
    for func in "${LAMBDA_FUNCTIONS[@]}"; do
        print_status "Building $func..."
        
        cd ../backend/lambdas/$func
        
        # Install dependencies if requirements.txt exists
        if [ -f "requirements.txt" ]; then
            pip install -r requirements.txt -t .
        fi
        
        if [ -f "package.json" ]; then
            npm install
        fi
        
        # Create deployment package
        if [ -f "handler.py" ]; then
            zip -r function.zip . -x "*.pyc" -x "__pycache__/*"
        else
            zip -r function.zip . -x "node_modules/*" -x "*.log"
        fi
        
        cd ../../../../scripts
    done
    
    print_status "Lambda functions built"
}

# Build and deploy frontend
deploy_frontend() {
    print_status "Building frontend..."
    
    cd ../frontend
    
    # Install dependencies
    npm install
    
    # Build
    npm run build
    
    # Get S3 bucket name
    BUCKET_NAME=$(aws s3api list-buckets --query "Buckets[?contains(Name, 'bharat-sewa-$ENVIRONMENT-frontend')].Name" --output text)
    
    if [ -z "$BUCKET_NAME" ]; then
        print_error "Frontend bucket not found"
        exit 1
    fi
    
    # Deploy to S3
    print_status "Deploying to S3..."
    aws s3 sync dist/ s3://$BUCKET_NAME --delete
    
    cd ../scripts
    print_status "Frontend deployment complete"
}

# Seed initial data
seed_data() {
    print_status "Seeding initial data..."
    
    # Get Data Processor Lambda function name
    FUNCTION_NAME=$(aws lambda list-functions --query "Functions[?contains(FunctionName, 'data-processor')].FunctionName" --output text)
    
    if [ -z "$FUNCTION_NAME" ]; then
        print_warning "Data processor Lambda not found, skipping data seeding"
        return
    fi
    
    # Read seed data
    SEED_DATA=$(cat ../data/schemes/seed_schemes.json)
    
    # Invoke Lambda to seed data
    aws lambda invoke \
        --function-name $FUNCTION_NAME \
        --payload "{\"schemes\": $SEED_DATA}" \
        --cli-binary-format raw-in-base64-out \
        response.json
    
    cat response.json
    rm response.json
    
    print_status "Data seeding complete"
}

# Main deployment logic
main() {
    check_prerequisites
    
    case $COMPONENT in
        "all")
            deploy_infrastructure
            deploy_lambda_layer
            deploy_lambda_functions
            deploy_frontend
            seed_data
            ;;
        "infra")
            deploy_infrastructure
            ;;
        "lambda")
            deploy_lambda_layer
            deploy_lambda_functions
            ;;
        "frontend")
            deploy_frontend
            ;;
        "data")
            seed_data
            ;;
        *)
            print_error "Unknown component: $COMPONENT"
            echo "Usage: $0 [environment] [all|infra|lambda|frontend|data]"
            exit 1
            ;;
    esac
    
    print_status "Deployment complete!"
    
    # Output important URLs
    echo ""
    echo "========================================"
    echo "Deployment Summary"
    echo "========================================"
    
    # Get API Gateway URL
    API_ID=$(aws apigateway get-rest-apis --query "items[?name=='bharat-sewa-$ENVIRONMENT-api'].id" --output text)
    if [ ! -z "$API_ID" ]; then
        echo "API Endpoint: https://$API_ID.execute-api.$AWS_REGION.amazonaws.com/$ENVIRONMENT"
    fi
    
    # Get S3 website URL
    BUCKET_NAME=$(aws s3api list-buckets --query "Buckets[?contains(Name, 'bharat-sewa-$ENVIRONMENT-frontend')].Name" --output text)
    if [ ! -z "$BUCKET_NAME" ]; then
        echo "Frontend URL: http://$BUCKET_NAME.s3-website-$AWS_REGION.amazonaws.com"
    fi
}

# Run main function
main
