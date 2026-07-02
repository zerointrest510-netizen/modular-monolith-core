import time
from celery import Celery
from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.orm import declarative_base, sessionmaker

# إعداد محرك المهام وقاعدة البيانات
celery_app = Celery("monolith_tasks", broker="redis://localhost:6379/0")
DATABASE_URL = "sqlite:///./monolith_system.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# هيكل جدول الحفظ (تم تصحيح primary_key هنا)
class TaskLog(Base):
    __tablename__ = "task_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    task_type = Column(String, nullable=False)
    status = Column(String, default="pending")
    result_output = Column(Text, nullable=True)
    amount = Column(Float, nullable=True)

# إنشاء الجدول تلقائياً
Base.metadata.create_all(bind=engine)

@celery_app.task
def process_payment_background(log_id: int, user_id: int, amount: float):
    db = SessionLocal()
    try:
        time.sleep(3)
        task = db.query(TaskLog).filter(TaskLog.id == log_id).first()
        if task:
            task.status = "completed"
            task.result_output = f"Successfully charged ${amount} via Gateway."
            db.commit()
    except Exception as e:
        task = db.query(TaskLog).filter(TaskLog.id == log_id).first()
        if task:
            task.status = "failed"
            task.result_output = str(e)
            db.commit()
    finally:
        db.close()

@celery_app.task
def call_openai_api_background(log_id: int, user_id: int, prompt: str):
    db = SessionLocal()
    try:
        time.sleep(4)
        task = db.query(TaskLog).filter(TaskLog.id == log_id).first()
        if task:
            task.status = "completed"
            task.result_output = f"AI Response for '{prompt}': [Generated Web Dashboard Structure Code]"
            db.commit()
    except Exception as e:
        task = db.query(TaskLog).filter(TaskLog.id == log_id).first()
        if task:
            task.status = "failed"
            task.result_output = str(e)
            db.commit()
    finally:
        db.close()
