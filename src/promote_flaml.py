import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri('http://127.0.0.1:5000')
c = MlflowClient()
v = max(int(m.version) for m in c.search_model_versions("name='fraude-flaml'"))
c.set_registered_model_alias('fraude-flaml', 'production', str(v))
print('version', v, 'promue')
