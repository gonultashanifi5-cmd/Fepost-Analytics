"""Start the local panel and open it in the default browser."""
import threading
import webbrowser

import uvicorn


if __name__ == "__main__":
    timer = threading.Timer(2, webbrowser.open, args=("http://127.0.0.1:8000",))
    timer.daemon = True
    timer.start()
    uvicorn.run("app:app", host="127.0.0.1", port=8000)
