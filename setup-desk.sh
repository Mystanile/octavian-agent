#!/bin/sh
# Octavian's own computer: a small Ubuntu desktop that runs beside your Mac, guarded by NVIDIA NOCA. Safe to run again.
# It shares no folder with the Mac. Its passwords are made here and kept in ~/.octavian/desk, readable only by you.
set -eu
umask 077
S="$HOME/.octavian/desk"; mkdir -p "$S"
for f in login vnc; do [ -s "$S/$f" ] || LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c 24 > "$S/$f"; done
limactl list -q 2>/dev/null | grep -qx desk || limactl create --name=desk --tty=false "$(dirname "$0")/desk.yaml"
[ "$(limactl list desk --format '{{.Status}}')" = Running ] || limactl start desk --tty=false
in_desk() { limactl shell --workdir / desk -- sudo "$@"; }
in_desk sh -c "which Xtigervnc vncpasswd >/dev/null || { apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends xfce4 xfce4-terminal dbus-x11 at-spi2-core tigervnc-standalone-server tigervnc-common tigervnc-tools novnc websockify fonts-dejavu fonts-liberation x11-xserver-utils >/tmp/apt.log 2>&1; }"
in_desk sh -c 'id octavian >/dev/null 2>&1 || useradd -m -s /bin/bash octavian; echo "octavian ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/90-octavian; chmod 440 /etc/sudoers.d/90-octavian
printf "Match User octavian Address 192.168.64.1\n  PasswordAuthentication yes\n" > /etc/ssh/sshd_config.d/10-octavian.conf; systemctl restart ssh; loginctl enable-linger octavian'
{ printf 'octavian:'; cat "$S/login"; } | in_desk chpasswd
in_desk sh -c 'install -d -m 700 -o octavian /home/octavian/.vnc; vncpasswd -f > /home/octavian/.vnc/passwd; chown octavian /home/octavian/.vnc/passwd; chmod 600 /home/octavian/.vnc/passwd' < "$S/vnc"
in_desk sh -c 'cat > /home/octavian/.vnc/xstartup' <<'X'
#!/bin/sh
unset SESSION_MANAGER
export XDG_SESSION_TYPE=x11 GTK_MODULES=gail:atk-bridge QT_ACCESSIBILITY=1
xset s off -dpms 2>/dev/null || true
exec startxfce4
X
in_desk sh -c 'chmod 755 /home/octavian/.vnc/xstartup; chown octavian /home/octavian/.vnc/xstartup; cat > /etc/systemd/system/desk.service; cat > /dev/null' <<'X'
[Unit]
Description=Octavian's desktop
After=network.target
[Service]
User=octavian
PAMName=login
Environment=XDG_RUNTIME_DIR=/run/user/%U
ExecStartPre=-/usr/bin/vncserver -kill :1
ExecStart=/usr/bin/vncserver :1 -fg -localhost yes -geometry 1440x900 -depth 24 -SecurityTypes VncAuth
Restart=on-failure
[Install]
WantedBy=multi-user.target
X
in_desk sh -c 'cat > /etc/systemd/system/desk-view.service' <<'X'
[Unit]
Description=Look at Octavian's desktop in a web page
After=desk.service
[Service]
User=octavian
ExecStart=/usr/bin/websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5901
Restart=always
[Install]
WantedBy=multi-user.target
X
in_desk systemctl daemon-reload; in_desk systemctl enable --now desk desk-view 2>&1 | tail -1
echo "His desktop runs."
