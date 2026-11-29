"""Файловий адаптер: UTF-8 JSON і атомарна заміна файлу."""
import json
import os
import tempfile
from pathlib import Path

class JsonStorage:
    def __init__(self, path):
        self.path = Path(path)

    def read(self):
        try:
            return json.loads(self.path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {'schema_version': 1, 'states': {}}
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise ValueError("Файл сховища пошкоджений або має неправильний формат.") from exc

    def write(self, data):
        content = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                    dir=self.path.parent, prefix='.state-', delete=False) as stream:
                temporary = stream.name
                stream.write(content + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
