from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False) # 'Donor', 'Recipient', 'Admin'
    
    # Relationships
    donations = db.relationship('FoodDonation', backref='donor', lazy=True, foreign_keys='FoodDonation.donor_id')
    received_food = db.relationship('Transaction', backref='recipient', lazy=True, foreign_keys='Transaction.recipient_id')

class DistributionPoint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(250), nullable=False)
    capacity = db.Column(db.Integer, default=100)
    
    food_donations = db.relationship('FoodDonation', backref='location', lazy=True)

class FoodDonation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(150), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)
    distribution_point_id = db.Column(db.Integer, db.ForeignKey('distribution_point.id'), nullable=True)
    status = db.Column(db.String(50), default='Available') # 'Available', 'Claimed', 'Expired'
    
    transactions = db.relationship('Transaction', backref='food', lazy=True)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    food_id = db.Column(db.Integer, db.ForeignKey('food_donation.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
