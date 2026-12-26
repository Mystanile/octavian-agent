"""python3 test_desk.py: only plain looking goes through without Myst."""
import desk
r = lambda *calls: {'payload': {'approvals': [{'tool': t, 'args': a} for t, a in calls]}}
assert desk.only_reads(r(('browser', {'command': 'navigate', 'url': 'https://a.b'})))
assert desk.only_reads(r(('browser', {'command': 'scroll'}), ('computer', {'command': 'screenshot'})))
for bad in (r(('browser', {'command': 'click'})), r(('browser', {'command': 'navigate'}), ('browser', {'command': 'input'})), r(('terminal', {'command': 'run', 'shell_command': 'ls'})), r(('terminal', {'command': 'screenshot'})), r(('browser', {'command': 'refresh'})), r(('browser', {})), r(('browser', None)), r(), {}): assert not desk.only_reads(bad), bad
print('desk ok')
