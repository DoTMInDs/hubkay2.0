#!/usr/bin/env bash
set -o errexit

# pip install -r requirements.txt

python hubkay/manage.py collectstatic --no-input

python hubkay/manage.py migrate

if [ "$DJANGO_CREATEUSER" == "1" ]; then 
    python hubkay/manage.py createsuperuser --noinput
fi

python hubkay/manage.py runserver 0.0.0.0:$PORT
# python -m gunicorn hubkay.asgi:application -k uvicorn.workers.UvicornWorker
