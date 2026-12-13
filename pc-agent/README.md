# Pandit Ji PC Agent (first implementation)

This is the first PC-side milestone: authenticated, read-only folder browsing and file download.

## Safety model
- Listens only on 127.0.0.1 (not your LAN or public interface).
- Access is limited to folders explicitly passed in --roots.
- Requires a bearer token (24+ characters).
- Blocks common Windows/system folder names and rejects path traversal/symlinks.
- No upload, delete, rename, edit, shell, or Tally write operation exists.
- Downloads are limited to 25 MB.

## Windows 10/11 setup
1. Install Python 3.10+ from python.org.
2. Open PowerShell in this folder.
3. Set a long random token for this PowerShell session:
   $env:PANDITJI_TOKEN = [guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()
4. Start with only a dedicated work folder, not an entire drive:
   py .\pc-agent\agent.py --roots "C:\GST-Share"
5. Keep this PC on and connected while using it.

## Remote connection
Install and sign in to Tailscale on both the PC and phone using the same private tailnet. In another PowerShell window run:
   tailscale serve --bg http://127.0.0.1:8765
Use the HTTPS Tailscale device address on the phone. Do not configure router port forwarding or expose port 8765 publicly.

## API
Every request must include: Authorization: Bearer <same token>
- GET /api/status
- GET /api/roots
- GET /api/list?root=0&path=
- GET /api/download?root=0&path=relative/file.pdf

This milestone is not yet the Android client integration, GST/Tally audit engine, or a production security review. Do not use it with sensitive live business folders until tested with sample data.
