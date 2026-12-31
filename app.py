from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .graph import Local,online,analyze,check
from .qa import ask,catalog,ROOT
import os,json,requests
app=FastAPI(title='深见 SeekGraph')
db=online() if os.getenv('GRAPH_ENGINE')=='tugraph' else Local()
counts=check(db)
@app.get('/api/data')
def data():
    return dict(engine=db.name,counts=counts,companies=list(catalog.values()))
@app.get('/api/path')
def path(a:str,b:str):return analyze(db,a,b)
class Question(BaseModel):
    q:str=Field(min_length=1,max_length=220)
    generate:bool=True
    codes:list[str]=Field(default_factory=list,max_length=50)
@app.post('/api/ask')
def chat(item:Question):
    return ask(db,item.q,{'codes':[k for k in item.codes if k in catalog]},generate=item.generate)
app.mount('/',StaticFiles(directory=ROOT/'frontend/dist',html=True),name='site')
