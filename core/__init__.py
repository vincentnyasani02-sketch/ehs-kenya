from flask import Flask, render_template
from core.config import Config


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register blueprints
    from core.routes.auth import auth
    from core.routes.dashboard import dashboard
    from core.routes.emergency import emergency
    from core.routes.dispatch import dispatch
    from core.routes.billing import billing
    from core.routes.fleet import fleet
    from core.routes.admin import admin

    app.register_blueprint(auth)
    app.register_blueprint(dashboard)
    app.register_blueprint(emergency)
    app.register_blueprint(dispatch)
    app.register_blueprint(billing)
    app.register_blueprint(fleet)
    app.register_blueprint(admin)

    # ── Custom Error Handlers ──
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_template('500.html'), 500

    return app
