from fastapi import FastAPI

app = FastAPI(title="Inetum RAG")


@app.get("/")
async def root():
    return {"status": "ok", "message": "Inetum RAG - la API está inicializada."}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
