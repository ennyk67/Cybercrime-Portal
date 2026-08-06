from app import create_app, db
from app.models import User, Complaint

app = create_app()
with app.app_context():
    user = User.query.filter_by(email='jojomartinn34@gmail.com').first()
    if user is None:
        print('No such user')
    else:
        count = Complaint.query.filter_by(user_id=user.id).count()
        if count > 0:
            print(f'Cannot delete: this user has {count} complaint(s) attached.')
        else:
            db.session.delete(user)
            db.session.commit()
            print('Deleted')