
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

echo "6. Running Multi-Tenancy tests..."
python manage.py test tenants --verbosity 2

echo "7. Running orphan needs isolation tests..."
python manage.py test orphan_needs --verbosity 2

echo "8. Running orphans isolation tests..."
python manage.py test orphans --verbosity 2

echo "9. Running sponsors isolation tests..."
python manage.py test sponsors --verbosity 2

echo "10. Running sponsorship request isolation tests..."
python manage.py test sponsorship_request --verbosity 2

echo "11. Running sponsorships isolation tests..."
python manage.py test sponsorships --verbosity 2

echo "12. Running payments isolation tests..."
python manage.py test payments --verbosity 2

echo "13. Running notifications isolation tests..."
python manage.py test notifications --verbosity 2

echo "14. Running accounts isolation tests..."
python manage.py test accounts --verbosity 2

echo "15. Running dashboard isolation tests..."
python manage.py test dashboard --verbosity 2

echo "16. Collecting static files..."
python manage.py collectstatic --noinput

echo "======================================"
echo " ALL TESTS PASSED SUCCESSFULLY"
echo " BUILD COMPLETED SUCCESSFULLY"
echo "======================================"
