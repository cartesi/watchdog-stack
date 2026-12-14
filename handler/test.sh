#!/bin/sh
# Runs the handler tests: once with no webhook (no network), once with a webhook on a closed local port
# to check that posting never blocks the caller, and once with a local listener to check the payload.
set -eu
cd "$(dirname "$0")"
LUA=${LUA:-$(command -v lua5.4 || command -v lua)}
export LUA_PATH="./?.lua;;"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "== no webhook"
CRISIUM_ALERTS_LOG="$tmp/a.jsonl" "$LUA" test.lua

echo "== runbook link"
CRISIUM_ALERTS_LOG="$tmp/r.jsonl" CRISIUM_ALERTS_RUNBOOK="https://runbook.example/{kind}" "$LUA" test.lua

echo "== webhook on a closed port (must not block)"
start=$(date +%s)
CRISIUM_ALERTS_LOG="$tmp/b.jsonl" CRISIUM_ALERTS_WEBHOOK="http://127.0.0.1:9/hook" "$LUA" test.lua
end=$(date +%s)
[ $((end - start)) -le 2 ] || { echo "FAIL: posting blocked for $((end - start)) s"; exit 1; }
echo "returned in $((end - start)) s"

echo "== webhook payload (local listener)"
python3 - "$tmp" <<'EOF' &
import http.server, sys, json, os
out = os.path.join(sys.argv[1], "posts.txt")
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        json.loads(body)
        with open(out, "ab") as f:
            f.write(body + b"\n")
        self.send_response(204); self.end_headers()
    def log_message(self, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 18766), H)
srv.timeout = 0.5
import time
end = time.time() + 6
while time.time() < end:
    srv.handle_request()
EOF
listener=$!
sleep 1
CRISIUM_ALERTS_LOG="$tmp/c.jsonl" CRISIUM_ALERTS_WEBHOOK="http://127.0.0.1:18766/hook" "$LUA" test.lua
wait $listener || true
posts=$(wc -l < "$tmp/posts.txt" | tr -d ' ')
# Posted: every alarm at or above the default minimum severity (warn); self stays in the log.
expected=$(grep -cE '"severity":"(guardian|operator|warn)"' "$tmp/c.jsonl")
echo "posted $posts of $expected guardian/operator/warn alarms"
[ "$posts" -eq "$expected" ] || { echo "FAIL: webhook count"; exit 1; }
python3 - "$tmp/posts.txt" <<'PY' || exit 1
import json, sys
posts = [json.loads(l) for l in open(sys.argv[1])]
emb = [p["embeds"][0] for p in posts]
g = [e for e in emb if e["color"] == 0xE24B4A]
assert g, "no guardian embed (red)"
s = [e for e in g if "staged tournament result mismatch" in e["title"]][0]
names = [f["name"] for f in s["fields"]]
assert "Staged state" in names and "Local state" in names and "Next step" in names, names
assert all(len(f["value"]) <= 1024 for e in emb for f in e["fields"]), "field too long"
assert "Not signable alone" in s["description"], "signable note"
assert any(e["color"] == 0xF08C2B for e in emb) and any(e["color"] == 0xF2C94C for e in emb), "operator/warn colors"
compact = [e for e in emb if e["color"] != 0xE24B4A]
assert all("crisium message" not in [f["name"] for f in e["fields"]] for e in compact), "compact layout"
# The chain and voucher cards say what was found: two rules broken by one voucher give two different cards.
def card(title):
    return {f["name"]: f["value"] for f in [e for e in emb if title in e["title"]][0]["fields"]}
v = card("voucher rule broken")
assert v["Rule"] == "`destination`" and v["Detail"].endswith("not an allowed destination"), v
assert "rule destination" not in v["Detail"] and not v["Detail"].startswith("at epoch"), v
assert "300 s old" in card("rpc stale")["Detail"], card("rpc stale")
assert "holds 0.01 ETH" in card("signer low balance")["Detail"]
assert card("some future kind")["Detail"] == "at epoch 9", "an unknown kind shows its message"
assert "Detail" not in card("sentry claim missing"), "crisium's own kinds stay compact"
print("embeds ok:", len(emb), "posts;", len(g), "guardian")
PY
echo "all ok"
