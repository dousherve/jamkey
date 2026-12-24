#!/bin/bash
# Builds jamkey's website and sends it: site/deploy.sh [host]. Safe to run again.
# On the server, /srv/jamkey belongs to you, and a Caddy in Docker mounts it on /sites/jamkey and imports /sites/*/Caddyfile.
set -euo pipefail
cd "$(dirname "$0")"
host="${1:-zerotwo}"
site=https://jamkey.dousherve.fr
new=$(mktemp -d)
trap 'rm -rf "$new"' EXIT

bash -n ../install.sh
node build.mjs "$new/pages" # stops here if anything is missing
rsync -rlc --delete --delay-updates "$new/pages" Caddyfile "$host:/srv/jamkey/new/"

ssh "$host" bash -s <<'END'
set -euo pipefail
cd /srv/jamkey
mkdir -p pages
rsync -rlc --delete-after --delay-updates new/pages/ pages/
cmp -s new/Caddyfile Caddyfile && exit
# Caddy only reads its files when it starts. The one that runs checks the new ones first.
caddy=$(docker ps -q --filter volume=/srv/jamkey)
[ "$caddy" ] || { echo "No container has /srv/jamkey"; exit 1; }
if [ -e Caddyfile ]; then cp Caddyfile Caddyfile.before; else : > Caddyfile.before; fi
cp new/Caddyfile Caddyfile
if ! docker exec "$caddy" caddy validate --config /etc/caddy/Caddyfile > check.log 2>&1; then
  cat check.log
  cp Caddyfile.before Caddyfile
  echo "Caddy refuses site/Caddyfile. It still runs with the one from before."
  exit 1
fi
docker restart "$caddy" > /dev/null
echo "Caddy has started again with the new site/Caddyfile"
END

# The first time, the certificate takes a few seconds.
for _ in {1..20}; do
  if curl -fsS "$site/install.sh" 2> "$new/problem" | cmp -s - ../install.sh; then echo "$site is up to date"; exit; fi
  sleep 3
done
cat "$new/problem"
echo "$site doesn't answer with this install.sh"
exit 1
