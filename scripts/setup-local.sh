#!/bin/bash

# Bharat Sewa Assistant - Local Development Setup
# Usage: ./setup-local.sh

set -e

echo "========================================"
echo "Bharat Sewa Assistant - Local Setup"
echo "========================================"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Check Python version
check_python() {
    print_status "Checking Python version..."
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    print_status "Python version: $PYTHON_VERSION"
}

# Check Node.js version
check_node() {
    print_status "Checking Node.js version..."
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version)
        print_status "Node.js version: $NODE_VERSION"
    else
        print_warning "Node.js not found. Please install Node.js 18+"
        exit 1
    fi
}

# Setup Python virtual environment
setup_python_env() {
    print_status "Setting up Python virtual environment..."
    
    cd ../backend/layers/common-python
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    
    cd ../../../scripts
    print_status "Python environment ready"
}

# Setup frontend dependencies
setup_frontend() {
    print_status "Setting up frontend dependencies..."
    
    cd ../frontend
    
    if [ ! -d "node_modules" ]; then
        npm install
    fi
    
    cd ../scripts
    print_status "Frontend dependencies ready"
}

# Create environment files
create_env_files() {
    print_status "Creating environment files..."
    
    # Backend environment
    cat > ../backend/lambdas/voice-handler/.env << EOF
ENVIRONMENT=dev
AUDIO_BUCKET=bharat-sewa-dev-audio
DYNAMODB_TABLE=bharat-sewa-dev-sessions
AWS_REGION=us-east-1
EOF

    cat > ../backend/lambdas/eligibility-engine/.env << EOF
ENVIRONMENT=dev
DYNAMODB_TABLE=bharat-sewa-dev-eligibility-checks
SCHEMES_TABLE=bharat-sewa-dev-schemes
OPENSEARCH_HOST=localhost:9200
AWS_REGION=us-east-1
EOF

    # Frontend environment
    cat > ../frontend/.env.local << EOF
VITE_API_URL=http://localhost:3001/v1
EOF

    print_status "Environment files created"
}

# Install AWS SAM CLI for local testing
install_sam() {
    print_status "Checking AWS SAM CLI..."
    if ! command -v sam &> /dev/null; then
        print_warning "AWS SAM CLI not found. Installing..."
        
        # macOS
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew tap aws/tap
            brew install aws-sam-cli
        # Linux
        else
            wget https://github.com/aws/aws-sam-cli/releases/latest/download/aws-sam-cli-linux-x86_64.zip
            unzip aws-sam-cli-linux-x86_64.zip -d sam-installation
            sudo ./sam-installation/install
            rm -rf aws-sam-cli-linux-x86_64.zip sam-installation
        fi
    fi
    
    print_status "AWS SAM CLI ready"
}

# Main setup
main() {
    check_python
    check_node
    setup_python_env
    setup_frontend
    create_env_files
    install_sam
    
    print_status "Local setup complete!"
    echo ""
    echo "Next steps:"
    echo "1. Configure AWS credentials: aws configure"
    echo "2. Deploy infrastructure: ./deploy.sh dev infra"
    echo "3. Start frontend: cd ../frontend && npm run dev"
    echo "4. Test Lambda locally: sam local invoke"
}

main
