#!/usr/bin/env python3
"""
Run Flask app with ngrok tunneling
This exposes your local Flask app to the internet via ngrok
"""

import time
from pyngrok import ngrok, conf
from core import create_app

app = create_app()
try:
    # Kill ALL existing ngrok tunnels and processes first
    try:
        for tunnel in ngrok.get_tunnels():
            ngrok.disconnect(tunnel.public_url)
    except:
        pass
    try:
        ngrok.kill()
    except:
        pass

    time.sleep(2)

    # Open a fresh ngrok tunnel to localhost:5000
    public_url = ngrok.connect(5000, "http")
    print("\n" + "="*60)
    print("  EHS Kenya — Now Online via ngrok!")
    print("="*60)
    print(f"  Public URL: {public_url}")
    print(f"  Local URL:  http://localhost:5000")
    print("="*60 + "\n")

except Exception as e:
    print(f"Warning: ngrok setup failed ({str(e)})")
    print("Running Flask locally only...\n")

# Start Flask app
app.run(host='0.0.0.0', port=5000, debug=False)
