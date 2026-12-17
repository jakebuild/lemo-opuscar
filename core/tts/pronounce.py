"""How the English voice says abbreviations (used by tts.py; owner, 2026-12-12 for AI, GPU, CPU, CEO; 2026-12-17 for all of them).

espeak-ng stresses every letter of an abbreviation (FSD = ˌɛfˌɛsdˈiː) and Kokoro then reads it spelled out with breaks; written F.S.D.
it even stops after each letter. Here an abbreviation is said as one word, with one light and one full stress: ˌɛfɛsdˈiː.
 - automatic: 2-5 capitals the engine itself reads as letters (FSD, EVs, TSMC), and everything written with dots (F.S.D.)
 - pronounce.json: the ones it gets wrong (ASML) and words with a sound of their own (NHTSA); add to it there
 - capitals read as a word and not in the list are returned in `unsure`, so tts.py can report them
Try one: python core/tts/pronounce.py "Musk says FSD is safer than NHTSA thinks."
"""
import json, os, re
LETTER = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', ('eɪ biː siː diː iː ɛf dʒiː eɪtʃ aɪ dʒeɪ keɪ ɛl ɛm ɛn oʊ piː kjuː ɑːɹ ɛs tiː juː viː dʌbəljuː ɛks waɪ ziː').split()))
BOOK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pronounce.json'), encoding='utf-8'))
DOTTED = re.compile(r"(?<![A-Za-z.])((?:[A-Z]\.){1,5}[A-Z])\.?((?:'?s)?)(?![A-Za-z])")
CAPS = re.compile(r"(?<![A-Z'’])([A-Z]{2,5})((?:['’]?s)?)(?![A-Za-z])")
# a full stop after a dotted abbreviation ends the sentence only before one of these (or at the end of the text)
HYPHENS = re.compile(r"(?<![A-Za-z0-9-])(?:[A-Z]-){1,5}[A-Z](?=(?:['’]?s)?(?![A-Za-z0-9-]))")      # T-S-M-C
STARTER = re.compile(r"\s+(?:The|A|An|It|Its|But|And|So|Then|In|On|At|By|For|That|This|These|Those|He|She|They|We|You|I|His|Her|Their|Our|Now|One|No|Not|If|When|What|Why|How|Who|Today|Here|There|With|Two|Three)\b")
STRESS = re.compile('[ˈˌ]')
# stand-ins the engine always spells, so the sentence around keeps its sound ("the" before a vowel or not)
STAND_IN = [(w, re.compile('[ˈˌ]?'.join(['', *ph]))) for w, ph in (('FBI', 'ɛfbiːaɪ'), ('BBC', 'biːbiːsiː'))]
VOWEL = re.compile('[aeiouɑɔəɛɪʊʌæɐ]')


def letters(word):
    """FSD -> ˌɛfɛsdˈiː. Measured with Whisper on 20 sentences (2026-12-17): with every letter but the last unstressed, "FSD" at the
    start was heard "if SD", "an EV" "and even"; light first and full last was heard right and still runs together."""
    def stress(i, sound):
        light = word in BOOK['light']                     # AI, GPU, CPU, CEO: the owner's choice by ear, only the last letter, lightly
        mark = ('ˌ' if light else 'ˈ') if i == len(word) - 1 else 'ˌ' if not light and (i == 0 or len(word) > 3) else ''
        at = 0 if sound == 'juː' else VOWEL.search(sound).start()
        return sound[:at] + mark + sound[at:]
    return ''.join(stress(i, LETTER[c]) for i, c in enumerate(word))


def phonemes(text, phonemize):
    """(phonemes of an English line, or None when nothing changed; capitals read as a word that the book does not know)"""
    plain, unsure, put = phonemize(text), [], []

    def stand_in(sound):
        i = 0 if VOWEL.match(STRESS.sub('', sound)) else 1
        put.append((i, sound))
        return STAND_IN[i][0]

    def dotted(m):
        rest = m.string[m.end():]
        written = m.group(0)
        end = written.endswith('.') and not rest.startswith('.') and (not rest.strip(' "”’)') or STARTER.match(rest))
        return m.group(1).replace('.', '') + m.group(2) + ('.' if end else '')

    def caps(m):
        word, tail = m.groups()
        if word in BOOK['word'] or word + tail in BOOK['say']:
            return m.group(0)
        spelled = ''.join(LETTER[c] for c in word)
        if word in BOOK['spell'] or word in was_dotted or spelled in STRESS.sub('', phonemize(f'the {word} is on')).replace('ɹɹ', 'ɹ'):
            before, after = m.string[:m.start()][-1:].isalpha(), m.string[m.end():][:1].isdigit()     # ChatGPT, HW4
            plural = '' if not tail else {'S': 'ɪz', 'X': 'ɪz', 'H': 'ɪz', 'F': 's'}.get(word[-1], 'z')
            return ' ' * before + stand_in(letters(word) + plural) + ' ' * after
        if not m.string[:m.start()][-1:].isalpha():
            unsure.append(word)
        return m.group(0)

    text = HYPHENS.sub(lambda m: '.'.join(m.group(0).split('-')) + ('.' if m.string[m.end():][:1] == '.' else ''), text)
    was_dotted = {m.group(1).replace('.', '') for m in DOTTED.finditer(text)}
    t = DOTTED.sub(dotted, text)
    said = {w: s for w, s in BOOK['say'].items() if re.search(rf'(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])', t)}
    for w, s in said.items():
        if not s.startswith('/'):
            t = re.sub(rf'(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])', s, t)
    words = [w for w, s in said.items() if s.startswith('/')]
    both = re.compile('|'.join([rf'(?<![A-Za-z])(?:{"|".join(map(re.escape, sorted(words, key=len, reverse=True)))})(?![A-Za-z])'] * bool(words) + [CAPS.pattern]))
    t = both.sub(lambda m: stand_in(said[m.group(0)].strip('/')) if m.group(0) in words else caps(CAPS.match(m.string, m.start())), t)
    out = phonemize(t)
    at = 0
    for i, sound in put:
        m = STAND_IN[i][1].search(out, at)
        if not m:                                              # never seen; better the engine's own reading than a wrong word
            return None, unsure
        out = out[:m.start()] + sound + out[m.end():]
        at = m.start() + len(sound)
    return (out if out != plain else None), unsure


if __name__ == '__main__':
    import sys
    from kokoro_onnx.tokenizer import Tokenizer
    tok = Tokenizer()
    for line in sys.argv[1:]:
        ph, unsure = phonemes(line, lambda s: tok.phonemize(s, 'en-us'))
        print(ph or tok.phonemize(line, 'en-us'), *(['  read as a word:', *unsure] if unsure else []))
