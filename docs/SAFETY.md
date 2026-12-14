# Safety and local-use boundaries

This prototype is a local defensive analyst demo. It accepts, generates, stores,
and analyzes synthetic telemetry only.

- Every ingested event must explicitly set `synthetic: true` and use a
  `.synthetic.local` source. The API validates both before storage.
- The worker generates bounded batches of at most 100 synthetic records. It
  only submits them to the configured Flask API; it does not scan hosts, collect
  credentials, exploit systems, or take autonomous response actions.
- Elasticsearch is the required local datastore. Compose binds Elasticsearch,
  the API, and the development UI to loopback addresses. Elasticsearch has
  security disabled only for this isolated local Compose network.
- Do not expose these services to a public or shared network. API login is not
  part of the approved plan, so network isolation is essential.
- Do not enter real identifiers, secrets, production events, or sensitive
  analyst notes. Elasticsearch uses a local named volume; remove it with
  `docker compose down -v` to delete local demo data.
- The Isolation Forest is an illustrative baseline, not a production security
  control. Review findings and validate them against an authorized test dataset.
