# Raspberry Pi Hybrid Server Infrastructure

This document outlines the background architecture running on the Raspberry Pi node (ubuntu.tailb32b93.ts.net). It details how Tailscale Funnel, Caddy Reverse Proxy, and a modular FastAPI application engine are configured to handle concurrent traffic for media streaming and secure, decoupled frontend web features.

## Architectural Overview

```text
[ Public Web Traffic ]
         │
         ▼ (Port 443 | HTTPS Encryption)
┌────────────────────────────────────────┐
│      Tailscale Funnel Daemon           │
└────────────────────────────────────────┘
         │
         ▼ (Port 80 | Internal HTTP Decrypted)
┌────────────────────────────────────────┐
│           Caddy Web Server             │
└────────────────────────────────────────┘
         │
         ├─► [ Path: /web/* ]  ──────► Jellyfin Media Player (Port 8096)
         │
         └─► [ Path: /api/* ]  ──────► FastAPI Application Engine (Port 5000)
```

---

## Component Configurations

### 1. Public Gateway: Tailscale Funnel
Tailscale Funnel manages secure public internet traffic ingress entirely over outbound connections, bypassing local firewall or router port forwarding.
* **Public Entry Address:** https://ts.net
* **Execution Status:** Active persistent background task (--bg)
* **Internal Target:** Proxied to local Caddy engine on port 80

### 2. Network Routing Layer: Caddy
Caddy intercepts incoming unencrypted requests on internal port 80, processes route filters, injects necessary header options, and handles reverse proxy handshakes.

**Configuration File (/etc/caddy/Caddyfile):**
```caddy
{
    auto_https off # Bypasses Let's Encrypt conflicts with Tailscale
}

http://ts.net {
    # 1. API Route Manager (Handles automated CORS security for GitHub Pages)
    @api path /api/*
    handle @api {
        header Access-Control-Allow-Origin "https://github.io"
        header Access-Control-Allow-Methods "GET, POST, OPTIONS, PUT, DELETE"
        header Access-Control-Allow-Headers "Content-Type, Authorization"

        reverse_proxy 127.0.0.1:5000
    }

    # 2. Global Catch-All Handler (Routes core system layers to Jellyfin)
    handle {
        reverse_proxy 127.0.0.1:8096
    }
}
```

### 3. Application Layer: FastAPI Backend Engine
The Python FastAPI application processes modern full-stack web requests and runs in an isolated Python Virtual Environment (.venv).
* **Listening Interface:** Bound strictly to local address context 127.0.0.1:5000
* **Scalability Pattern:** Implements an APIRouter() folder setup to handle separate components (e.g. /api/map-data, /api/weather) cleanly across dedicated code files.

---

## System Maintenance Commands

### Manage the Network Ingress
* **Check Funnel Status:** tailscale funnel status
* **Start Funnel in Background:** sudo tailscale funnel --bg 80
* **Reset Funnel Rules:** sudo tailscale funnel reset

### Manage Caddy Server Configuration
* **Check Status:** sudo systemctl status caddy
* **Reload Configuration Safely:** sudo systemctl reload caddy
* **Restart Caddy System Service:** sudo systemctl restart caddy

### Manage FastAPI Engine Service
* **Check Process Status:** sudo systemctl status fastapi-backend
* **Restart Backend Code Changes:** sudo systemctl restart fastapi-backend
* **Read Live Streaming Logs:** journalctl -u fastapi-backend.service -f
