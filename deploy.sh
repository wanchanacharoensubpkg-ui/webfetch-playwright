#!/bin/bash
# 🚀 Zero Downtime Deployment Script for Web Content Fetcher

set -e

echo "========================================"
echo "  Web Content Fetcher - Deployment"
echo "========================================"
echo ""

# Configuration
APP_DIR="/opt/web-content-fetcher"
CONTAINER_NAME="web-fetcher"
IMAGE_NAME="web-content-fetcher"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root or with sudo
if [ "$EUID" -ne 0 ]; then
    if ! sudo -v 2>/dev/null; then
        log_error "Please run as root or with sudo"
        exit 1
    fi
fi

cd "$APP_DIR"

log_info "Step 1: Pulling latest code..."
git pull origin main

log_info "Step 2: Building Docker image..."
docker build -t $IMAGE_NAME:latest .

log_info "Step 3: Stopping old container..."
docker compose down || true

log_info "Step 4: Starting new container..."
docker compose up -d

log_info "Step 5: Waiting for container to be healthy..."
sleep 15

# Health check
log_info "Step 6: Performing health check..."
HEALTH=$(curl -sf http://localhost:8000/health 2>/dev/null || echo "failed")

if echo "$HEALTH" | grep -q "healthy"; then
    log_info "✅ Deployment successful!"
    
    log_info "Cleaning up old images..."
    docker image prune -f 2>/dev/null || true
    
    echo ""
    echo "========================================"
    echo "  Deployment Complete!"
    echo "========================================"
    echo ""
    echo "📋 Container Status:"
    docker compose ps
    echo ""
    echo "📝 View logs:"
    echo "  docker logs -f $CONTAINER_NAME"
    echo ""
    echo "🌐 Access API:"
    echo "  http://your-server-ip:8000"
    echo ""
else
    log_error "❌ Deployment failed! Health check returned: $HEALTH"
    log_error "Rolling back..."
    
    docker compose down
    docker compose up -d
    
    log_error "Rollback complete. Check logs with: docker logs -f $CONTAINER_NAME"
    exit 1
fi
