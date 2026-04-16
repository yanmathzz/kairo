from flask import (Flask, render_template, request, redirect,
                   url_for, flash, jsonify, abort)
from datetime import datetime, date
import os

from config import Config
from models import db, Task, Project, Tag, task_tags

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()


# ── Helpers ────────────────────────────────────────────────────

def global_stats():
    total       = Task.query.count()
    todo        = Task.query.filter_by(status='todo').count()
    in_progress = Task.query.filter_by(status='in_progress').count()
    done        = Task.query.filter_by(status='done').count()
    overdue     = Task.query.filter(
        Task.due_date < date.today(),
        Task.status != 'done'
    ).count()
    progress    = round(done / total * 100) if total else 0
    recent      = Task.query.order_by(Task.updated_at.desc()).limit(8).all()
    return dict(total=total, todo=todo, in_progress=in_progress,
                done=done, overdue=overdue, progress=progress, recent=recent)


def build_task_query(project_id=None):
    status   = request.args.get('status', '')
    priority = request.args.get('priority', '')
    tag_id   = request.args.get('tag', type=int)
    sort     = request.args.get('sort', 'newest')
    search   = request.args.get('search', '').strip()
    view     = request.args.get('view', 'grid')

    q = Task.query
    if project_id:
        q = q.filter_by(project_id=project_id)
    if status:
        q = q.filter_by(status=status)
    if priority:
        q = q.filter_by(priority=priority)
    if tag_id:
        q = q.filter(Task.tags.any(Tag.id == tag_id))
    if search:
        q = q.filter(Task.title.ilike(f'%{search}%'))

    prio_order = {'urgent': 0, 'high': 1, 'medium': 2, 'low': 3}

    if sort == 'newest':
        tasks = q.order_by(Task.created_at.desc()).all()
    elif sort == 'oldest':
        tasks = q.order_by(Task.created_at.asc()).all()
    elif sort == 'due_date':
        tasks = q.order_by(Task.due_date.asc().nullslast()).all()
    elif sort == 'priority':
        tasks = sorted(q.all(), key=lambda t: prio_order.get(t.priority, 99))
    else:
        tasks = q.order_by(Task.created_at.desc()).all()

    return tasks, dict(
        current_status=status, current_priority=priority,
        current_tag=tag_id, current_sort=sort,
        search=search, view=view,
    )


def parse_subtasks(form):
    texts  = request.form.getlist('subtask_text')
    states = request.form.getlist('subtask_done')
    items  = []
    for i, text in enumerate(texts):
        text = text.strip()
        if text:
            items.append({'text': text, 'done': str(i) in states})
    return items


def parse_tags(form_value):
    """Parse comma-separated tag names, create if missing."""
    names = [t.strip() for t in form_value.split(',') if t.strip()]
    tags  = []
    for name in names:
        tag = Tag.query.filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)
        tags.append(tag)
    return tags


# ── Context processor ──────────────────────────────────────────
@app.context_processor
def inject_globals():
    return dict(
        projects=Project.query.order_by(Project.name).all(),
        all_tags=Tag.query.order_by(Tag.name).all(),
        today=date.today(),
    )


# ── Dashboard ──────────────────────────────────────────────────
@app.route('/')
def index():
    tasks, filters = build_task_query()
    stats = global_stats()
    return render_template('index.html', tasks=tasks, stats=stats, **filters)


# ── Projects ───────────────────────────────────────────────────
@app.route('/projects/new', methods=['GET', 'POST'])
def new_project():
    if request.method == 'POST':
        name  = request.form.get('name', '').strip()
        emoji = request.form.get('emoji', '📁').strip() or '📁'
        color = request.form.get('color', '#6366f1').strip()
        desc  = request.form.get('description', '').strip()

        if not name:
            flash('O nome do projeto é obrigatório.', 'error')
            return render_template('project_form.html', mode='new', form=request.form)

        project = Project(name=name, emoji=emoji, color=color, description=desc)
        db.session.add(project)
        db.session.commit()
        flash(f'Projeto "{project.name}" criado!', 'success')
        return redirect(url_for('project_detail', project_id=project.id))

    return render_template('project_form.html', mode='new', form={})


@app.route('/projects/<int:project_id>')
def project_detail(project_id):
    project = Project.query.get_or_404(project_id)
    tasks, filters = build_task_query(project_id=project_id)
    return render_template('project_detail.html', project=project,
                           tasks=tasks, **filters)


@app.route('/projects/<int:project_id>/edit', methods=['GET', 'POST'])
def edit_project(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == 'POST':
        name  = request.form.get('name', '').strip()
        if not name:
            flash('O nome é obrigatório.', 'error')
            return render_template('project_form.html', mode='edit',
                                   project=project, form=request.form)
        project.name        = name
        project.emoji       = request.form.get('emoji', '📁').strip() or '📁'
        project.color       = request.form.get('color', '#6366f1').strip()
        project.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('Projeto atualizado.', 'success')
        return redirect(url_for('project_detail', project_id=project.id))

    return render_template('project_form.html', mode='edit', project=project,
                           form=dict(name=project.name, emoji=project.emoji,
                                     color=project.color, description=project.description))


@app.route('/projects/<int:project_id>/delete', methods=['POST'])
def delete_project(project_id):
    project = Project.query.get_or_404(project_id)
    name = project.name
    db.session.delete(project)
    db.session.commit()
    flash(f'Projeto "{name}" excluído.', 'info')
    return redirect(url_for('index'))


# ── Tasks ──────────────────────────────────────────────────────
@app.route('/tasks/new', methods=['GET', 'POST'])
def new_task():
    project_id = request.args.get('project_id', type=int)

    if request.method == 'POST':
        title      = request.form.get('title', '').strip()
        desc       = request.form.get('description', '').strip()
        priority   = request.form.get('priority', 'medium')
        status     = request.form.get('status', 'todo')
        pid        = request.form.get('project_id', type=int)
        due_raw    = request.form.get('due_date', '').strip()
        tags_raw   = request.form.get('tags', '').strip()

        if not title:
            flash('O título é obrigatório.', 'error')
            return render_template('task_form.html', mode='new',
                                   form=request.form, project_id=project_id)

        due = datetime.strptime(due_raw, '%Y-%m-%d').date() if due_raw else None

        task = Task(
            title=title, description=desc,
            priority=priority, status=status,
            project_id=pid or None, due_date=due,
        )
        task.subtasks = parse_subtasks(request.form)
        task.tags     = parse_tags(tags_raw)

        db.session.add(task)
        db.session.commit()
        flash(f'Tarefa "{task.title}" criada!', 'success')

        return redirect(url_for('project_detail', project_id=pid) if pid else url_for('index'))

    return render_template('task_form.html', mode='new', form={},
                           project_id=project_id)


@app.route('/tasks/<int:task_id>')
def task_detail(task_id):
    task = Task.query.get_or_404(task_id)
    return render_template('task_detail.html', task=task)


@app.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)

    if request.method == 'POST':
        title   = request.form.get('title', '').strip()
        if not title:
            flash('O título é obrigatório.', 'error')
            return render_template('task_form.html', mode='edit',
                                   task=task, form=request.form)

        due_raw = request.form.get('due_date', '').strip()
        due     = datetime.strptime(due_raw, '%Y-%m-%d').date() if due_raw else None

        task.title       = title
        task.description = request.form.get('description', '').strip()
        task.priority    = request.form.get('priority', 'medium')
        task.status      = request.form.get('status', 'todo')
        task.project_id  = request.form.get('project_id', type=int) or None
        task.due_date    = due
        task.updated_at  = datetime.utcnow()
        task.subtasks    = parse_subtasks(request.form)
        task.tags        = parse_tags(request.form.get('tags', ''))

        db.session.commit()
        flash('Tarefa atualizada.', 'success')
        return redirect(url_for('task_detail', task_id=task.id))

    tag_names = ', '.join(t.name for t in task.tags)
    due_str   = task.due_date.strftime('%Y-%m-%d') if task.due_date else ''
    return render_template('task_form.html', mode='edit', task=task,
                           form=dict(title=task.title, description=task.description,
                                     priority=task.priority, status=task.status,
                                     project_id=task.project_id,
                                     due_date=due_str, tags=tag_names))


@app.route('/tasks/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    task  = Task.query.get_or_404(task_id)
    pid   = task.project_id
    title = task.title
    db.session.delete(task)
    db.session.commit()
    flash(f'Tarefa "{title}" excluída.', 'info')
    return redirect(url_for('project_detail', project_id=pid) if pid else url_for('index'))


# ── API endpoints ──────────────────────────────────────────────
@app.route('/tasks/<int:task_id>/status', methods=['POST'])
def update_status(task_id):
    task   = Task.query.get_or_404(task_id)
    data   = request.get_json(silent=True) or {}
    status = data.get('status', '')
    if status not in ('todo', 'in_progress', 'done'):
        return jsonify({'error': 'Status inválido'}), 400
    task.status     = status
    task.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'ok': True, 'status': task.status})


@app.route('/tasks/<int:task_id>/subtask', methods=['POST'])
def toggle_subtask(task_id):
    task  = Task.query.get_or_404(task_id)
    data  = request.get_json(silent=True) or {}
    index = data.get('index')
    subs  = task.subtasks
    if index is None or index < 0 or index >= len(subs):
        return jsonify({'error': 'Índice inválido'}), 400
    subs[index]['done'] = not subs[index]['done']
    task.subtasks    = subs
    task.updated_at  = datetime.utcnow()
    db.session.commit()
    prog = task.subtask_progress
    return jsonify({'ok': True, 'done': subs[index]['done'],
                    'progress': prog})


# ── Template filters ───────────────────────────────────────────
@app.template_filter('status_label')
def status_label(v):
    return {'todo': 'A fazer', 'in_progress': 'Em progresso', 'done': 'Concluída'}.get(v, v)

@app.template_filter('priority_label')
def priority_label(v):
    return {'low': 'Baixa', 'medium': 'Média', 'high': 'Alta', 'urgent': 'Urgente'}.get(v, v)

@app.template_filter('format_date')
def format_date(v):
    if not v:
        return ''
    return v.strftime('%d/%m/%Y às %H:%M') if hasattr(v, 'hour') else v.strftime('%d/%m/%Y')

@app.template_filter('due_label')
def due_label(v):
    if not v:
        return ''
    delta = (v - date.today()).days
    if delta < 0:
        return f'Atrasada {abs(delta)}d'
    if delta == 0:
        return 'Vence hoje'
    if delta == 1:
        return 'Vence amanhã'
    return v.strftime('%d/%m')


if __name__ == '__main__':
    app.run(debug=True, port=5001)
