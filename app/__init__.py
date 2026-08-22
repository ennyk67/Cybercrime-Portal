from sqlalchemy import inspect, text
from flask import Flask, app
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
import os
import shutil


db = SQLAlchemy()
login_manager = LoginManager()


def _database_path(basedir):
    """Store the database outside OneDrive to avoid sync wiping SQLite data."""
    if os.name == 'nt':
        data_dir = os.path.join(
            os.environ.get('LOCALAPPDATA', basedir),
            'CybercrimePortal',
        )
    else:
        data_dir = os.path.join(basedir, 'instance')

    os.makedirs(data_dir, exist_ok=True)
    db_path = os.path.join(data_dir, 'cybercrime.db')

    legacy_db = os.path.join(basedir, 'instance', 'cybercrime.db')
    if not os.path.exists(db_path) and os.path.exists(legacy_db):
        shutil.copy2(legacy_db, db_path)

    return db_path


def create_app():
    app = Flask(__name__, template_folder='templates')
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')

    basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    db_path = _database_path(basedir)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path.replace('\\', '/')

    upload_folder = os.path.join(basedir, 'uploads')
    app.config['UPLOAD_FOLDER'] = upload_folder
    os.makedirs(upload_folder, exist_ok=True)

    db.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes import main
    from .auth import auth
    from .complaints import complaints

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(complaints)
    from .investigator import investigator
    app.register_blueprint(investigator)

    with app.app_context():
        db.create_all()
                # Upgrade existing SQLite databases with newly added columns
        inspector = inspect(db.engine)

        if 'complaint' in inspector.get_table_names():
            complaint_columns = {
                column['name']
                for column in inspector.get_columns('complaint')
            }

            with db.engine.begin() as connection:
                if 'notes' not in complaint_columns:
                    connection.execute(
                        text('ALTER TABLE complaint ADD COLUMN notes TEXT')
                    )

                if 'resolved_at' not in complaint_columns:
                    connection.execute(
                        text('ALTER TABLE complaint ADD COLUMN resolved_at DATETIME')
                    )

        if 'evidence' in inspector.get_table_names():
            evidence_columns = {
                column['name']
                for column in inspector.get_columns('evidence')
            }

            with db.engine.begin() as connection:
                if 'tx_hash' not in evidence_columns:
                    connection.execute(
                        text('ALTER TABLE evidence ADD COLUMN tx_hash TEXT')
                    )

                if 'ipfs_cid' not in evidence_columns:
                    connection.execute(
                        text('ALTER TABLE evidence ADD COLUMN ipfs_cid TEXT')
                    )

                if 'blockchain_stored' not in evidence_columns:
                    connection.execute(
                        text(
                            'ALTER TABLE evidence '
                            'ADD COLUMN blockchain_stored BOOLEAN DEFAULT 0'
                        )
                    )
    return app