MATCH (e:Evidence {source:'datadog'}) WHERE e.key IN $events
MATCH actor=(e)-[:ACTOR]->(p:Process)
MATCH path=(p)-[:RUNS_IN]->(i:EntityInterval)<-[:SNAPSHOT_OF]-(c:Container {run_key:$snapshot})-[:IDENTITY_ASSUME]->(identity:Identity)-[:PERMISSION_DISCOVER]->(permissions:PermissionSet)
MATCH (e)-[:OBSERVED_IN]->(i)
WHERE i.container_id=e.container_id
OPTIONAL MATCH file=(p)-[:FILE_OPEN|EXECUTED_FILE]->(:File)
OPTIONAL MATCH network=(p)-[:INITIATED]->(:Network)-[:DESTINATION_ENDPOINT]->(:Endpoint)
OPTIONAL MATCH destination=(p)-[:INITIATED]->(:Network)-[:DESTINATION_ENDPOINT]->(:Endpoint)-[:RESOLVES_TO]->(:Service {run_key:$snapshot})-[:HAS_BACKEND]->(:Endpoint)-[backend:ENDPOINT_EXPLOIT]->(target:Container {run_key:$snapshot})-[:IDENTITY_ASSUME]->(:Identity)-[:PERMISSION_DISCOVER]->(:PermissionSet)
WHERE backend.condition STARTS WITH 'slice_backend_mapping'
WITH collect(DISTINCT actor)+collect(DISTINCT path)+collect(DISTINCT file)+collect(DISTINCT network)+collect(DISTINCT destination) AS paths
UNWIND paths AS p
UNWIND relationships(p) AS relation
WITH DISTINCT relation
RETURN startNode(relation) AS source,relation,endNode(relation) AS target
