#!/usr/bin/env bash
# Build script for Render.com deployment

set -o errexit

# Install dependencies
pip install -r requirements.txt

# Run database migrations
flask db upgrade

# Create uploads directory if it doesn't exist
mkdir -p static/uploads/logos

echo "Build completed successfully!"
