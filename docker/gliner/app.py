"""One CPU model, one worker, serialized native inference."""
from contextlib import asynccontextmanager
import logging
import os
import threading

from fastapi import FastAPI, HTTPException
from gliner2 import AutoExtractor
from huggingface_hub import snapshot_download
import torch

from adapter import format_response, translate

MODEL = 'fastino/GLiNER2.5-Decide'
REVISION = '9d1bfb848cd16d93ee56ccbc59cd92bf0f284d90'
lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    logging.warning('Loading %s at %s on CPU; cache=%s', MODEL, REVISION, os.environ['HF_HOME'])
    path = snapshot_download(MODEL, revision=REVISION)
    app.state.model = AutoExtractor.from_pretrained(path).to('cpu').eval()
    state, tasks = translate({'state': 'A payment was charged twice.', 'questions': {
        'decision': {'type': 'choice', 'instructions': 'Which team?',
                     'criteria': {'billing': 'Payments', 'technical': 'Software errors'}}}}, MODEL)
    with torch.inference_mode():
        format_response(app.state.model.classify_text(state, tasks, include_confidence=True), tasks, MODEL)
    logging.warning('Ready: %s; device=%s', MODEL, next(app.state.model.parameters()).device)
    yield
    del app.state.model


app = FastAPI(lifespan=lifespan)


@app.get('/health')
def health():
    return {'ready': True, 'model': MODEL, 'device': 'cpu', 'revision': REVISION}


@app.post('/v1/systemone')
def decide(data: dict):
    try:
        state, tasks = translate(data, MODEL)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with lock, torch.inference_mode():
        native = app.state.model.classify_text(state, tasks, include_confidence=True)
    return format_response(native, tasks, MODEL)
