import asyncio
import websockets
import json
import pathlib
import sys

# ---------------------------
# Config loader
# ---------------------------
CONFIG_FILE = "config.json"

def load_config():
    """
    Load configuration from config.json.
    Required fields:
      - engine_path : path to Stockfish/Lc0 binary
      - host        : hostname/IP for WebSocket server
      - port        : port for WebSocket server
    Optional:
      - logging     : whether to log browser/engine messages (default: False)
    """
    path = pathlib.Path(CONFIG_FILE)
    if not path.exists():
        print("❌ Missing config.json (engine_path, host, port required).")
        sys.exit(1)
    return json.loads(path.read_text())

config = load_config()

# Server config
HOST = config.get("host", "127.0.0.1")
PORT = config.get("port", 5000)

# Path to UCI engine binary (Stockfish, Lc0, etc.)
ENGINE_PATH = config.get("engine_path")

# Enable/disable verbose logging (default False)
LOGGING = config.get("logging", False)

# Validate engine binary
if not pathlib.Path(ENGINE_PATH).exists():
    print(f"❌ Engine not found at {ENGINE_PATH}")
    sys.exit(1)

# ---------------------------
# Handle a single client
# ---------------------------
async def handle_connection(websocket):
    """
    Handles one WebSocket connection = one browser tab.
    - Spawns a dedicated UCI engine process (Stockfish, Lc0, etc.)
    - Forwards JSON messages from browser → engine
    - Sends engine output → browser
    - Shuts down engine when connection closes
    """
    if LOGGING:
        print("⚡ New WebSocket connection, spawning engine...")

    # Start engine process with async I/O pipes
    process = await asyncio.create_subprocess_exec(
        ENGINE_PATH,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    async def read_stdout():
        """
        Background task to continuously read engine stdout.
        For each line:
        - Log it (if logging enabled)
        - Send it as JSON {"output": "..."} to the browser
        """
        while True:
            line = await process.stdout.readline()
            if not line:  # EOF → engine exited
                break
            msg = line.decode().strip()
            if msg:
                if LOGGING:
                    print(f"[Engine OUT] {msg}")
                await websocket.send(json.dumps({"output": msg}))

    # Start reading engine output in the background
    reader_task = asyncio.create_task(read_stdout())

    try:
        # Main loop: read messages from browser
        async for message in websocket:
            if LOGGING:
                print(f"[Browser IN] {message}")

            try:
                # Expecting JSON like {"command": "uci"} or {"command": "go infinite"}
                data = json.loads(message)
                cmd = data.get("command")
                if cmd:
                    if LOGGING:
                        print(f"[Proxy → Engine] {cmd}")
                    # Write command to engine stdin
                    process.stdin.write((cmd + "\n").encode())
                    await process.stdin.drain()
            except Exception as e:
                # If invalid JSON or bad message
                err = f"Invalid message: {e}"
                if LOGGING:
                    print(f"❌ {err}")
                await websocket.send(json.dumps({"error": str(e)}))
    finally:
        # When browser tab closes → stop engine
        if LOGGING:
            print("🔌 Connection closed, shutting down engine...")

        try:
            # Ask engine to quit cleanly
            process.stdin.write(b"quit\n")
            await process.stdin.drain()
        except Exception:
            pass

        # Kill if still running
        process.terminate()

        # Wait for reader to finish
        await reader_task

# ---------------------------
# Entry point
# ---------------------------
async def main():
    """
    Start the WebSocket server.
    Each connection handled by `handle_connection`.
    """
    async with websockets.serve(handle_connection, HOST, PORT):
        print(f"✅ Engine Proxy running on ws://{HOST}:{PORT}")
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Proxy stopped by user")
