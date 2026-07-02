from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from tasks import SessionLocal, TaskLog, process_payment_background, call_openai_api_background

app = FastAPI(title="Fully Automated Modular Monolith")

# إعداد تصاريح العبور الشاملة لجميع أنواع الطلبات بما فيها OPTIONS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PaymentRequest(BaseModel):
    user_id: int
    amount: float

class AIRequest(BaseModel):
    user_id: int
    prompt: str

@app.get("/")
def read_root():
    return {"status": "online", "message": "Ready"}

@app.post("/api/billing/charge")
def charge_user(request: PaymentRequest):
    db = SessionLocal()
    new_task = TaskLog(user_id=request.user_id, task_type="billing", amount=request.amount, status="pending")
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    db.close()
    process_payment_background.delay(new_task.id, request.user_id, request.amount)
    return {"status": "queued", "task_id": new_task.id}

@app.post("/api/ai/generate")
def generate_ai_text(request: AIRequest):
    db = SessionLocal()
    new_task = TaskLog(user_id=request.user_id, task_type="ai", status="pending")
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    db.close()
    call_openai_api_background.delay(new_task.id, request.user_id, request.prompt)
    return {"status": "queued", "task_id": new_task.id}

@app.get("/api/tasks/{task_id}")
def get_task_status(task_id: int):
    db = SessionLocal()
    task = db.query(TaskLog).filter(TaskLog.id == task_id).first()
    db.close()
    if not task:
        raise HTTPException(status_code=404, detail="Not Found")
    return {
        "task_id": task.id,
        "type": task.task_type,
        "status": task.status,
        "result": task.result_output
    }
