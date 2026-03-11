from flask_login import UserMixin
from datetime import datetime
import json


class User(UserMixin):
    def __init__(self, id, username, password, role):
        self.id = id
        self.username = username
        self.password = password
        self.role = role


class TestCase:
    def __init__(self, case_id, name, module, steps, defect_count, requirement_id,
                 last_executed, execution_frequency, change_recently=False):
        self.case_id = case_id
        self.name = name
        self.module = module
        self.steps = steps
        self.defect_count = defect_count
        self.requirement_id = requirement_id
        self.last_executed = last_executed
        self.execution_frequency = execution_frequency
        self.change_recently = change_recently


class PriorityConfig:
    def __init__(self, weights=None):
        self.weights = weights or {
            'business_impact': 0.4,
            'defect_history': 0.3,
            'requirement_change': 0.2,
            'execution_frequency': 0.1
        }

    def to_dict(self):
        return self.weights

    @classmethod
    def from_dict(cls, data):
        return cls(weights=data)


class PriorityResult:
    def __init__(self, test_case, score, priority):
        self.test_case = test_case
        self.score = score
        self.priority = priority

    def to_dict(self):
        return {
            'case_id': self.test_case.case_id,
            'name': self.test_case.name,
            'module': self.test_case.module,
            'score': round(self.score, 3),
            'priority': self.priority,
            'defect_count': self.test_case.defect_count
        }