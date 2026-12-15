from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def check_application_status():
    return {'status':'healthy'}

@app.get("/revenue")
def revenue(year:int):
    return {'year':year}

@app.get("/chat")
def chat(question:str):
    return {'question':question}

@app.post("/chat")
def chat_post(question:str):
    return {'question':question}

@app.get("/customers/{customer_id}")
def get_customer(customer_id:int):
    return {'customer_id':customer_id}