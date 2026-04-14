from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date

db = SQLAlchemy()

# ── Association table: Task <-> Tag ───────────────────────────
task_tags = db.Table(
    'task_tags',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    db.Column('tag_id',  db.Integer, db.ForeignKey('tags.id',  ondelete='CASCADE'), primary_key=True),
)


class Project(db.Model):
    __tablename__ = 'projects'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), nullable=False)
    emoji       = db.Column(db.String(8), default='📁')
    color       = db.Column(db.String(7), default='#6366f1')   # hex
    description = db.Column(db.Text, default='')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    tasks = db.relationship('Task', backref='project', lazy='dynamic',
                            cascade='all, delete-orphan')

    @property
    def task_count(self):
        return self.tasks.count()

    @property
    def done_count(self):
        return self.tasks.filter_by(status='done').count()

    @property
    def progress(self):
        total = self.task_count
        return round(self.done_count / total * 100) if total else 0

    def __repr__(self):
        return f'<Project {self.id}: {self.name!r}>'


class Tag(db.Model):
    __tablename__ = 'tags'

    id    = db.Column(db.Integer, primary_key=True)
    name  = db.Column(db.String(50), nullable=False, unique=True)
    color = db.Column(db.String(7), default='#6366f1')

    def __repr__(self):
        return f'<Tag {self.name!r}>'


class Task(db.Model):
    __tablename__ = 'tasks'

    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    status      = db.Column(db.String(20), nullable=False, default='todo')
    priority    = db.Column(db.String(20), nullable=False, default='medium')
    due_date    = db.Column(db.Date, nullable=True)
    project_id  = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tags = db.relationship('Tag', secondary=task_tags, backref='tasks', lazy='subquery')

    # Subtasks stored as newline-separated strings (simple, no extra table)
    _subtasks_raw = db.Column('subtasks', db.Text, default='')

    @property
    def subtasks(self):
        """Return list of (text, done) tuples."""
        items = []
        for line in (self._subtasks_raw or '').splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith('[x] '):
                items.append({'text': line[4:], 'done': True})
            else:
                items.append({'text': line.lstrip('[ ] '), 'done': False})
        return items

    @subtasks.setter
    def subtasks(self, items):
        """Accept list of dicts with 'text' and 'done'."""
        lines = []
        for item in items:
            prefix = '[x] ' if item.get('done') else '[ ] '
            lines.append(prefix + item['text'].strip())
        self._subtasks_raw = '\n'.join(lines)

    @property
    def subtask_progress(self):
        subs = self.subtasks
        if not subs:
            return None
        done = sum(1 for s in subs if s['done'])
        return {'done': done, 'total': len(subs)}

    @property
    def is_overdue(self):
        return (
            self.due_date is not None
            and self.due_date < date.today()
            and self.status != 'done'
        )

    @property
    def is_due_today(self):
        return (
            self.due_date is not None
            and self.due_date == date.today()
            and self.status != 'done'
        )

    @property
    def is_done(self):
        return self.status == 'done'

    @property
    def status_class(self):
        return {
            'todo':        'status-todo',
            'in_progress': 'status-in-progress',
            'done':        'status-done',
        }.get(self.status, '')

    @property
    def priority_class(self):
        return {
            'low':    'priority-low',
            'medium': 'priority-medium',
            'high':   'priority-high',
            'urgent': 'priority-urgent',
        }.get(self.priority, '')

    def __repr__(self):
        return f'<Task {self.id}: {self.title!r} [{self.status}]>'
