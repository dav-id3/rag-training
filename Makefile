.PHONY: create-network neo4j-pull neo4j-run neo4j-exec ollama-pull ollama-run ollama-exec postgres-pull postgres-run

create-network:
	docker network create rag-training --driver bridge

neo4j-pull:
	docker pull neo4j:5.26.0

neo4j-run:
	docker run -d --name neo4j -p 7474:7474 -p 7687:7687 \
	--network rag-training \
  -e NEO4JLABS_PLUGINS='["apoc"]' \
  neo4j:5.26.0

neo4j-exec:
	docker exec -it neo4j bash

# exec実行後はコンテナ内bashで以下を実行
# cypher-shell
#		USER: neo4j, PW: neo4jneo4j
# cypher return apoc.version();
# :exit

# localhost:7474でneo4jにアクセス

postgres-pull:
	docker image pull postgres:17.5

postgres-run:
	docker run --name rag_postgres -d -e POSTGRES_PASSWORD=postgres -p 15432:5432 \
	--network rag-training \
	-e POSTGRES_HOST=0.0.0.0 \
	postgres

ollama-pull:
	docker pull ollama/ollama

ollama-run:
	docker run --name ollama -v ollama:/root/.ollama -p 11434:11434 \
	--network rag-training \
	-e OLLAMA_HOST=0.0.0.0 \
	-d ollama/ollama

ollama-exec:
	docker exec -it ollama bash

.PHONY: graph-up graph-run

graph-up:
	docker compose up graph-rag --build

graph-run:
	docker compose exec graph-rag bash