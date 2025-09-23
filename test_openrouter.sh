#!/bin/bash

# Test OpenRouter free models
# Usage: OPENROUTER_API_KEY=your_key ./test_openrouter.sh

if [ -z "$OPENROUTER_API_KEY" ]; then
    echo "❌ Please set OPENROUTER_API_KEY environment variable"
    echo "Usage: OPENROUTER_API_KEY=your_key ./test_openrouter.sh"
    exit 1
fi

echo "🔥 Testing OpenRouter free models..."

# Test Mistral free model
curl -s -X POST https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H "HTTP-Referer: https://github.com/cppfort" \
  -H "X-Title: CPPFort Test" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "mistralai/mistral-7b-instruct:free",
    "messages": [{"role": "user", "content": "List 5 C++ debugging tools in JSON format"}],
    "max_tokens": 200
  }' | jq -r '.choices[0].message.content // .error.message // "No response"'

echo ""
echo "✅ Test complete. Now warming all models..."

# Warm the model cache
python3 ./warm_model_cache.py