.PHONY: docker-up docker-down docker-logs docker-seed docker-test docker-rebuild

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-seed:
	docker-compose exec api python scripts/seed.py

docker-test:
	docker-compose exec api pytest -q

docker-rebuild:
	docker-compose down -v
	docker-compose up --build -d
