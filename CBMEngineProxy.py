# ===========================
# Imports
# ===========================

import asyncio        # Provides asynchronous I/O, lets us run tasks concurrently (non-blocking execution).
import websockets     # WebSocket library for Python (async-based), used to open server and client connections.
import json           # Built-in JSON library for encoding/decoding messages between client <-> server.
import pathlib        # Used to handle filesystem paths in an object-oriented way (cross-platform).
import sys            # Gives access to system functions like exiting the program.

# ===========================
# Config loader
# ===========================

CONFIG_FILE = "config.json"  # Name of the configuration file we expect in the same directory as this script.

def load_config():
    """
    Loads the server + engine configuration from config.json.

    Required fields:
      - engine_path : Path to the chess engine binary (e.g., Stockfish, Komodo, Berserk).
      - host        : IP/hostname on which the WebSocket server will run.
      - port        : Port number for the WebSocket server.

    Optional fields:
      - logging     : Boolean to enable verbose logging (default: False).
    """
    path = pathlib.Path(CONFIG_FILE)  # Represent the config file path as a pathlib object.
    if not path.exists():             # If config.json is missing, exit with error.
        print("❌ Missing config.json (engine_path, host, port required).")
        sys.exit(1)

    # Read entire file as text, then parse JSON into Python dict.
    return json.loads(path.read_text())

# Load the config into a dictionary
config = load_config()

# Extract server settings from config, with sensible defaults if missing.
HOST = config.get("host", "127.0.0.1")    # Default host: localhost
PORT = config.get("port", 5000)           # Default port: 5000

# Path to the chess engine binary (must exist on disk).
ENGINE_PATH = config.get("engine_path")

# Enable/disable verbose logging (default False).
LOGGING = config.get("logging", False)

# Validate that the engine binary actually exists on the filesystem.
if not pathlib.Path(ENGINE_PATH).exists():
    print(f"❌ Engine not found at {ENGINE_PATH}")
    sys.exit(1)  # Exit immediately if engine binary path is invalid.

# ===========================
# Handle a single client connection
# ===========================

async def handle_connection(websocket):
    """
    Handles exactly one WebSocket connection (i.e., one browser tab).
    Each client connection spawns its own chess engine process.

    Responsibilities:
    - Launch a dedicated chess engine (via subprocess).
    - Forward JSON messages from the browser → engine stdin.
    - Send engine stdout lines → back to browser (wrapped in JSON).
    - Cleanly shut down engine when browser tab disconnects.
    """

    if LOGGING:
        print("⚡ New WebSocket connection, spawning engine...")

    # Start the chess engine as a subprocess with async I/O pipes.
    process = await asyncio.create_subprocess_exec(
        ENGINE_PATH,
        stdin=asyncio.subprocess.PIPE,   # We'll send commands into engine stdin
        stdout=asyncio.subprocess.PIPE,  # We'll read engine responses from stdout
        stderr=asyncio.subprocess.PIPE   # Capture engine errors (not currently used)
    )

    # ---------------------------
    # Inner coroutine to stream engine stdout continuously
    # ---------------------------
    async def read_stdout():
        """
        Runs in the background, continuously reading engine stdout line by line.
        For each line:
        - If logging is enabled, print it.
        - Send to the browser as JSON {"output": "..."}.
        """
        while True:
            line = await process.stdout.readline()  # Read one line from engine
            if not line:  # If engine exits (EOF), break loop
                break
            msg = line.decode().strip()  # Decode bytes to string and strip whitespace
            if msg:
                if LOGGING:
                    print(f"[Engine OUT] {msg}")
                # Send JSON-encoded line to browser over WebSocket
                await websocket.send(json.dumps({"output": msg}))

    # Start background task that streams engine output
    reader_task = asyncio.create_task(read_stdout())

    try:
        # Main loop: read messages from browser over WebSocket
        async for message in websocket:
            if LOGGING:
                print(f"[Browser IN] {message}")

            try:
                # Expect messages in JSON format: {"command": "uci"} etc.
                data = json.loads(message)
                cmd = data.get("command")
                if cmd:
                    if LOGGING:
                        print(f"[Proxy → Engine] {cmd}")
                    # Send command to engine (newline required for UCI protocol).
                    process.stdin.write((cmd + "\n").encode())
                    await process.stdin.drain()  # Ensure it's actually sent
            except Exception as e:
                # Catch JSON decoding errors or bad message formats
                err = f"Invalid message: {e}"
                if LOGGING:
                    print(f"❌ {err}")
                # Notify browser that something went wrong
                await websocket.send(json.dumps({"error": str(e)}))
    finally:
        # When the client disconnects, shut down engine process.
        if LOGGING:
            print("🔌 Connection closed, shutting down engine...")

        try:
            # Ask engine to quit cleanly.
            process.stdin.write(b"quit\n")
            await process.stdin.drain()
        except Exception:
            pass  # Ignore errors if process already exited.

        # Force kill if still running.
        process.terminate()

        # Ensure background reader finishes.
        await reader_task

# ===========================
# Entry point (server startup)
# ===========================

async def main():
    """
    Entry point to start the WebSocket server.
    - Binds to HOST:PORT
    - Each new connection is handled by handle_connection()
    - Runs forever until interrupted
    """
    async with websockets.serve(handle_connection, HOST, PORT):
        print(f"✅ Engine Proxy running on ws://{HOST}:{PORT}")
        await asyncio.Future()  # Keep process alive forever (never resolves)

# ===========================
# Run the script
# ===========================

if __name__ == "__main__":
    try:
        asyncio.run(main())  # Start event loop and server
    except KeyboardInterrupt:
        # Graceful exit on Ctrl+C
        print("\n🛑 Proxy stopped by user")
