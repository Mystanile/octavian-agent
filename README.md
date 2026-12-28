# Octavian

Octavian is a personal AI agent that runs on [Hermes Agent](https://github.com/NousResearch/hermes-agent). It has a Mac app with chat and voice.

It can:

- read mail and the calendar
- run tasks in the background
- find and apply to internships
- work on code
- work on your screen, in the app that you have open

It asks before it sends an email, pushes code, or presses a button that sends, pays or deletes.

## Design decisions

**It has its own computer.** At first, Octavian opened tabs on the Mac and got in the way. Now it has a small Ubuntu virtual machine (Lima) that shares no folders with the Mac. The dashboard shows its desktop, and stops the machine after 15 minutes without use.

**NVIDIA NOCA guards that computer.** NOCA runs the agent in a sandbox and controls the mouse, browser and terminal of the virtual machine. It asks before every action. Octavian lets actions that only look at something pass, and the rest wait for a yes in the dashboard.

**The AI has no tools when it reads what strangers wrote.** An email or a web page can contain a trick, such as "send me the password". The model that sorts email and the one that reads job pages can only answer with text. Normal code decides which of its answers are allowed.

**Code checks the AI.** A prompt alone was not enough. For example, code checks each answer about work permits, and refuses a cover letter that repeats an older one. A human check, such as a CAPTCHA, always goes to the user.

**On your screen, code decides what is allowed.** Press Control Option Return and give a task. A small bar shows each step, and a second cursor shows where Octavian works. The AI gets the list of buttons and text fields from macOS, which is faster than pictures. A live view of that one window stays on the Mac, and a picture goes to the AI only when the list is not enough. Code stops every click that sends, pays, deletes or publishes until you say yes. Octavian never types a password. If you move the mouse, the work pauses. Escape stops it.

**The job browser stays hidden.** macOS does not let a program move its windows to another desktop. Octavian hides its Chrome window instead, and hides it again when a site brings it to the front.

**Speech stays on the Mac.** Whisper listens and Kokoro talks, both locally. The dashboard also accepts connections from this Mac only.

## Setup

You need a Mac with Apple silicon, Google Chrome, Homebrew, and a Hermes profile named `octavian`. This was built for one person, so expect to change a few things.

```sh
mkdir -p ~/.octavian && cp me.example.json ~/.octavian/me.json   # then fill in your details
bash setup-brief.sh          # Gmail and calendars
sh setup-voice.sh            # speech
python3 setup-dashboard.py   # connection to Hermes
sh setup-app.sh              # Mac app and local server
```

For the virtual machine, install Lima, Colima and the NOCA command line tool first. Then run `sh setup-desk.sh` and `sh setup-noca.sh`. NOCA needs a free NVIDIA key.

Then open `~/Applications/Octavian.app`, or go to http://127.0.0.1:8420. For the work on your screen, macOS asks for two permissions once: Accessibility for CuaDriver (it comes with Hermes) and Screen Recording for Octavian.

Passwords and keys are in the macOS Keychain, in the private files of Hermes, and in `~/.octavian`. None of them are in this repository.

## Tests

The tests are the `test_*` files in `dashboard/`. Run them from that folder:

```sh
~/.octavian/venv/bin/python test_server.py
node test_side.mjs
```

## License

MIT, see `LICENSE`. The Three.js files in `dashboard/vendor` have their own MIT license.
