#!/bin/bash
# Flimsiest possible CouchDB quick implementation for grammar analytics

echo "🔧 THE FLIMSIEST APPROACH: Single-node dev mode..."

# Start CouchDB in single-node dev mode (no admin required)
echo "🚀 Starting CouchDB in dev mode..."
couchdb -s > /tmp/couchdb.log 2>&1 &
COUCH_PID=$!

# Wait for startup
sleep 3

# Create database (no auth in dev mode)
echo "📊 Creating grammar_analysis database..."
curl -X PUT http://localhost:5984/grammar_analysis

# Deploy the views
echo "📈 Deploying MapReduce views..."
curl -X PUT http://localhost:5984/grammar_analysis/_design/analytics \
    -H "Content-Type: application/json" \
    -d @couchdb_mapreduce_views.js

# Insert sample data to test
echo "🧪 Inserting test grammar analysis..."
curl -X POST http://localhost:5984/grammar_analysis \
    -H "Content-Type: application/json" \
    -d '{
        "type": "grammar_analysis",
        "session_id": "test-1",
        "timestamp": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
        "analysis_results": {
            "grammar_issues": [
                {
                    "type": "mixed_cpp1_cpp2",
                    "severity": "critical",
                    "location": "bootstrap_transpiler.cpp2:42",
                    "description": "Cpp1/Cpp2 translation unit conflict"
                }
            ]
        }
    }'

# Test views
echo "🔍 Testing view queries..."
curl "http://localhost:5984/grammar_analysis/_design/analytics/_view/grammar_issues_by_session"

echo "✅ FLIMSIEST CouchDB setup complete!"
echo "🌐 Dashboard: http://localhost:5984/_utils"
echo "📊 Grammar view: http://localhost:5984/grammar_analysis/_design/analytics/_view/grammar_issues_by_session"
echo "💀 Kill with: kill $COUCH_PID"