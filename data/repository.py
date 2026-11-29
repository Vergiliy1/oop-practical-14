"""Репозиторій іменованих знімків; файлових операцій тут немає."""
from copy import deepcopy
from ports import IStateStorage

class Repository:
    def __init__(self, storage: IStateStorage):
        self.storage = storage

    def _read(self):
        data = self.storage.read()
        if (not isinstance(data, dict) or type(data.get('schema_version')) is not int
                or data['schema_version'] != 1 or not isinstance(data.get('states'), dict)
                or any(k not in {'chars', 'text'} or not isinstance(v, dict)
                       for k, v in data['states'].items())):
            raise ValueError("Непідтримувана структура або версія сховища.")
        return data

    def save(self, section, name, snapshot):
        if section not in {'chars', 'text'} or not isinstance(name, str) or not name.strip():
            raise ValueError("Потрібні правильний розділ і непорожня назва збереження.")
        data = self._read()
        data['states'].setdefault(section, {})[name] = deepcopy(snapshot)
        self.storage.write(data)

    def load(self, section, name):
        try:
            return deepcopy(self._read()['states'][section][name])
        except KeyError as exc:
            raise ValueError(f"Збереження «{name}» не знайдено.") from exc

    def names(self, section):
        return tuple(sorted(self._read()['states'].get(section, {})))
