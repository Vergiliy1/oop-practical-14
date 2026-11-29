"""Відновлення поведінки, цілісність ID та змінні адаптери."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from cli.chars import CharactersMode
from cli.text import TextMode
from data.repository import Repository
from infra.display import MemoryDisplayer
from infra.json_storage import JsonStorage

class ScriptIO:
    def __init__(self, *answers):
        self.answers = iter(answers)
    def ask(self, prompt):
        return next(self.answers)

class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'states.json'
        self.repository = Repository(JsonStorage(self.path))

    def make_game(self):
        mode = CharactersMode(ScriptIO('warrior', 'Остап', 'mage', 'Мирослав',
            'Меч', '5', '2', 'Запасний щит', '0', '4', 'Льодяний удар', '8', '10'),
            self.repository, MemoryDisplayer())
        for line in ('create char', 'create char', 'create item', 'create item',
                     'create ability --id 10', 'add item 5 1', 'add item 5 3',
                     'add ability 10 3', 'act attack 1 3', 'act ability 3 1 --id 4',
                     'act defend 1'):
            mode.commands.execute(line)
        return mode

    def test_game_roundtrip_preserves_identity_turn_and_next_action(self):
        mode = self.make_game()
        snapshot = mode._snapshot()
        mode.commands.execute('save бій')
        restored = CharactersMode(ScriptIO(), self.repository, MemoryDisplayer())
        restored.commands.execute('load бій')
        self.assertEqual(restored._snapshot(), snapshot)
        warrior, mage = restored.characters.resolve('1'), restored.characters.resolve('3')
        self.assertIs(restored.game.current_character, mage)
        self.assertEqual(mage.mana, 20)
        self.assertTrue(warrior.to_model().is_defending)
        self.assertIs(warrior.items[0], mage.items[0])
        self.assertIs(warrior.items[0], restored.items.resolve('5'))
        self.assertIs(mage.abilities[-1], restored.abilities.resolve('10'))
        self.assertEqual(restored.items.resolve('6').name, 'Запасний щит')
        self.assertEqual(restored.commands.execute('act attack 3 1'),
                         mode.commands.execute('act attack 3 1'))
        self.assertEqual(restored._snapshot(), mode._snapshot())
        self.assertFalse(warrior.to_model().is_defending)
        self.assertEqual(warrior.health, 85)
        model = warrior.to_model()
        model.health = 0
        self.assertTrue(warrior.is_alive())
        restored.io = ScriptIO('Новий предмет', '1', '0')
        self.assertIn('[11]', restored.commands.execute('create item'))

    def test_text_roundtrip_restores_tree_ids_and_navigation(self):
        mode = TextMode(ScriptIO('Розділ', '1', 'Текст українською',
            'Посилання', 'https://example.org', 'assets/python.svg', 'Python'),
            self.repository, MemoryDisplayer())
        for line in ('add container heading', 'cd --id 2', 'add leaf paragraph',
                     'add leaf link', 'add leaf image', 'rm --id 4 --yes', 'save документ'):
            mode.commands.execute(line)
        before = mode._snapshot()
        output = mode.commands.execute('print --whole --id')
        restored = TextMode(ScriptIO(), self.repository, MemoryDisplayer())
        restored.commands.execute('load документ')
        self.assertEqual(restored._snapshot(), before)
        self.assertEqual(restored.commands.execute('pwd'), '/Розділ')
        self.assertEqual(restored.commands.execute('print --whole --id'), output)
        self.assertIs(restored.current.parent, restored.builder.document)
        self.assertTrue(all(x.parent is restored.current for x in restored.current.elements))
        restored.io = ScriptIO('Новий абзац')
        self.assertIn('[6]', restored.commands.execute('add leaf paragraph'))
        restored.commands.execute('up')
        self.assertEqual(restored.commands.execute('pwd'), '/')


if __name__ == '__main__':
    unittest.main()
