.PHONY: all build push login clean

include .env
export $(shell sed 's/=.*//' .env)

all: build push

login:
	@echo "Logging into Docker registry..."
	@docker login ghcr.io -u $(GHCR_USERNAME) -p $(GHCR_TOKEN)

build:
	docker-compose build

push:
	@docker-compose config | grep 'crs' | grep 'image:' | awk '{ print $$2 }' | xargs -I {} docker push {}

clean:
	docker-compose down --rmi all

proto: proto/seedgen.proto

up:
	@docker-compose up -d

down:
	@docker-compose down --remove-orphans -t 1
	rm -rf test/mock_crs_scratch/*
	rm -rf test/dind_cache/containers/*

logs:
	@docker-compose logs -f crs-fuzzing crs-seedgen crs-crafter crs-badass