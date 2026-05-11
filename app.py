import os
import sys
from dotenv import load_dotenv
from core import create_app

load_dotenv(override=True)

app = create_app()

if __name__ == '__main__':
    # Fix encoding for Windows console
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass

    port = int(os.environ.get('PORT', 5000))
    is_dev = os.environ.get('FLASK_ENV', 'development') == 'development'

    print()
    print("=" * 52)
    print("  EHS Kenya - Emergency Helicopter Services")
    print("  -" * 24)
    print(f"  Server:  http://localhost:{port}")
    print(f"  Mode:    {'Development' if is_dev else 'Production'}")
    print("  Version: 3.0 Professional")
    print("=" * 52)
    print()

    # Only run development server if explicitly in dev mode
    # Production uses gunicorn via Procfile
    if is_dev:
        app.run(debug=True, host='0.0.0.0', port=port)
    else:
        # For production, just ensure app is ready for gunicorn
        app.run(debug=False, host='0.0.0.0', port=port)
