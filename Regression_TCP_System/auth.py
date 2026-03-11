from flask_login import LoginManager
from mysql_database import MySQLDatabase
from models import User

login_manager = LoginManager()
login_manager.login_view = 'login'

db = MySQLDatabase()


@login_manager.user_loader
def load_user(user_id):
    return db.get_user_by_id(user_id)