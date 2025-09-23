import json
from pathlib import Path
from typing import Any, Dict, List


class LearningDatabase:
    def __init__(self, path: str = 'learning_db.json'):
        self.path = Path(path)
        if not self.path.exists():
            self._write({'patterns': []})

    def _read(self) -> Dict[str, Any]:
        try:
            with self.path.open('r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {'patterns': []}

    def _write(self, data: Dict[str, Any]) -> None:
        with self.path.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    def add_pattern(self, pattern: Dict[str, Any]) -> None:
        data = self._read()
        data.setdefault('patterns', []).append(pattern)
        self._write(data)

    def find_patterns(self, query: str) -> List[Dict[str, Any]]:
        data = self._read()
        q = query.lower()
        return [p for p in data.get('patterns', []) if q in json.dumps(p).lower()]
