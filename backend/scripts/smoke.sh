#!/usr/bin/env bash
set -euo pipefail

BASE="http://127.0.0.1:8000"

fail() { echo "❌ $1" >&2; exit 1; }
ok() { echo "✅ $1"; }

echo "== /health =="
curl -s "$BASE/health" | jq -e '.status' >/dev/null || fail "health failed"
ok "health"

echo "== tours in France =="
ANS=$(curl -s -X POST "$BASE/chat" -H "Content-Type: application/json" -d '{"question":"tours in France"}')
echo "$ANS" | jq -e '.tools[0].name=="tour_search"' >/dev/null || fail "tour_search tool not called"
echo "$ANS" | jq -e '.tools[0].output.count>=1' >/dev/null || fail "tour_search returned 0"
ok "tour_search"

echo "== price quote =="
ANS=$(curl -s -X POST "$BASE/chat" -H "Content-Type: application/json" -d '{"question":"price for 4 travelers tour 5DCAT"}')
echo "$ANS" | jq -e '.tools[0].name=="price_quote"' >/dev/null || fail "price_quote tool not called"
echo "$ANS" | jq -e '.answer | contains("### Pricing")' >/dev/null || fail "pricing section missing"
ok "price_quote"

echo "== refund calc =="
ANS=$(curl -s -X POST "$BASE/chat" -H "Content-Type: application/json" -d '{"question":"I paid 1000 for tour 5DCAT, 10 days before departure. refund?"}')
echo "$ANS" | jq -e '.tools[0].name=="refund_calc"' >/dev/null || fail "refund_calc tool not called"
echo "$ANS" | jq -e '.answer | contains("### Refund")' >/dev/null || fail "refund section missing"
ok "refund_calc"

echo "== refund policy (RAG) =="
ANS=$(curl -s -X POST "$BASE/chat" -H "Content-Type: application/json" -d '{"question":"What is your refund policy?"}')
echo "$ANS" | jq -e '.meta.retrieved_chunks>=1' >/dev/null || fail "RAG returned 0 chunks"
echo "$ANS" | jq -e '.citations | length >= 1' >/dev/null || fail "citations missing"
echo "$ANS" | jq -e '.answer | contains("### Policy")' >/dev/null || fail "policy section missing"
ok "refund policy RAG"

echo
ok "ALL SMOKE TESTS PASSED"
