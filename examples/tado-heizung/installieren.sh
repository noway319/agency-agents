#!/usr/bin/env bash
# Richtet tado-heizung auf einem Raspberry Pi (oder jedem Debian/Ubuntu-Rechner) ein
# und startet es als Dienst, der nach jedem Neustart automatisch weiterläuft.
#
#   ./installieren.sh                    # mit konfig.beispiel.toml
#   ./installieren.sh ~/konfig.toml      # mit eurer eigenen Konfiguration
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
DATEN="$HOME/.tado-heizung"

echo "== 1/5 Python einrichten"
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-venv
python3 -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11 oder neuer nötig (Raspberry Pi OS Bookworm oder neuer)"'
python3 -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q -r "$DIR/requirements.txt"

echo "== 2/5 Konfiguration"
mkdir -p "$DATEN"
if [ -n "${1:-}" ]; then
  cp "$1" "$DATEN/konfig.toml"
elif [ ! -f "$DATEN/konfig.toml" ]; then
  cp "$DIR/konfig.beispiel.toml" "$DATEN/konfig.toml"
  echo "   Beispiel-Konfiguration kopiert – später anpassen mit: nano $DATEN/konfig.toml"
fi

echo "== 3/5 Bei tado anmelden"
cd "$DIR"
if [ ! -f "$DATEN/token.json" ]; then
  .venv/bin/python -m tado_heizung login
else
  echo "   schon angemeldet"
fi

echo "== 4/5 Probelauf (ändert nichts)"
.venv/bin/python -m tado_heizung lauf --trocken

echo "== 5/5 Als Dienst starten"
sudo tee /etc/systemd/system/tado-heizung.service >/dev/null <<EOF
[Unit]
Description=tado-heizung – adaptive Heizungssteuerung
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
WorkingDirectory=$DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=$DIR/.venv/bin/python -m tado_heizung schleife
Restart=always
RestartSec=300

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now tado-heizung

echo
echo "Fertig. Das Programm läuft jetzt und startet nach einem Stromausfall von selbst wieder."
echo "  Zuschauen:          journalctl -u tado-heizung -f"
echo "  Gelerntes ansehen:  cd $DIR && .venv/bin/python -m tado_heizung status"
echo "  Konfig ändern:      nano $DATEN/konfig.toml && sudo systemctl restart tado-heizung"
