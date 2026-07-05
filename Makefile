.PHONY: install run test lint docker-build docker-run clean help

# Default command showing options
help:
	@echo "Available commands:"
	@echo "  make install       - Install Python dependencies"
	@echo "  make run           - Run Streamlit application locally"
	@echo "  make test          - Run unit tests with pytest"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-run    - Run application in docker-compose"
	@echo "  make clean         - Clean Python caches and local indexes"

# Install application dependencies
install:
	pip install --upgrade pip
	pip install -r requirements.txt

# Run the Streamlit web app locally
run:
	streamlit run app.py

# Run unit tests
test:
	pytest tests/ -v

# Build Docker container image locally
docker-build:
	docker compose build

# Spin up Docker container using docker-compose
docker-run:
	docker compose up -d

# Clean python cache files and generated indexes/caches
clean:
	python -c "import shutil, glob, os; \
	[shutil.rmtree(p) for p in glob.glob('**/__pycache__', recursive=True) if os.path.isdir(p)]; \
	[shutil.rmtree(p) for p in glob.glob('.pytest_cache') if os.path.isdir(p)]; \
	[os.remove(f) for f in glob.glob('.coverage') if os.path.isfile(f)]; \
	[shutil.rmtree(p) for p in glob.glob('data/cache') if os.path.isdir(p)]; \
	[shutil.rmtree(p) for p in glob.glob('logs') if os.path.isdir(p)]"
