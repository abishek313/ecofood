from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import bcrypt
from datetime import datetime

from models import db, User, DistributionPoint, FoodDonation, Transaction

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///foodwaste.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.checkpw(password.encode('utf-8'), user.password):
            login_user(user)
            return redirect_dashboard(user.role)
        else:
            flash('Invalid username or password', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
            
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        new_user = User(username=username, password=hashed_password, role=role)
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        return redirect_dashboard(role)
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

def redirect_dashboard(role):
    if role == 'Donor':
        return redirect(url_for('donor_dashboard'))
    elif role == 'Recipient':
        return redirect(url_for('recipient_dashboard'))
    elif role == 'Admin':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('index'))

@app.route('/donor/dashboard', methods=['GET', 'POST'])
@login_required
def donor_dashboard():
    if current_user.role != 'Donor':
        return redirect_dashboard(current_user.role)
        
    if request.method == 'POST':
        food_type = request.form.get('type')
        quantity = int(request.form.get('quantity'))
        expiry_date = request.form.get('expiry_date')
        expiry_time = request.form.get('expiry_time')
        point_id = request.form.get('distribution_point_id')
        
        expiry_datetime_str = f"{expiry_date} {expiry_time}"
        expiry = datetime.strptime(expiry_datetime_str, "%Y-%m-%d %H:%M")
        
        new_donation = FoodDonation(
            donor_id=current_user.id,
            type=food_type,
            quantity=quantity,
            expiry_time=expiry,
            distribution_point_id=point_id
        )
        db.session.add(new_donation)
        db.session.commit()
        flash('Food donation registered successfully!', 'success')
        return redirect(url_for('donor_dashboard'))
        
    points = DistributionPoint.query.all()
    donations = FoodDonation.query.filter_by(donor_id=current_user.id).all()
    return render_template('donor_dashboard.html', points=points, donations=donations)

@app.route('/recipient/dashboard')
@login_required
def recipient_dashboard():
    if current_user.role != 'Recipient':
        return redirect_dashboard(current_user.role)
        
    available_food = FoodDonation.query.filter_by(status='Available').all()
    return render_template('recipient_dashboard.html', available_food=available_food)

@app.route('/claim_food/<int:food_id>', methods=['POST'])
@login_required
def claim_food(food_id):
    if current_user.role != 'Recipient':
        return redirect_dashboard(current_user.role)
        
    food = FoodDonation.query.get_or_404(food_id)
    if food.status == 'Available':
        food.status = 'Claimed'
        transaction = Transaction(food_id=food.id, recipient_id=current_user.id)
        db.session.add(transaction)
        db.session.commit()
        flash('Food claimed successfully!', 'success')
    else:
        flash('Food is no longer available.', 'error')
        
    return redirect(url_for('recipient_dashboard'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'Admin':
        return redirect_dashboard(current_user.role)
        
    inventory = FoodDonation.query.all()
    transactions = Transaction.query.order_by(Transaction.timestamp.desc()).all()
    return render_template('admin_dashboard.html', inventory=inventory, transactions=transactions)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create some default distribution points if they don't exist
        if not DistributionPoint.query.first():
            db.session.add(DistributionPoint(name="Downtown Center", location="123 Main St", capacity=500))
            db.session.add(DistributionPoint(name="Uptown Machine", location="456 High St", capacity=200))
            db.session.commit()
    app.run(debug=True, port=5000)
