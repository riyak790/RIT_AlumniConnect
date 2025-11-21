from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Secret key for session management
app.secret_key = "supersecretkey"

# Database setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ======================
# Database Models
# ======================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    role = db.Column(db.String(10), nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)

# ======================
# Routes
# ======================

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/get_started')
def get_started():
    return render_template('get_started.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        role = request.form['role']
        password = request.form['password']

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return "User already exists! Try logging in."

        new_user = User(name=name, email=email, role=role, password=password)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email, password=password).first()
        if user:
            session['user_id'] = user.id
            session['user_name'] = user.name
            return redirect(url_for('dashboard'))
        else:
            return "Invalid email or password. Try again!"

    return render_template('login.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])

    # --------------------
    # Student Dashboard
    # --------------------
    if user.role == 'student':
        query = request.args.get('query', '')
        if query:
            posts = Post.query.join(User).filter(
                (User.name.ilike(f"%{query}%")) |
                (Post.content.ilike(f"%{query}%"))
            ).all()
        else:
            posts = Post.query.join(User).add_columns(User.name, Post.content).all()
        return render_template('dashboard_student.html', name=user.name, posts=posts, query=query)

    # --------------------
    # Alumni Dashboard
    # --------------------
    elif user.role == 'alumni':
        if request.method == 'POST':
            content = request.form['content']
            new_post = Post(author_id=user.id, content=content)
            db.session.add(new_post)
            db.session.commit()
            return redirect(url_for('dashboard'))

        posts = Post.query.filter_by(author_id=user.id).all()
        return render_template('dashboard_alumni.html', name=user.name, posts=posts)

    else:
        return "Invalid role"
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)