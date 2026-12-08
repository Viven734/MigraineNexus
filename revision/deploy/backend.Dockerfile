FROM python:3.10.19-slim-bookworm
WORKDIR /app
COPY revision/deploy/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY proj/migraine/manage.py .
COPY proj/migraine/migraine ./migraine
COPY proj/migraine/backend ./backend
RUN useradd --system --create-home migraine && mkdir logs && chown migraine logs
USER migraine
CMD ["gunicorn", "migraine.wsgi:application", "--bind", "0.0.0.0:8888", "--workers", "1", "--threads", "4", "--access-logfile", "-"]
