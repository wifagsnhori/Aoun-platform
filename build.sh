
#!/usr/bin/env bash

set -Eeuo pipefail

echo "======================================"
echo " AOUN - MULTI TENANCY BUILD"
echo "======================================"

echo "1. Installing dependencies..."
pip install -r requirements.txt

echo "2. Checking Django configuration..."
python manage.py check

echo "3. Applying database migrations..."
python manage.py migrate --noinput

echo "4. Creating tenants for existing organizations..."
python manage.py create_tenants

echo "5. Checking duplicate orphan records..."
python manage.py check_duplicate_orphans

echo "6. Running ALL Multi-Tenancy tests..."
python manage.py test \
    tenants \
    organizations \
    orphan_needs \
    orphans \
    sponsors \
    sponsorship_request \
    sponsorships \
    payments \
    notifications \
    accounts \
    dashboard \
    --verbosity 2

echo "7. Collecting static files..."
python manage.py collectstatic --noinput

echo "======================================"
echo " ALL TESTS PASSED SUCCESSFULLY"
echo " BUILD COMPLETED SUCCESSFULLY"
echo "======================================"
