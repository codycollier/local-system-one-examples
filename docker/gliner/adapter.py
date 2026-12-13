"""Pure translation between choice questions and native GLiNER classification."""
import math


def translate(data, model_name):
    if not isinstance(data, dict) or data.get('model', model_name) != model_name:
        raise ValueError('unknown model')
    state = data.get('state')
    questions = data.get('questions')
    if not isinstance(state, str) or not state.strip():
        raise ValueError('state must be a nonempty string')
    if not isinstance(questions, dict) or not questions or len(questions) > 32:
        raise ValueError('questions must contain 1 to 32 named questions')
    tasks = {}
    for name, question in questions.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(question, dict):
            raise ValueError('questions must be named objects')
        if question.get('type') != 'choice':
            raise ValueError('GLiNER adapter supports only choice questions')
        instructions = question.get('instructions')
        labels = question.get('criteria')
        if not isinstance(instructions, str) or not instructions.strip():
            raise ValueError('instructions must be a nonempty string')
        if not isinstance(labels, dict) or not 2 <= len(labels) <= 255 or any(
            not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
            for k, v in labels.items()
        ):
            raise ValueError('criteria must contain 2 to 255 described choices')
        tasks[name] = {'labels': labels.copy(), 'prompt': instructions, 'multi_label': False}
    return state, tasks


def format_response(native, tasks, model_name):
    if not isinstance(native, dict):
        raise ValueError('native classifier response must be an object')
    answers = {}
    for name, task in tasks.items():
        item = native.get(name)
        label = item.get('label') if isinstance(item, dict) else None
        if not isinstance(label, str) or label not in task['labels']:
            raise ValueError('native classifier returned an unknown or missing label')
        confidence = item.get('confidence')
        if (isinstance(confidence, bool) or not isinstance(confidence, (float, int))
                or not math.isfinite(confidence) or not 0 <= confidence <= 1):
            raise ValueError('native classifier returned invalid confidence')
        answers[name] = {'type': 'choice', 'choice': label, 'confidence': confidence}
    return {'model': model_name, 'answers': answers}
