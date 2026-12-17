"""python core/tts/test_pronounce.py (needs the voice tier, not the model)"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pronounce
import espeakng_loader
short = os.path.expanduser('~/.cache/lemo-opuscar/espeak-ng-data')
if len(os.path.realpath(espeakng_loader.get_data_path()).encode()) >= 160:
    espeakng_loader.get_data_path = lambda: short
from kokoro_onnx.tokenizer import Tokenizer
TOK = Tokenizer()


def say(text):
    return pronounce.phonemes(text, lambda t: TOK.phonemize(t, 'en-us'))


class Pronounce(unittest.TestCase):
    def test_the_four_the_owner_chose_first(self):
        self.assertEqual([pronounce.letters(w) for w in ('AI', 'GPU', 'CPU', 'CEO')], ['eɪˌaɪ', 'dʒiːpiːˌjuː', 'siːpiːˌjuː', 'siːiːˌoʊ'])
        self.assertEqual(say('xAI and OpenAI use GPUs.')[0], 'ˈɛks eɪˌaɪ ænd ˈoʊpən eɪˌaɪ jˈuːs dʒiːpiːˌjuːz.')

    def test_dots_or_not_it_is_the_same_word(self):
        self.assertEqual(say('A Tesla on F.S.D. in fog.'), say('A Tesla on FSD in fog.'))
        self.assertIn('ˌɛfɛsdˈiː ɪn', say('A Tesla on FSD in fog.')[0])

    def test_hyphens_too(self):
        self.assertEqual(say('Built by T-S-M-C. Then it ships.')[0], TOK.phonemize('Built by TSMC. Then it ships.', 'en-us'))
        self.assertEqual(say('This is the N-1 implant.'), (None, []))

    def test_a_sentence_still_ends(self):
        for text in ('He runs F.S.D. The car turns.', 'He runs F.S.D.. Then it turns.'):
            self.assertEqual(say(text)[0].count('.'), 2, text)
        self.assertTrue(say('He runs F.S.D.')[0].endswith('.'))

    def test_the_book(self):
        self.assertIn('nˈɪtsə', say('NHTSA wants answers.')[0])
        self.assertIn('ˌeɪˌɛsˌɛmˈɛl', say('Machines from ASML print it.')[0])

    def test_words_names_and_plain_lines_stay(self):
        for text in ('NASA landed in World War II.', 'Nothing to fix here.'):
            self.assertEqual(say(text), (None, []))

    def test_capitals_read_as_a_word_are_reported(self):
        self.assertEqual(say('This is NOT a drill.'), (None, ['NOT']))

    def test_every_sound_is_one_the_voice_knows(self):
        sounds = ''.join(pronounce.LETTER.values()) + ''.join(s.strip('/') for s in pronounce.BOOK['say'].values() if s[0] == '/')
        self.assertEqual(set(sounds) - set(TOK.vocab), set())


if __name__ == '__main__':
    unittest.main()
