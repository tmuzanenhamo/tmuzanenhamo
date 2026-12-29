"""python3 agent/test_ask.py: everything but the model, which a stand-in plays."""
import ask
from langchain_core.messages import AIMessage


class Pages:
    docs = [{'title': 'Horn', 'url': 'https://x/horn', 'text': '15 dB'}, {'title': 'Sonar', 'url': 'https://x/sonar', 'text': 'Teensy'}]
    def __call__(self, query):
        return [1, 0] if 'sonar' in query else [0]


class Model:
    def __init__(self, *turns):
        self.turns, self.seen, self.tools = list(turns), [], []
    def bind_tools(self, tools):
        self.tools.append(len(self.seen))
        return self
    def invoke(self, messages):
        self.seen.append(messages)
        return self.turns.pop(0)


def look(query, id='a'):
    return AIMessage('', tool_calls=[{'name': 'search_pages', 'args': {'query': query}, 'id': id}])


# Cites what it used, and only that; a number it made up names no page.
model = Model(look('horn'), look('sonar', 'b'), AIMessage('It has 15 dB gain [1]. Also [9].'))
text, pages = ask.answer('gain?', Pages(), model)
assert text == 'It has 15 dB gain. Also.' and pages == {'https://x/horn': 'Horn'}, (text, pages)
assert model.tools == [0, 1], 'the third turn must have no search tool'
assert '[2] Sonar' in model.seen[2][-1].content and '[1] Horn' in model.seen[2][-1].content

# The model's own way of citing counts too.
model = Model(look('sonar'), AIMessage('Both exist【1†L1-L4】【2†L1】 and more [1, 2].'))
text, pages = ask.answer('x', Pages(), model)
assert text == 'Both exist and more.' and len(pages) == 2, (text, pages)

# Wherever the question was typed.
def typed(title, box):
    return ask.asked_in({'title': title, 'body': f'### Your question\n\n{box}'})
assert typed('Ask: who is tawanda', 'who') == 'who is tawanda'
assert typed('Ask: ', 'What about AWS?') == 'What about AWS?' and typed('Ask: AWS', 'What about AWS?') == 'What about AWS?'
assert typed('Ask: my question', 'What about AWS?') == 'What about AWS?'
assert typed('Ask: AWS', 'Which services?') == 'AWS\nWhich services?'

# Many searches asked for at once are still held to the limit.
many = AIMessage('', tool_calls=[{'name': 'search_pages', 'args': {'query': 'horn'}, 'id': str(i)} for i in range(5)])
model = Model(many, AIMessage('Fine [1].'))
ask.answer('x', Pages(), model)
assert [m.content for m in model.seen[1][-5:]].count('No more searches.') == 3

# What a tricked model might write reaches the page as words.
bad = ask.harmless('@everyone see [me](https://evil.example) ![x](http://e/x.png) <img src=x> https://evil.example www.evil.example')
assert 'evil' not in bad and '<' not in bad and '@everyone' not in bad and '](' not in bad, bad
assert ask.harmless('C++ and 15 dB at 8.25 GHz.') == 'C++ and 15 dB at 8.25 GHz.'

# Limits, each beside the case just under it.
def asked(n, who='a', day='2026-01-02'):
    return [{'created_at': day + 'T01:00:00Z', 'user': {'login': who}}] * n
assert ask.spent(asked(2), 'a', '2026-01-02') is None and 'one person' in ask.spent(asked(3), 'a', '2026-01-02')
assert ask.spent(asked(3), 'b', '2026-01-02') is None and ask.spent(asked(3), 'a', '2026-01-03') is None
assert ask.spent(asked(24, 'c'), 'b', '2026-01-02') is None and 'today' in ask.spent(asked(25, 'c'), 'b', '2026-01-02')
print('ok')
