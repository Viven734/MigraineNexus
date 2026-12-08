#!/bin/sh
set -eu
cd /var/lib/neo4j
target=/data/databases/graph.db
if [ -f "$target/.migrainenexus-import-complete" ]; then
    exit 0
fi
if [ -e "$target" ]; then
    echo 'Graph volume already contains an unrecognized database. Use a new project volume.' >&2
    exit 1
fi
mkdir -p /data/databases
chown neo4j:neo4j /data /data/databases
stage="release-$(date +%s)-$$.db"
bin/neo4j-admin import --database="$stage" --nodes=/import/nodes.csv \
    --relationships=/import/relationships.csv --id-type=string --multiline-fields=true \
    --ignore-missing-nodes=false --ignore-duplicate-nodes=false --report-file=/tmp/import.report
touch "/data/databases/$stage/.migrainenexus-import-complete"
chown -R neo4j:neo4j "/data/databases/$stage"
mv "/data/databases/$stage" "$target"
