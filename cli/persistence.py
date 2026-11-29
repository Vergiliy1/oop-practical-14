"""Спільні команди збереження і вибору адаптерів для двох режимів."""
from data.repository import Repository
from infra.display import ConsoleDisplayer, FileDisplayer
from infra.json_storage import JsonStorage
from .core import require_count


class PersistenceCommands:
    def _init_persistence(self, section, repository, displayer):
        self._section = section
        self.repository = repository if repository is not None else Repository(JsonStorage('saves/states.json'))
        self.displayer = displayer if displayer is not None else ConsoleDisplayer()
        for name, handler, usage in (
            ('save', self.save, 'save <назва> — зберегти стан у JSON'),
            ('load', self.load, 'load <назва> — відновити збережений стан'),
            ('saves', self.saves, 'saves — список збережень поточного режиму'),
            ('storage', self.storage, 'storage <файл.json> — змінити сховище'),
            ('output', self.output, 'output console|file <шлях> — змінити спосіб виведення'),
            ('show', self.show, 'show — вивести весь стан через обраний адаптер'),
        ):
            self.commands.register(name, handler, usage)
        self._set_displayer(self.displayer)

    def set_repository(self, repository):
        self.repository = repository

    def set_displayer(self, displayer):
        self.displayer = displayer
        self._set_displayer(displayer)

    def save(self, tokens):
        require_count(tokens, 1)
        self.repository.save(self._section, tokens[0], self._snapshot())
        return f'Стан «{tokens[0]}» збережено.'

    def load(self, tokens):
        require_count(tokens, 1)
        self._restore(self.repository.load(self._section, tokens[0]))
        return f'Стан «{tokens[0]}» відновлено.'

    def saves(self, tokens):
        require_count(tokens, 0)
        return '\n'.join(self.repository.names(self._section)) or 'Збережень немає.'

    def storage(self, tokens):
        require_count(tokens, 1)
        candidate = Repository(JsonStorage(tokens[0]))
        candidate.names(self._section)
        self.set_repository(candidate)
        return 'Сховище змінено.'

    def output(self, tokens):
        require_count(tokens, 1, 2)
        if tokens == ['console']:
            adapter = ConsoleDisplayer()
        elif len(tokens) == 2 and tokens[0] == 'file':
            adapter = FileDisplayer(tokens[1])
        else:
            raise ValueError('Формат: output console або output file <шлях>.')
        self.set_displayer(adapter)
        return 'Спосіб виведення змінено. Виконайте show.'

    def show(self, tokens):
        require_count(tokens, 0)
        self._facade().display()
        return 'Виведення завершено.'
