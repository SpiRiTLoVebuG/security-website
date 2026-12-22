from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-change-me')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    posts = db.relationship('Post', backref='author', lazy=True)


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


@app.context_processor
def inject_user():
    uid = session.get('user_id')
    user = db.session.get(User, uid) if uid else None
    return {'current_user': user}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        if not username or len(password) < 6:
            flash('Логин не может быть пустым, пароль — минимум 6 символов', 'error')
            return redirect(url_for('register'))
        if User.query.filter_by(username=username).first():
            flash('Такой логин уже занят', 'error')
            return redirect(url_for('register'))
        user = User(username=username, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        flash('Регистрация успешна! Теперь войдите.', 'ok')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            return redirect(url_for('forum'))
        flash('Неверный логин или пароль', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))


@app.route('/forum')
def forum():
    posts = Post.query.order_by(Post.created.desc()).all()
    return render_template('forum.html', posts=posts)


@app.route('/new-post', methods=['GET', 'POST'])
def new_post():
    uid = session.get('user_id')
    if not uid:
        flash('Сначала войдите на сайт', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form['title'].strip()
        body = request.form['body'].strip()
        if title and body:
            p = Post(title=title, body=body, user_id=uid)
            db.session.add(p)
            db.session.commit()
            return redirect(url_for('forum'))
        flash('Заполните оба поля', 'error')
    return render_template('new_post.html')


with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
