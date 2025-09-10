#!/bin/bash

# PayFlow AWS Deployment Script
# This script deploys the PayFlow application to AWS using ECS Fargate

set -e

# Configuration
ENVIRONMENT=${1:-prod}
AWS_REGION=${2:-us-east-1}
STACK_NAME="payflow-${ENVIRONMENT}"
ECR_REPOSITORY="payflow-api"

echo "🚀 Starting PayFlow deployment to AWS..."
echo "Environment: ${ENVIRONMENT}"
echo "Region: ${AWS_REGION}"
echo "Stack Name: ${STACK_NAME}"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install it first."
    exit 1
fi

# Check AWS credentials
echo "🔐 Checking AWS credentials..."
aws sts get-caller-identity > /dev/null || {
    echo "❌ AWS credentials not configured. Please run 'aws configure' first."
    exit 1
}

# Get AWS Account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: ${AWS_ACCOUNT_ID}"

# Create ECR repository if it doesn't exist
echo "📦 Setting up ECR repository..."
aws ecr describe-repositories --repository-names ${ECR_REPOSITORY} --region ${AWS_REGION} > /dev/null 2>&1 || {
    echo "Creating ECR repository..."
    aws ecr create-repository --repository-name ${ECR_REPOSITORY} --region ${AWS_REGION}
}

# Get ECR login token
echo "🔑 Logging into ECR..."
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com

# Build and push Docker image
echo "🏗️ Building Docker image..."
docker build -t ${ECR_REPOSITORY}:latest .

# Tag and push to ECR
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY}:latest"
docker tag ${ECR_REPOSITORY}:latest ${ECR_URI}
docker push ${ECR_URI}

echo "✅ Docker image pushed to ECR: ${ECR_URI}"

# Create secrets in AWS Secrets Manager
echo "🔐 Setting up secrets..."
aws secretsmanager describe-secret --secret-id "${ENVIRONMENT}-payflow-db-password" --region ${AWS_REGION} > /dev/null 2>&1 || {
    echo "Creating database password secret..."
    aws secretsmanager create-secret \
        --name "${ENVIRONMENT}-payflow-db-password" \
        --description "Database password for PayFlow ${ENVIRONMENT}" \
        --secret-string '{"password":"PayFlowDB2024!Secure"}' \
        --region ${AWS_REGION}
}

aws secretsmanager describe-secret --secret-id "${ENVIRONMENT}-payflow-secrets" --region ${AWS_REGION} > /dev/null 2>&1 || {
    echo "Creating application secrets..."
    aws secretsmanager create-secret \
        --name "${ENVIRONMENT}-payflow-secrets" \
        --description "Application secrets for PayFlow ${ENVIRONMENT}" \
        --secret-string '{"jwt_secret":"PayFlowJWT2024!SuperSecretKey"}' \
        --region ${AWS_REGION}
}

# Deploy CloudFormation stack
echo "☁️ Deploying CloudFormation stack..."
aws cloudformation deploy \
    --template-file aws/cloudformation-template.yaml \
    --stack-name ${STACK_NAME} \
    --parameter-overrides Environment=${ENVIRONMENT} \
    --capabilities CAPABILITY_IAM \
    --region ${AWS_REGION}

# Get stack outputs
echo "📋 Getting deployment information..."
ALB_URL=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --region ${AWS_REGION} \
    --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
    --output text)

DB_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --region ${AWS_REGION} \
    --query 'Stacks[0].Outputs[?OutputKey==`DatabaseEndpoint`].OutputValue' \
    --output text)

echo ""
echo "🎉 Deployment completed successfully!"
echo ""
echo "📊 Deployment Summary:"
echo "====================="
echo "Environment: ${ENVIRONMENT}"
echo "Region: ${AWS_REGION}"
echo "Stack Name: ${STACK_NAME}"
echo "Load Balancer URL: ${ALB_URL}"
echo "Database Endpoint: ${DB_ENDPOINT}"
echo ""
echo "🔗 API Endpoints:"
echo "================="
echo "Health Check: ${ALB_URL}/health"
echo "API Documentation: ${ALB_URL}/docs"
echo "Interactive API: ${ALB_URL}/redoc"
echo ""
echo "📝 Next Steps:"
echo "=============="
echo "1. Wait for the ECS service to be healthy (check AWS Console)"
echo "2. Test the API endpoints"
echo "3. Configure custom domain (optional)"
echo "4. Set up monitoring and alerts"
echo ""
echo "🔍 To check deployment status:"
echo "aws ecs describe-services --cluster ${ENVIRONMENT}-payflow-cluster --services ${ENVIRONMENT}-payflow-service --region ${AWS_REGION}"
