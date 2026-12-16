#!/bin/sh
# Healthy while crisium's loop keeps turning: it answers /livez between turns (--health-check-address). A turn
# may compute for a while, hence the long timeout. STATUS_MAX_AGE, in seconds, is for the checks beside it.
# The image's start period covers the first catch-up replay, which can take long on an old application.
max_age="${STATUS_MAX_AGE:-300}"
curl -fsS -m 25 -o /dev/null "http://127.0.0.1:${HEALTH_PORT:-8081}/livez" \
    || { echo "crisium does not answer /livez"; exit 1; }
# chainwatch.py touches its own file after every poll; a dead chainwatch is unhealthy too.
if [ "${CHAIN_WATCH:-1}" != 0 ]; then
    cw="${DATA_DIR:-/data}/chainwatch.status"
    [ -f "$cw" ] || { echo "no chainwatch status yet"; exit 1; }
    cw_age=$(( $(date +%s) - $(stat -c %Y "$cw") ))
    [ "$cw_age" -le "$max_age" ] || { echo "chainwatch.status is ${cw_age}s old (limit ${max_age}s)"; exit 1; }
fi
# So does voucherwatch.py, when it runs.
if [ -n "${VOUCHER_RULES:-}${VOUCHER_RULES_TOML:-}" ]; then
    vw="${DATA_DIR:-/data}/voucherwatch.status"
    [ -f "$vw" ] || { echo "no voucherwatch status yet"; exit 1; }
    vw_age=$(( $(date +%s) - $(stat -c %Y "$vw") ))
    [ "$vw_age" -le "$max_age" ] || { echo "voucherwatch.status is ${vw_age}s old (limit ${max_age}s)"; exit 1; }
fi
echo "ok: crisium answers /livez"
