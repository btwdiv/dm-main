from database import get_db
from bson import ObjectId
from datetime import datetime
import bcrypt

def _db():
    db = get_db()
    if db is None:
        raise RuntimeError("Database not connected. Set MONGO_URI (and DB_NAME) in your environment.")
    return db

class User:
    COLLECTION = 'users'
    
    @staticmethod
    def create(username, email, password, role='trainee', full_name=None):
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        user = {
            'username': username,
            'email': email,
            'password': hashed,
            'role': role,  # admin, trainer, trainee
            'full_name': full_name or username,
            'created_at': datetime.utcnow(),
            'is_active': True,
            'performance_scores': [],
            'average_score': 0
        }
        result = _db()[User.COLLECTION].insert_one(user)
        return result.inserted_id
    
    @staticmethod
    def find_by_email(email):
        return _db()[User.COLLECTION].find_one({'email': email})
    
    @staticmethod
    def find_by_username(username):
        return _db()[User.COLLECTION].find_one({'username': username})
    
    @staticmethod
    def find_by_id(user_id):
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        return _db()[User.COLLECTION].find_one({'_id': user_id})
    
    @staticmethod
    def find_all(role=None):
        query = {}
        if role:
            query['role'] = role
        return list(_db()[User.COLLECTION].find(query))
    
    @staticmethod
    def update(user_id, data):
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        return _db()[User.COLLECTION].update_one(
            {'_id': user_id},
            {'$set': data}
        )
    
    @staticmethod
    def delete(user_id):
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        return _db()[User.COLLECTION].delete_one({'_id': user_id})
    
    @staticmethod
    def check_password(user, password):
        return bcrypt.checkpw(password.encode('utf-8'), user['password'])
    
    @staticmethod
    def update_performance_score(user_id, new_score):
        user = User.find_by_id(user_id)
        if user:
            scores = user.get('performance_scores', [])
            scores.append(new_score)
            avg_score = sum(scores) / len(scores) if scores else 0
            User.update(user_id, {
                'performance_scores': scores,
                'average_score': round(avg_score, 2)
            })


class Training:
    COLLECTION = 'trainings'
    
    @staticmethod
    def create(title, description, date, time, duration, location, trainer_id, max_participants=20):
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
        
        training = {
            'title': title,
            'description': description,
            'date': date,
            'time': time,
            'duration': duration,
            'location': location,
            'trainer_id': trainer_id,
            'max_participants': max_participants,
            'enrolled_trainees': [],
            'attendance': [],
            'status': 'scheduled',  # scheduled, ongoing, completed, cancelled
            'created_at': datetime.utcnow(),
            'resources_booked': []
        }
        result = _db()[Training.COLLECTION].insert_one(training)
        return result.inserted_id
    
    @staticmethod
    def find_by_id(training_id):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        return _db()[Training.COLLECTION].find_one({'_id': training_id})
    
    @staticmethod
    def find_all(filters=None):
        query = filters or {}
        return list(_db()[Training.COLLECTION].find(query).sort('date', 1))
    
    @staticmethod
    def find_by_trainer(trainer_id):
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
        return list(_db()[Training.COLLECTION].find({'trainer_id': trainer_id}))
    
    @staticmethod
    def find_by_trainee(trainee_id):
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        return list(_db()[Training.COLLECTION].find({'enrolled_trainees': trainee_id}))
    
    @staticmethod
    def update(training_id, data):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        return _db()[Training.COLLECTION].update_one(
            {'_id': training_id},
            {'$set': data}
        )
    
    @staticmethod
    def delete(training_id):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        return _db()[Training.COLLECTION].delete_one({'_id': training_id})
    
    @staticmethod
    def enroll_trainee(training_id, trainee_id):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        return _db()[Training.COLLECTION].update_one(
            {'_id': training_id},
            {'$addToSet': {'enrolled_trainees': trainee_id}}
        )
    
    @staticmethod
    def mark_attendance(training_id, trainee_id, present=True):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
            
        attendance_record = {
            'trainee_id': trainee_id,
            'present': present,
            'timestamp': datetime.utcnow()
        }
        return _db()[Training.COLLECTION].update_one(
            {'_id': training_id},
            {'$push': {'attendance': attendance_record}}
        )
    
    @staticmethod
    def check_conflicts(date, time, trainer_id, location):
        """Check for scheduling conflicts"""
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
            
        existing = _db()[Training.COLLECTION].find_one({
            'date': date,
            'time': time,
            '$or': [
                {'trainer_id': trainer_id},
                {'location': location}
            ],
            'status': {'$ne': 'cancelled'}
        })
        return existing is not None


class Evaluation:
    COLLECTION = 'evaluations'
    
    @staticmethod
    def create(training_id, trainee_id, trainer_id, score, feedback, skill_scores=None):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
            
        evaluation = {
            'training_id': training_id,
            'trainee_id': trainee_id,
            'trainer_id': trainer_id,
            'score': score,  # 1-10
            'feedback': feedback,
            'skill_scores': skill_scores or {},
            'created_at': datetime.utcnow()
        }
        result = _db()[Evaluation.COLLECTION].insert_one(evaluation)
        
        # Update trainee's performance score
        User.update_performance_score(trainee_id, score)
        
        return result.inserted_id
    
    @staticmethod
    def find_by_trainee(trainee_id):
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        return list(_db()[Evaluation.COLLECTION].find({'trainee_id': trainee_id}).sort('created_at', -1))
    
    @staticmethod
    def find_by_training(training_id):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        return list(_db()[Evaluation.COLLECTION].find({'training_id': training_id}))
    
    @staticmethod
    def find_by_trainer(trainer_id):
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
        return list(_db()[Evaluation.COLLECTION].find({'trainer_id': trainer_id}))
    
    @staticmethod
    def get_trainee_stats(trainee_id):
        evaluations = Evaluation.find_by_trainee(trainee_id)
        if not evaluations:
            return {'average': 0, 'total': 0, 'trend': 0, 'highest': 0, 'lowest': 0}
        
        scores = [e['score'] for e in evaluations]
        avg = sum(scores) / len(scores)
        
        # Calculate trend (last 3 vs previous 3)
        trend = 0
        if len(scores) >= 4:
            recent_avg = sum(scores[:3]) / 3
            older_avg = sum(scores[3:6]) / 3 if len(scores) >= 6 else sum(scores[3:]) / (len(scores) - 3)
            trend = recent_avg - older_avg
        
        return {
            'average': round(avg, 2),
            'total': len(evaluations),
            'trend': round(trend, 2),
            'highest': max(scores) if scores else 0,
            'lowest': min(scores) if scores else 0
        }


class Resource:
    COLLECTION = 'resources'
    
    @staticmethod
    def create(name, resource_type, condition, location, quantity=1, description=''):
        resource = {
            'name': name,
            'type': resource_type,  # weapons, vehicles, equipment, rooms
            'condition': condition,  # excellent, good, fair, poor, damaged
            'location': location,
            'quantity': quantity,
            'available_quantity': quantity,
            'description': description,
            'is_available': True,
            'created_at': datetime.utcnow(),
            'maintenance_schedule': []
        }
        result = _db()[Resource.COLLECTION].insert_one(resource)
        return result.inserted_id
    
    @staticmethod
    def find_by_id(resource_id):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        return _db()[Resource.COLLECTION].find_one({'_id': resource_id})
    
    @staticmethod
    def find_all(resource_type=None):
        query = {}
        if isinstance(resource_type, dict):
            query = resource_type
        elif resource_type:
            query['type'] = resource_type
        return list(_db()[Resource.COLLECTION].find(query))
    
    @staticmethod
    def update(resource_id, data):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        return _db()[Resource.COLLECTION].update_one(
            {'_id': resource_id},
            {'$set': data}
        )
    
    @staticmethod
    def delete(resource_id):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        return _db()[Resource.COLLECTION].delete_one({'_id': resource_id})
    
    @staticmethod
    def update_availability(resource_id, is_available):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        return _db()[Resource.COLLECTION].update_one(
            {'_id': resource_id},
            {'$set': {'is_available': is_available}}
        )


class Booking:
    COLLECTION = 'bookings'
    
    @staticmethod
    def create(resource_id, training_id, booked_by, date, start_time, end_time, quantity=1):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        if isinstance(booked_by, str):
            booked_by = ObjectId(booked_by)
            
        # Check if resource is available
        existing = _db()[Booking.COLLECTION].find_one({
            'resource_id': resource_id,
            'date': date,
            '$or': [
                {'start_time': {'$lte': start_time, '$gte': end_time}},
                {'end_time': {'$gte': start_time, '$lte': end_time}}
            ]
        })
        
        if existing:
            return None, "Resource already booked for this time slot"
        
        booking = {
            'resource_id': resource_id,
            'training_id': training_id,
            'booked_by': booked_by,
            'date': date,
            'start_time': start_time,
            'end_time': end_time,
            'quantity': quantity,
            'status': 'confirmed',
            'created_at': datetime.utcnow()
        }
        
        result = _db()[Booking.COLLECTION].insert_one(booking)
        
        # Update resource availability
        resource = Resource.find_by_id(resource_id)
        if resource and resource['available_quantity'] >= quantity:
            Resource.update(resource_id, {
                'available_quantity': resource['available_quantity'] - quantity
            })
        
        return result.inserted_id, "Booking successful"
    
    @staticmethod
    def find_by_resource(resource_id):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        return list(_db()[Booking.COLLECTION].find({'resource_id': resource_id}))
    
    @staticmethod
    def find_by_training(training_id):
        if isinstance(training_id, str):
            training_id = ObjectId(training_id)
        return list(_db()[Booking.COLLECTION].find({'training_id': training_id}))
    
    @staticmethod
    def get_availability(resource_id, date):
        if isinstance(resource_id, str):
            resource_id = ObjectId(resource_id)
        bookings = _db()[Booking.COLLECTION].find({
            'resource_id': resource_id,
            'date': date
        })
        return list(bookings)


class Goal:
    COLLECTION = 'goals'
    
    @staticmethod
    def create(trainee_id, trainer_id, description, target_score, deadline):
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        if isinstance(trainer_id, str):
            trainer_id = ObjectId(trainer_id)
            
        goal = {
            'trainee_id': trainee_id,
            'trainer_id': trainer_id,
            'description': description,
            'target_score': target_score,
            'current_score': 0,
            'deadline': deadline,
            'status': 'active',  # active, achieved, failed
            'created_at': datetime.utcnow(),
            'achieved_at': None
        }
        return _db()[Goal.COLLECTION].insert_one(goal)
    
    @staticmethod
    def find_by_trainee(trainee_id):
        if isinstance(trainee_id, str):
            trainee_id = ObjectId(trainee_id)
        return list(_db()[Goal.COLLECTION].find({'trainee_id': trainee_id}))