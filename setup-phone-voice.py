#!/usr/bin/env python3
"""Gives Octavian his own voice and ears on Discord: voice messages, and calls in a voice channel. Safe to run again.
It changes only the speech settings of his own Hermes profile, and keeps a backup of config.yaml. To undo it, put that backup back."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

PROFILE, HERE = Path(os.environ.get('OCTAVIAN_PROFILE', Path.home() / '.hermes/profiles/octavian')), Path(__file__).resolve().parent
if '--inside' not in sys.argv:
    backup = PROFILE / f"backups/config.yaml.before-phone-voice-{time.strftime('%Y%m%d-%H%M%S')}"
    backup.parent.mkdir(exist_ok=True); shutil.copy2(PROFILE / 'config.yaml', backup); print(f'Backup: {backup}')
    python = json.loads(next((Path.home() / '.hermes/installs').glob('*/facts.json')).read_text())['packages']['venv']['environment'] + '/bin/python'
    code = str(Path.home() / '.hermes/hermes-agent')
    sys.exit(subprocess.run([python, '-P', __file__, '--inside'], cwd=code, env={**os.environ, 'HERMES_HOME': str(PROFILE), 'PYTHONPATH': code, 'PYTHONDONTWRITEBYTECODE': '1'}).returncode)
from hermes_cli.config import load_config, save_config
c, run = load_config(), f"/usr/bin/python3 '{HERE / 'phone_voice.py'}'"
t, s = c.setdefault('tts', {}), c.setdefault('stt', {})
t['provider'] = s['provider'] = 'octavian'
t.setdefault('providers', {})['octavian'] = {'type': 'command', 'command': f'{run} speak {{input_path}} {{output_path}}', 'output_format': 'wav', 'timeout': 90, 'voice_compatible': True}
s['enabled'] = True; s.setdefault('providers', {})['octavian'] = {'type': 'command', 'command': f'{run} hear {{input_path}} {{output_path}}', 'format': 'txt', 'language': 'en', 'timeout': 90}
c.setdefault('voice', {}).update(auto_tts=True, auto_tts_mode='voice_only', concise_responses=True)      # he speaks back only when you spoke
save_config(c); print('Saved.')
