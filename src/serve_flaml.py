import joblib
import pandas as pd
from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()
model = joblib.load('models/model_flaml.pkl')

@app.post('/invocations')
async def invocations(request: Request):
    data = await request.json()
    if 'dataframe_records' in data:
        df = pd.DataFrame(data['dataframe_records'])
    else:
        df = pd.DataFrame(data)
    
    preds = model.predict(df)
    return {'predictions': preds.tolist()}

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8101)
