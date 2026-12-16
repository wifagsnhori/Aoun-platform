
#!/usr/bin/env bash

set -o errexit

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Running Multi-Tenancy tests..."
python manage.py test tenants --verbosity 2

echo "Creating tenants for existing organizations..."
python manage.py create_tenants

echo "Checking duplicate orphan records..."
python manage.py check_duplicate_orphans

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Build completed successfully."
python manage.py test orphan_needs --verbosity 2

python manage.py test orphans --verbosity 2
