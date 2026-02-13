from flask import Flask, render_template, redirect, url_for, session, flash, g, request
from flask_wtf import FlaskForm, CSRFProtect
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email
import bcrypt
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'super-secret-key'
csrf = CSRFProtect(app)

# Database config
app.config['DATABASE'] = os.path.join(app.root_path, 'userside.db')

# ----- DB Helpers -----
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop('db', None)
    if db:
        db.close()

def init_db():
    db = get_db()
    db.execute('''CREATE TABLE IF NOT EXISTS userdata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL)''')

    db.execute('''CREATE TABLE IF NOT EXISTS railwaydata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    employeeid TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL)''')
    db.commit()

# ----- WTForms -----
class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Register")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")

class RailwayRegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])
    email = StringField("Email", validators=[DataRequired(), Email()])
    employeeid = StringField("Employee ID", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Register")

class RailwayLoginForm(FlaskForm):
    employeeid = StringField("Employee ID", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")

# ----- Routes -----
@app.before_request
def before_request():
    init_db()

@app.route('/')
def index():
    return "Welcome to the Flask Auth System!"

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        db = get_db()
        name = form.name.data
        email = form.email.data
        password = bcrypt.hashpw(form.password.data.encode(), bcrypt.gensalt())

        try:
            db.execute("INSERT INTO userdata (name, email, password) VALUES (?, ?, ?)",
                       (name, email, password))
            db.commit()
            flash("Registration successful. Please log in.")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Email already registered.")
    return render_template('usersign.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        db = get_db()
        email = form.email.data
        password = form.password.data

        user = db.execute("SELECT * FROM userdata WHERE email = ?", (email,)).fetchone()
        if user and bcrypt.checkpw(password.encode(), user['password']):
            session['user_id'] = user['id']
            flash("Login successful.")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials.")
    return render_template('userindex.html', form=form)

@app.route('/railwaysignup', methods=['GET', 'POST'])
def railwaysignup():
    form = RailwayRegisterForm()
    if form.validate_on_submit():
        db = get_db()
        name = form.name.data
        email = form.email.data
        employeeid = form.employeeid.data
        password = bcrypt.hashpw(form.password.data.encode(), bcrypt.gensalt())

        try:
            db.execute("INSERT INTO railwaydata (name, email, employeeid, password) VALUES (?, ?, ?, ?)",
                       (name, email, employeeid, password))
            db.commit()
            flash("Railway employee registered successfully.")
            return redirect(url_for('railwaylogin'))
        except sqlite3.IntegrityError:
            flash("Email or Employee ID already exists.")
    return render_template('railwaysignup.html', form=form)

@app.route('/railwaylogin', methods=['GET', 'POST'])
def railwaylogin():
    form = RailwayLoginForm()
    if form.validate_on_submit():
        db = get_db()
        employeeid = form.employeeid.data
        password = form.password.data

        user = db.execute("SELECT * FROM railwaydata WHERE employeeid = ?", (employeeid,)).fetchone()
        if user and bcrypt.checkpw(password.encode(), user['password']):
            session['user_id'] = user['id']
            flash("Railway login successful.")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid employee ID or password.")
    return render_template('railwaylogin.html', form=form)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for('login'))
from flask_mail import Mail, Message

# Flask Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your_email@gmail.com'
app.config['MAIL_PASSWORD'] = 'your_email_app_password'  # not your real password

mail = Mail(app)
# ----- Main -----
if __name__ == '__main__':
    app.run(debug=True)
