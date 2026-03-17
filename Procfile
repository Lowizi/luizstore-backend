# Procfile for Railway / Render
# Runs migrations, collects static files, then starts Gunicorn with config

web: python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn core.wsgi:application -c gunicorn.conf.py
worker: celery -A core worker --loglevel=info
