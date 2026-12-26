"""Semantic boundary checks. No window, microphone or system input."""
import unittest
from next_intent import Action, read, paired_motion


class TestIntent(unittest.TestCase):
    def test_explicit(self):
        for text, op in (
            ('Давай откроем', None), ('Создай мне новую вкладку', 'new'),
            ('Открой пожалуйста ещё одну вкладку', 'new'),
            ('Вернись на предыдущую вкладку', 'previous'),
            ('Перейди на предыдущую вкладку', 'previous'),
            ('Пожалуйста прокрути страницу вниз', 'down'),
            ('Полистай документ вверх', 'up'),
            ('Чуточку ниже', 'nudge-down'),
        ):
            self.assertEqual(read(text).steps, (Action(op),) if op else (), text)

    def test_no_permission(self):
        for text in ('не открывай вкладку', 'не открой новую вкладку', 'открой',
                     'открой вкладку отчёт', 'закрой вкладку', 'новая вкладка',
                     'открой прошлую или новую вкладку', 'если можешь открой вкладку',
                     'напиши слово стоп и открой вкладку', 'открой вкладку нет',
                     'открой новую вкладку и не листай вниз',
                     'покажи предыдущую фотографию', 'скажи листай вниз'):
            self.assertFalse(read(text).steps, text)

    def test_revision(self):
        self.assertEqual(read('включи свет нет музыку').steps, (Action('on','музыку'),))
        self.assertEqual(read('открой вкладку нет листай вниз').steps, (Action('down'),))
        sent = (Action('new'),)
        self.assertEqual(read('открой вкладку нет листай вниз', sent).steps, sent+(Action('down'),))
        self.assertEqual(read('открой вкладку нет листай вниз стоп', (Action('down'),)).steps,
                         (Action('down'), Action('stop')))
        self.assertEqual(read('листай вниз стоп немного выше', (Action('down'),Action('stop'))).steps,
                         (Action('down'),Action('stop'),Action('nudge-up')))

    def test_paired_verb(self):
        self.assertEqual(paired_motion('листы вниз','листая вниз'),'листая вниз')
        for a,b in (('листы вверх','листая вниз'), ('не вниз','листай вниз'),
                    ('листы вниз','не листай вниз'), ('слова вниз','листай вниз'),
                    ('листы вниз','листы вниз'), ('лист вниз','листай вниз')):
            self.assertEqual(paired_motion(a,b),a)


if __name__ == '__main__':
    unittest.main()
