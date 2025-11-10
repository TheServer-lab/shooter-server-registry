"""
registry_server.py — GameIck Global Server List
-----------------------------------------------
Deploy this on Render.com to host the public server directory.
"""

import asyncio, json, os, time
from aiohttp import web
import aiohttp_cors

DATA_FILE = "servers.json"
SERVER_TIMEOUT = 180  # seconds

SERVERS = []

def load_servers():
    global SERVERS
    if os.path.exists(DATA_FILE):
        try:
            SERVERS = json.load(open(DATA_FILE, "r", encoding="utf-8"))
        except Exception:
            SERVERS = []
    else:
        SERVERS = []

def save_servers():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(SERVERS, f, indent=2)

def cleanup_servers():
    now = time.time()
    before = len(SERVERS)
    SERVERS[:] = [s for s in SERVERS if now - s.get("last_seen", 0) < SERVER_TIMEOUT]
    if len(SERVERS) != before:
        save_servers()

# ----------------- Handlers -----------------
async def list_servers(request):
    cleanup_servers()
    return web.json_response({"ok": True, "servers": SERVERS})

async def register_server(request):
    try:
        data = await request.json()
    except:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    name = data.get("name")
    if not name:
        return web.json_response({"ok": False, "error": "Missing name"}, status=400)

    now = time.time()
    # update or add new
    for s in SERVERS:
        if s["name"] == name:
            s.update(data)
            s["last_seen"] = now
            save_servers()
            return web.json_response({"ok": True, "updated": True})
    data["last_seen"] = now
    SERVERS.append(data)
    save_servers()
    return web.json_response({"ok": True, "registered": True})

async def remove_server(request):
    name = request.match_info.get("name")
    before = len(SERVERS)
    SERVERS[:] = [s for s in SERVERS if s.get("name") != name]
    if len(SERVERS) != before:
        save_servers()
        return web.json_response({"ok": True, "removed": name})
    return web.json_response({"ok": False, "error": "Server not found"}, status=404)

# ----------------- App Setup -----------------
def create_app():
    load_servers()
    app = web.Application()
    app.router.add_get("/list", list_servers)
    app.router.add_post("/register", register_server)
    app.router.add_delete("/remove/{name}", remove_server)

    # Enable CORS so browser clients can fetch the list
    cors = aiohttp_cors.setup(app, defaults={
        "*": aiohttp_cors.ResourceOptions(
            allow_credentials=True,
            expose_headers="*",
            allow_headers="*",
        )
    })
    for route in list(app.router.routes()):
        cors.add(route)

    return app

if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", 9000))  # Render provides PORT env variable
    web.run_app(app, host="0.0.0.0", port=port)
