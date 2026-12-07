"""A tiny web service: it keeps running and answers penguin questions.

Kubernetes needs a program that stays up (predict.py answers once and stops).
Only Python's own web server is used, plus the trained model.

Run:  python serve.py
Ask:  http://localhost:8080/?bill=46.5&depth=15.2&flipper=217&mass=5200
"""
import os
import signal
import socket
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import joblib
import pandas as pd

# Load the trained model once, when the service starts
model = joblib.load("model.joblib")

# Which copy of the app is this? Inside Kubernetes this is the pod's name.
COPY_NAME = socket.gethostname()

# The app's version, set from outside (used to show an update)
VERSION = os.environ.get("VERSION", "v1")


class PenguinHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Log that a request came in, but never the numbers sent (privacy)
        print(f"{COPY_NAME} answered one request")

    def do_GET(self):
        # Read the numbers after the "?" in the web address
        query = parse_qs(urlparse(self.path).query)

        try:
            one_penguin = pd.DataFrame(
                [
                    {
                        "culmen_length_mm": float(query["bill"][0]),
                        "culmen_depth_mm": float(query["depth"][0]),
                        "flipper_length_mm": float(query["flipper"][0]),
                        "body_mass_g": float(query["mass"][0]),
                    }
                ]
            )
            species = model.predict(one_penguin)[0]
            answer = f"{species}   (answered by {COPY_NAME}, version {VERSION})\n"
            status = 200
        except (KeyError, ValueError):
            answer = "Ask like this: /?bill=46.5&depth=15.2&flipper=217&mass=5200\n"
            status = 400

        # Send the answer back as plain text
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(answer.encode())


# When Kubernetes says "please stop" (SIGTERM), stop straight away
signal.signal(signal.SIGTERM, lambda signal_number, frame: sys.exit(0))

# Listen on port 8080 on every network address, forever
print(f"{COPY_NAME} ({VERSION}) is listening on port 8080")
HTTPServer(("0.0.0.0", 8080), PenguinHandler).serve_forever()
