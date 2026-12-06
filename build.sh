#!/usr/bin/env bash
# Render runs this script every time I push to GitHub.
# "set -o errexit" stops the build if any command fails.
set -o errexit

pip install -r requirements.txt

# Collect the CSS and JS files into one folder for WhiteNoise.
python manage.py collectstatic --no-input

# Create or update the database tables.
python manage.py migrate

# Add the categories, colors and predefined craft types (safe to run again).
python manage.py load_initial_data

# Longer stories, other people's stories, parts and photo texts for the demo
# entries (made-up demo data, see docs/demo-data.md). Safe to run again.
python manage.py update_demo_data

# The big demo data set (crafts from many countries, photos from Wikimedia
# Commons). It only adds what is missing, and a problem here (for example
# Wikimedia does not answer) must never stop the deploy, so "|| true".
python manage.py load_world_demo_data demo/world.json --minutes 8 || true

# Make the admin account. The free Render plan has no shell, so I cannot run
# "createsuperuser" by hand there. Django reads the name, e-mail and password
# from DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL and
# DJANGO_SUPERUSER_PASSWORD, which I set in the Render dashboard (never in the
# code). After the first deploy the user already exists and Django gives an
# error, so I ignore the error with "|| true".
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --noinput || true
fi
