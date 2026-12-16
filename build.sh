
#!/usr/bin/env bash

set -o errexit

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Running Multi-Tenancy tests..."
python manage.py test tenants --verbosity 2

echo "Running orphan needs isolation tests..."
python manage.py test orphan_needs --verbosity 2

echo "Running orphans isolation tests..."
python manage.py test orphans --verbosity 2

echo "Creating tenants for existing organizations..."
python manage.py create_tenants

echo "Checking duplicate orphan records..."
python manage.py check_duplicate_orphans

echo "Running sponsors isolation tests..."
python manage.py test sponsors --verbosity 2

echo "Running sponsorship request isolation tests..."
python manage.py test sponsorship_request --verbosity 2

echo "Running sponsorships isolation tests..."
python manage.py test sponsorships --verbosity 2

echo "Running payments isolation tests..."
python manage.py test payments --verbosity 2

echo "Running notifications isolation tests..."
python manage.py test notifications --verbosity 2

echo "Running accounts isolation tests..."
python manage.py test accounts --verbosity 2

echo "Running dashboard isolation tests..."
python manage.py test dashboard --verbosity 2

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Build completed successfully."
