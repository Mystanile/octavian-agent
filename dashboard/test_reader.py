"""python3 test_reader.py"""
import reader as r
for bad in ('A tool \u2014 mine.', 'I am passionate about code.', "It's not just an app, it's a movement.", 'We shipped it, highlighting our growth.', 'Studies show it helps.', 'That work connects directly to yours.', 'word ' * 45 + '.'): assert r.slop(bad), bad
for good in ('My bike light died in November, so I built one that warns me first.', 'However, I would be happy to talk whenever works for you.', 'I made it for myself. It has been right every time since.', 'Lunch is not just for you.'): assert not r.slop(good), (good, r.slop(good))
assert r.invented('I found 9174 errors with Ann.', 'He met Ann. 9,174 errors') == []
assert r.invented('I found 12 errors with Bob.', '9,174 errors') == ['12', 'Bob']
text = 'I am thrilled to say the plan costs $40 on May 3. See https://a.b/c.'
good = 'The plan costs $40 on May 3. See https://a.b/c.'
assert r.reread(text, lambda p: good) == good
said = []; assert r.reread(text, lambda p: (said.append(p), 'The plan costs $45. See https://a.b/c.')[1]) == text and len(said) == 2 and 'lost or changed' in said[1], 'a changed fact is never used'
assert r.reread(text, lambda p: 'Ann says the plan costs $40 on May 3, says Bob. See https://a.b/c.') == text, 'nor a made-up name'
print('reader ok')
