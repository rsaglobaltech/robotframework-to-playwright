#!/bin/bash
Xvfb :1 -screen 0 1600x900x24 & sleep 1
export DISPLAY=:1
fluxbox >/dev/null 2>&1 &
x11vnc -display :1 -forever -shared -nopw -quiet >/dev/null 2>&1 &
websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &
exec socat TCP-LISTEN:8088,fork,reuseaddr,bind=127.0.0.1 TCP:nginx:8080
