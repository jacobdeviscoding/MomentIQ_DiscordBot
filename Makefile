# with command `.SILENT` only echo commands will be printed everything else will be omitted
.SILENT:

clean:
	find . -type f -name '*.py[co]' -o -type f -name ".coverage" -o -type d -name __pycache__ -o -type d -name .pytest_cache  | xargs rm -rf
	echo "Process Completed"
run:
	cd server/src && python manage.py runserver

makemigrations:
	cd server/src && python manage.py makemigrations
migrate:
	cd server/src && python manage.py migrate

docker-dev-down:
	docker compose -f docker-compose.dev.yml down
docker-dev-up:
	docker compose -f docker-compose.dev.yml up --build -d	

playground:
	cd server/src && python manage.py runscript playground

run-cmd:
	docker compose -f docker-compose.prod.yml run --rm backend-wsgi sh -c "python manage.py $(CMD)"