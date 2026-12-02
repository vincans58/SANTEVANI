#!/bin/bash
# Instala Santevani en una VM Debian 12 de Google Cloud (e2-micro). Se ejecuta una vez, como root:
#   gcloud compute ssh santevani --zone=us-west1-b --quiet --command='sudo bash -s' < instalar-gcp.sh
# Deja el servidor actualizándose solo desde la rama main de GitHub cada 2 minutos.
set -euo pipefail

# Memoria de intercambio: la e2-micro tiene 1 GB y la construcción de la imagen la necesita.
if [ ! -f /swapfile ]; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

apt-get update -qq && apt-get install -y -qq git curl >/dev/null
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh >/dev/null

# Llave de solo lectura para clonar el repositorio privado (se registra como deploy key en GitHub).
mkdir -p /root/.ssh /etc/santevani/secretos /var/lib/santevani
[ -f /root/.ssh/santevani ] || ssh-keygen -q -t ed25519 -N '' -C santevani-servidor -f /root/.ssh/santevani

# Variables del servidor. Las claves de Square las escribe el propietario con santevani-claves.
if [ ! -f /etc/santevani/.env ]; then
  K=$(head -c 48 /dev/urandom | base64 | tr '+/' '-_' | tr -d '=\n')
  R=/mostrador-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')
  cat > /etc/santevani/.env <<EOT
AURUM_PUBLIC_URL=https://santevani.com
AURUM_OWNER_KEY=$K
AURUM_RUTA_MOSTRADOR=$R
AURUM_SQUARE_ENV=sandbox
AURUM_SQUARE_LOCATION_ID=LZ3VJDSW8XKGY
AURUM_SQUARE_ACCESS_TOKEN=
AURUM_SQUARE_WEBHOOK_KEY=
AURUM_MIEMBRO_PREFIJO=CA-LAX
AURUM_WALLET_CONFIG=
AURUM_GOOGLE_WALLET_ISSUER_ID=
AURUM_GOOGLE_WALLET_CREDENTIALS=
EOT
  chmod 600 /etc/santevani/.env
fi

# Pide las claves de Square sin mostrarlas en pantalla y las guarda en /etc/santevani/.env.
cat > /usr/local/bin/santevani-claves <<'EOT'
#!/bin/bash
set -eu
E=/etc/santevani/.env
pon() { local v; read -rsp "$2 (pega y Enter; no se verá): " v; echo
  if [ -n "$v" ]; then sed -i "s|^$1=.*|$1=$v|" "$E"; echo "  guardada"; else echo "  sin cambios"; fi; }
pon AURUM_SQUARE_ACCESS_TOKEN "Access token de Square"
pon AURUM_SQUARE_WEBHOOK_KEY "Signature key del webhook de Square"
echo "Listo. El servidor se reinicia solo en menos de 2 minutos."
EOT

# Muestra la clave inicial y la ruta del mostrador (solo para el propietario; no compartir).
cat > /usr/local/bin/santevani-acceso <<'EOT'
#!/bin/bash
grep -E '^AURUM_(OWNER_KEY|RUTA_MOSTRADOR)=' /etc/santevani/.env
EOT

# Estado rápido para diagnosticar.
cat > /usr/local/bin/santevani-estado <<'EOT'
#!/bin/bash
echo "Desplegado: $(cat /var/lib/santevani/desplegado 2>/dev/null || echo 'todavía no')"
journalctl -u santevani-actualizar --no-pager -n 5 -o cat
cd /opt/santevani/AURUM_Demo/despliegue 2>/dev/null && docker compose ps && docker compose logs --tail 15 aurum
EOT

# Actualización: clona o trae main y vuelve a desplegar si cambió el código o las variables.
cat > /usr/local/bin/santevani-actualizar <<'EOT'
#!/bin/bash
set -eu
R=/opt/santevani; D=/var/lib/santevani/desplegado; E=/etc/santevani/.env
export GIT_SSH_COMMAND="ssh -i /root/.ssh/santevani -o StrictHostKeyChecking=accept-new -o BatchMode=yes"
if [ ! -d $R/.git ]; then
  git clone -q -b main git@github.com:vincans58/SANTEVANI.git $R 2>/dev/null || { echo "Sin acceso a GitHub todavía (falta la deploy key)"; exit 0; }
fi
cd $R && git fetch -q origin main && REV=$(git rev-parse origin/main)
if [ "$(cat $D 2>/dev/null)" = "$REV" ] && [ ! $E -nt $D ]; then exit 0; fi
git reset -q --hard "$REV" && ln -sf $E AURUM_Demo/.env
if ! grep -q '^AURUM_SQUARE_ACCESS_TOKEN=..' $E || ! grep -q '^AURUM_SQUARE_WEBHOOK_KEY=..' $E; then
  echo "Código listo; faltan las claves de Square (ejecuta: sudo santevani-claves)"; exit 0
fi
cd AURUM_Demo/despliegue && docker compose --env-file ../.env up -d --build --remove-orphans && docker image prune -f >/dev/null
echo "$REV" > $D && echo "Desplegado $REV"
EOT
chmod 755 /usr/local/bin/santevani-*

cat > /etc/systemd/system/santevani-actualizar.service <<'EOT'
[Unit]
Description=Actualiza Santevani desde GitHub
After=network-online.target docker.service
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/bin/santevani-actualizar
EOT
cat > /etc/systemd/system/santevani-actualizar.timer <<'EOT'
[Unit]
Description=Revisa GitHub cada 2 minutos
[Timer]
OnBootSec=1min
OnUnitActiveSec=2min
[Install]
WantedBy=timers.target
EOT
systemctl daemon-reload && systemctl enable --now santevani-actualizar.timer >/dev/null

echo
echo "=== INSTALACIÓN TERMINADA. LLAVE PÚBLICA (no es secreta): ==="
cat /root/.ssh/santevani.pub
