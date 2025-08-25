# CBMEngineProxy

WebSocket proxy that connects **Chessboard Magic** to UCI chess engines (Stockfish, Berserk, Komodo).

This allows Chessboard Magic to run a local chess engine on your computer and communicate with it directly through the browser.

## Requirements

- **Python 3.9+** installed
- A **UCI-compatible chess engine binary**, such as:

  - [Stockfish](https://stockfishchess.org/download/)
  - [Berserk](https://github.com/jhonnold/berserk)
  - [Komodo](https://komodochess.com/)

## Setup

1. Install [Python 3.9+](https://www.python.org/downloads/) on your system.
   Make sure `python` (or `python3` on macOS/Linux) is available in your terminal.

2. Download the files **CBMEngineProxy.py** and **config.json** from this repository.
   Save them together in the same folder.

3. Open a terminal in that folder and install the required dependency:

   ```bash
   pip install websockets
   ```

4. Edit **config.json** to point to your engine binary.

Windows Example:

```json
{
  "engine_path": "C:/Users/USERNAME/Downloads/stockfish/stockfish.exe",
  "host": "127.0.0.1",
  "port": 9480,
  "logging": true
}
```

macOS Example:

```json
{
  "engine_path": "/Users/USERNAME/Downloads/stockfish/stockfish",
  "host": "127.0.0.1",
  "port": 9480,
  "logging": true
}
```

Notes:

- `engine_path` → Full path to your engine binary (.exe on Windows, no extension on macOS/Linux).
- `host` → Usually leave as 127.0.0.1.
- `port` → Must match the port you will connect from Chessboard Magic.
- `logging` → Set to true for debugging, false for silent mode.

## Running the Proxy

Start the proxy with:

```bash
python CBMEngineProxy.py
```

If everything is correct, you’ll see:

```
✅ Engine Proxy running on ws://127.0.0.1:9480
```

## Using with Chessboard Magic

1. Launch Chessboard Magic in your browser.
2. Open the **Engine Card**.
3. Select **Engine Name → Local Engine**.
4. Enter the **host** and **port** from your `config.json` (e.g. `127.0.0.1:9480`).
5. The engine should now connect and start evaluating moves.

## Stopping the Proxy

Press **Ctrl + C** in the terminal to stop the server.

## Building a Standalone Executable

You can package the proxy into a standalone executable so it runs without requiring Python to be installed.

### Windows

1. Install [PyInstaller](https://pyinstaller.org/):

   ```bash
   pip install pyinstaller
   ```

2. Build the executable:

   ```bash
   pyinstaller --onefile CBMEngineProxy.py
   ```

3. The executable will be created in the `dist/` folder as `CBMEngineProxy.exe`.

4. Place your `config.json` in the same folder as `CBMEngineProxy.exe` and run it by double-clicking.

### macOS

1. Install [PyInstaller](https://pyinstaller.org/):

   ```bash
   pip install pyinstaller
   ```

2. Build the executable:

   ```bash
   pyinstaller --onefile CBMEngineProxy.py
   ```

3. The standalone app will be created in the `dist/` folder as `CBMEngineProxy`.

4. Place your `config.json` in the same folder and run it from Terminal:

   ```bash
   ./CBMEngineProxy
   ```

## License

MIT
